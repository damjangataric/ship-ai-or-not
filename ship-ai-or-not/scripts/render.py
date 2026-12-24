#!/usr/bin/env python3
"""Render decision.json as one self-contained HTML page that reads well on screen and prints cleanly to PDF.
Standard library only.

Usage:
  python render.py decision.json                  saves <title>-<kind>-v1.html, .pdf and .json next to it; the number goes
                                                  up when something changed since the last render
  python render.py decision.json -o out/          the same, in another folder
  python render.py decision.json -o page.html     exactly this file, with no version number
  python render.py decision.json --brand path/to/acme-brand      use a brand-system pack
  python render.py decision.json --style style.json              use a style given on the spot
  python render.py decision.json --look alpine                  the look of the demo pages, with the company's initials
  python render.py decision.json --no-pdf                        leave out the PDF (it needs Chrome, Chromium or Edge)
  python render.py decision.json -o page.html --pdf              also a PDF next to an exact file name
  python render.py decision.json --check                                          only check the file

The page refuses to render while decision.json has problems (see decision.py), so a broken
decision never looks finished. Theme notes (colours swapped for readability) are printed.
"""
import argparse
import datetime as dt
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import decision as D  # noqa: E402
import theme as T  # noqa: E402
import versioning as V  # noqa: E402
import wording as W  # noqa: E402

ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")

VERDICTS = {
    "ship": ("Ship", "Go ahead"),
    "ship-limited": ("Ship limited", "With guard rails"),
    "hold": ("Hold and fix", "Not good enough yet"),
    "stop": ("Stop", "Don't ship"),
}
BAR_BADGE = ("Quality bar", "Agreed before results")
DRAFT_BAR = "Draft, not yet agreed"
ANALYSIS_BADGE = ("What goes wrong", "Error analysis")
SEVERITY_NAME = {"high": "High", "medium": "Medium", "low": "Low"}
CHECK_NAME = {"code": "Code check", "llm-judge": "AI judge", "human": "Human review", "mixed": "Mixed"}
TRUST_Q = {
    "sample": "Were enough cases tested for each failure mode?",
    "realism": "Do the test inputs look like real use, edge cases included?",
    "grading": "Has someone checked the grader against human judgement?",
    "breakdown": "Is each failure mode scored on its own, not one blended score?",
    "consistency": "Does it pass every time, not just once?",
    "freshness": "Were results measured on the model and prompt that will ship?",
    "cost": "Are cost and response time per answer known and acceptable?",
    "regression": "Are past failures still tested?",
}


def e(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def fmt_date(s):
    try:
        d = dt.date.fromisoformat(str(s))
        return f"{d.day} {d.strftime('%b %Y')}"
    except ValueError:
        return str(s)


def pct(x):
    return f"{x:.0f}%" if abs(x - round(x)) < 0.05 else f"{x:.1f}%"


def chips(ids, idx):
    out = []
    for i in ids or []:
        ev = idx.get(i)
        if not ev:
            continue
        out.append(f'<a class="chip s{ev.get("strength", 0)}" href="#ev-{e(i)}" title="{e(D.STRENGTHS[ev.get("strength", 0)])}: {e(ev.get("claim"))}">{e(i)}</a>')
    return f'<span class="chips">{"".join(out)}</span>' if out else '<span class="chips"><span class="chip s0 none">no source</span></span>'


def meter(level):
    bars = "".join(f'<i class="{"on" if n <= level else ""}"></i>' for n in range(1, 5))
    return f'<span class="meter s{level}" role="img" aria-label="Evidence: {e(D.STRENGTHS[level])}">{bars}<b>{e(D.STRENGTHS[level])}</b></span>'


def confidence(level):
    n = {"low": 1, "medium": 2, "high": 3}[level]
    bars = "".join(f'<i class="{"on" if k <= n else ""}"></i>' for k in range(1, 4))
    return f'<span class="conf" role="img" aria-label="Confidence: {e(level)}">{bars}<b>{e(level.capitalize())} confidence</b></span>'


def text_or_item(x):
    if isinstance(x, dict):
        return x.get("text", ""), x.get("evidence", [])
    return x, []


def section(title, body, sid=None, kicker=None):
    k = f'<p class="kicker">{e(kicker)}</p>' if kicker else ""
    return f'<section{f" id={chr(34)}{sid}{chr(34)}" if sid else ""}><h2>{e(title)}</h2>{k}{body}</section>'


def scale_floor(fms):
    """Where the result scale starts: 10 points under the lowest bar, result or range, rounded down to 10.
    One scale for the whole table, so rows compare; a 0-100 scale squeezes every result into the right edge."""
    lows = []
    for fm in fms:
        r = fm.get("result") or {}
        for val in (fm.get("target"), r.get("pass_rate"), D.effective_rate(fm)):
            if D._num(val):
                lows.append(val)
        ci = D.wilson(r.get("pass_rate"), r.get("cases"))
        if ci:
            lows.append(ci[0])
    return max(0, int((min(lows) - 5) // 10 * 10)) if lows else 0


def result_svg(rate, ci, target, state, lo=0):
    """Track from lo to 100, the bar as a tick, the result as a dot with its 95% range as a whisker."""
    w = 220

    def x(v):
        return 4 + (w - 8) * (max(lo, min(100.0, v)) - lo) / (100.0 - lo)
    parts = [f'<rect class="track" x="4" y="8" width="{w - 8}" height="2" rx="1"/>']
    if target is not None:
        parts.append(f'<line class="tick" x1="{x(target):.1f}" x2="{x(target):.1f}" y1="2" y2="16"/>')
    if ci:
        parts.append(f'<line class="ci" x1="{x(ci[0]):.1f}" x2="{x(ci[1]):.1f}" y1="9" y2="9"/>')
    parts.append(f'<circle class="dot" cx="{x(rate):.1f}" cy="9" r="4"/>')
    label = f"Result {pct(rate)}" + (f", likely between {ci[0]:.0f}% and {ci[1]:.0f}%" if ci else "") + (f"; bar {pct(target)}" if target is not None else "")
    return f'<svg class="{state}" viewBox="0 0 {w} 18" role="img" aria-label="{e(label)}">{"".join(parts)}</svg>'


def row_scale(vals):
    """A scale from a round number up to 100 for one failure mode, zoomed so a 99% bar still shows its range.
    Returns (start, ticks). Each row gets its own scale, the way a chart axis fits its data."""
    low = min(vals) if vals else 0
    for span, step in ((2, 0.5), (5, 1), (10, 2), (20, 5), (30, 5), (50, 10), (100, 20)):
        start = 100 - span
        if start <= low - 0.12 * span:
            break
    n = int(round(span / step))
    return start, [start + i * step for i in range(n + 1)]


def tick(v):
    return f"{v:.0f}%" if abs(v - round(v)) < 0.01 else f"{v:.1f}%"


def track(fm, idx):
    """One failure mode as a block: name and definition left, the result large with its state right,
    then one wide bar: the shaded part is where the result should be, the thick line the likely range,
    the dot the result and the thin line the bar."""
    r = fm.get("result") or {}
    k = fm.get("every_time")
    multi = isinstance(k, int) and k > 1
    how = CHECK_NAME.get(fm.get("check"), fm.get("check")) or ""
    if fm.get("checked_by"):
        how += f", {fm['checked_by']}"
    target = fm["target"]
    meta = f"Bar {pct(target)}" + (f", all {k} runs in a row" if multi else "") + (", must pass" if fm.get("must_pass") else "")
    head = (f'<div class="pd-h"><div><h3><span class="fid">{e(fm["id"])}</span>{e(fm["name"])}</h3>'
            f'<p class="pd-ask">{e(fm["definition"])}</p></div>')
    checked = e("How it's checked: " + how + ".") if how else ""
    if not r:
        return (f'<div class="pd" id="fm-{e(fm["id"])}">{head}<div class="pd-r"><span class="pill st-open">No result yet</span></div></div>'
                f'<p class="pd-note"><b>{e(meta)}.</b> {checked}</p></div>')
    ok = D.meets(fm)
    eff = D.effective_rate(fm)
    val = eff if eff is not None else r["pass_rate"]
    ci = None if multi else D.wilson(r.get("pass_rate"), r.get("cases"))
    state, word = ("met", "Meets bar") if ok else (("missed", "Below bar") if ok is False else ("open", "Not compared"))
    vals = [target, val] + ([ci[0]] if ci else [])
    start, ticks = row_scale(vals)

    def rp(v):
        """A range end: whole numbers, unless the scale is zoomed in to a few points."""
        return f"{v:.1f}%" if 100 - start <= 5 else f"{v:.0f}%"

    def x(v):
        return 100 * (max(start, min(100.0, v)) - start) / (100 - start)
    rng = f'<i class="tk-rng" style="left:{x(ci[0]):.1f}%;width:{max(x(ci[1]) - x(ci[0]), 0.6):.1f}%"></i>' if ci else ""
    label = f"Result {pct(val)}" + (f", likely between {rp(ci[0])} and {rp(ci[1])}" if ci else "") + f". Bar {pct(target)}."
    axis = "".join('<span style="left:%.1f%%">%s</span>' % (x(t), tick(t)) for t in ticks)
    bar = (f'<div class="tk" role="img" aria-label="{e(label)}"><div class="tk-bar">'
           f'<i class="tk-good" style="left:{x(target):.1f}%;width:{100 - x(target):.1f}%"></i>'
           f'<i class="tk-t" style="left:{x(target):.1f}%"></i>{rng}<i class="tk-dot" style="left:{x(val):.1f}%"></i></div>'
           f'<div class="tk-ax">{axis}</div></div>')
    if multi:
        kind = "measured" if D._num(r.get("all_runs_pass_rate")) else "estimated"
        said = f"{pct(r['pass_rate'])} pass one run, {pct(eff)} pass all {k} runs ({kind}), on {r['cases']} cases"
    else:
        said = f"On {r['cases']} cases" + (f", likely between {rp(ci[0])} and {rp(ci[1])}" if ci else "")
    note = f"{meta}. {said}." + (f" How it's checked: {how}." if how else "")
    return (f'<div class="pd pd-{state}" id="fm-{e(fm["id"])}">{head}<div class="pd-r"><b>{pct(val)}</b><span class="pill st-{state}">{word}</span></div></div>'
            f'{bar}<p class="pd-note">{e(note)} {chips(r.get("evidence"), idx)}</p></div>')


TK_KEY = ('<div class="tk-key"><span><i class="k-dot"></i>Result</span><span><i class="k-rng"></i>Likely range (95%)</span>'
          '<span><i class="k-good"></i>Where the result should be</span><span><i class="k-t"></i>Bar</span>'
          '<span>Each scale is zoomed to its own bar</span></div>')


def scorecard(d):
    """The strip under the verdict: each failure mode against its bar, then the trust count. Review mode with results only."""
    fms = d.get("failure_modes") or []
    if d["mode"] != "review" or not any(fm.get("result") for fm in fms):
        return ""
    tiles = []
    for fm in fms:
        r = fm.get("result") or {}
        k = fm.get("every_time")
        multi = isinstance(k, int) and k > 1
        if r:
            ok = D.meets(fm)
            eff = D.effective_rate(fm)
            state, word = ("met", "Meets bar") if ok else (("missed", "Below bar") if ok is False else ("open", "Not compared"))
            val = pct(eff if eff is not None else r.get("pass_rate"))
        else:
            state, word, val = "open", "No result yet", "None"
        # name, then the result large and the bar small under it, and the state at the foot, so they line up across tiles
        tiles.append(f'<a class="sc sc-{state}" href="#fm-{e(fm["id"])}"><span class="sc-name"><span class="fid">{e(fm["id"])}</span>{e(fm["name"])}</span>'
                     f'<span class="sc-num">{val}</span>'
                     f'<span class="sc-meta">Bar {pct(fm["target"])}{f", all {k} runs" if multi and r else ""}{", must pass" if fm.get("must_pass") else ""}</span>'
                     f'<span class="sc-state">{word}</span></a>')
    # balanced rows: never one card alone (5 as 3+2, 7 as 4+3); on a phone's two columns an odd last card takes the row
    n = len(tiles)
    cols = n if n <= 4 else -(-n // -(-n // 4))
    if n % 2 and n > 1:
        tiles[-1] = tiles[-1].replace('<a class="sc ', '<a class="sc sc-wide ', 1)
    tc = trust_counts(d)
    if tc:
        weak = sum(n for r, n in tc if r in ("weak", "unknown"))
        tiles.append(f'<a class="sc-trust" href="#trust"><span class="sc-tq">Can we trust the results?</span>'
                     + "".join(f'<span class="pill t-{r}">{n} {r}</span>' for r, n in tc)
                     + f'<span class="sc-go">{"Read the gaps" if weak else "See the checks"}</span></a>')
    return f'<nav class="scorecard" style="--cols:{cols}" aria-label="Results against the bar">{"".join(tiles)}</nav>'


def trust_counts(d):
    trust = D.trust_index(d)
    counts = []
    for r in D.TRUST_RATINGS:
        n = sum(1 for key in D.TRUST_CHECKS if (trust.get(key) or {}).get("rating") == r)
        if n:
            counts.append((r, n))
    return counts


def share_svg(count, n, lo_hi):
    """A bar for how often a failure mode turned up, with its 95% range."""
    if not n:
        return ""
    x = lambda v: 2 + (min(max(v, 0), 100) / 100.0) * 196
    rate = 100.0 * count / n
    ci = ""
    if lo_hi:
        ci = f'<line class="ci" x1="{x(lo_hi[0]):.1f}" x2="{x(lo_hi[1]):.1f}" y1="9" y2="9"/>'
    return (f'<svg viewBox="0 0 200 18" role="img" aria-label="{rate:.0f}% of conversations read">'
            f'<rect class="track" x="2" y="5" width="196" height="8" rx="2"/>'
            f'<rect class="fill" x="2" y="5" width="{max(x(rate) - 2, 1.5):.1f}" height="8" rx="2"/>{ci}</svg>')


def analysis_parts(d, idx):
    an = d.get("analysis") or {}
    fms = D.rank(d.get("failure_modes") or [])
    n = an.get("reviewed")
    rn = an.get("random_reviewed")
    has_target = any(fm.get("target") is not None for fm in fms)
    rows = []
    for fm in fms:
        c = fm.get("count") or 0
        ci = D.wilson(100.0 * c / n, n) if n else None
        often = (f'<div class="res-line"><span class="res-num">{c}</span><span class="res-n">of {n} read</span></div>'
                 f'<div class="res">{share_svg(c, n, ci)}</div>')
        if rn and fm.get("random_count") is not None:
            often += f'<span class="res-note">{fm["random_count"]} of {rn} picked at random</span>'
        ex = []
        for x in (fm.get("examples") or [])[:2]:
            asked = f'<p class="asked">Customer: {e(x["asked"])}</p>' if x.get("asked") else ""
            ex.append(f'<blockquote class="ex">{asked}<p>{e(x.get("quote"))}</p><cite>{e(x.get("trace"))}</cite></blockquote>')
        sev = fm.get("severity")
        tgt = ""
        if has_target:
            how = CHECK_NAME.get(fm.get("check"), "")
            tgt = (f'<td class="tgt" data-label="Suggested bar"><span class="target">{pct(fm["target"])}</span>'
                   f'{f"<span class=how-checked>{e(how)}</span>" if how else ""}</td>' if fm.get("target") is not None
                   else '<td class="tgt" data-label="Suggested bar"><span class="nores">To agree</span></td>')
        rows.append(f"""<tr id="fm-{e(fm['id'])}">
  <th scope="row"><span class="rname"><span class="fid">{e(fm['id'])}</span>{e(fm['name'])}</span><span class="rq">{e(fm['definition'])}</span>{chips(fm.get("evidence"), idx) if fm.get("evidence") else ""}</th>
  <td class="often" data-label="How often">{often}</td>
  <td class="sev" data-label="How bad"><span class="pill r-{e(sev or 'low')}">{e(SEVERITY_NAME.get(sev, sev or ''))}</span></td>
  <td class="exs" data-label="Example">{''.join(ex)}</td>
  {tgt}
</tr>""")
    kicker = ("One row per way the feature failed, ranked by how much it hurts times how often it turned up. "
              "Each failed conversation is counted once, under the first thing that went wrong.")
    if rn and n and rn < n:
        kicker += (f" Flagged conversations were picked on purpose, so the counts show which problems matter, not how often they happen overall; "
                   f"the {rn} picked at random give a rough rate.")
    table = f"""<div class="tablewrap"><table class="bar found">
<thead><tr><th scope="col">Failure mode</th><th scope="col">How often</th><th scope="col">How bad</th><th scope="col">Example</th>{'<th scope="col">Suggested bar</th>' if has_target else ''}</tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>"""
    out = [section("Failure modes found", table, "found", kicker)]

    facts = []
    for key, name in (("source", "What was read"), ("sampled", "How it was picked"), ("reviewer", "Read and marked by")):
        if an.get(key):
            facts.append(f"<div><dt>{name}</dt><dd>{e(an[key])}</dd></div>")
    marked = f"{n} conversations, {an.get('failed')} failed"
    if an.get("skipped"):
        marked += f", {an['skipped']} skipped"
    facts.append(f"<div><dt>Result</dt><dd>{e(marked)}</dd></div>")
    if an.get("from_suggestion"):
        facts.append(f"<div><dt>Taken from Claude's suggestions</dt><dd>{an['from_suggestion']} labels, each accepted by the reviewer</dd></div>")
    sat = an.get("last_new_at")
    body = f'<dl class="facts rows">{"".join(facts)}</dl>'
    if sat and n:
        quiet = n - sat
        enough = quiet >= max(15, int(0.25 * n))
        body += (f'<p class="lead sat">The last new failure mode turned up at conversation {sat} of {n}. '
                 + (f"The {quiet} read after it found nothing new, so the list is likely complete for this kind of traffic." if enough
                    else f"Only {quiet} were read after it, so more problems may still turn up: read about 20 more before trusting the list.")
                 + "</p>")
    if an.get("evidence"):
        body += f'<p class="cite">Evidence {chips(an.get("evidence"), idx)}</p>'
    out.append(section("How we looked", body, "method"))
    return out


def short(key):
    """In the document line these never take a second line; a long feature name can."""
    return "" if key == "AI feature" else ' class="short"'


def two_rows(note):
    """The footer note as HTML, split near the middle to balance the two-row credit: at a sentence end, else at a comma."""
    ends = [m.start() for m in re.finditer(r"(?<=[.!?])\s+", note)]
    if not ends and len(note) > 60:
        ends = [m.start() for m in re.finditer(r"(?<=,)\s+", note)]
    if not ends:
        return e(note)
    i = min(ends, key=lambda x: abs(x - len(note) / 2))
    return f"{e(note[:i])} <br>{e(note[i:].strip())}"


def grid_class(*cards):
    """Side by side in the PDF, unless a card is so long that it would not fit on one page."""
    longest = max((len(re.sub(r"<[^>]+>", "", c)) for c in cards), default=0)
    return "grid2 stack" if longest > 1500 else "grid2"


def render(d, theme, verdict_colours=None, for_print=False, version=None):
    """verdict_colours: "semantic" (green, blue, amber, red by call) or "brand" (accent on primary,
    with result, trust and evidence labels in shades of the primary and the accent).
    Default: brand under a brand theme, semantic otherwise. for_print: appendix opened, for the --pdf path."""
    idx = D.evidence_index(d)
    mode = d["mode"]
    v = d.get("verdict") or {}
    call = v.get("call")
    label, sub = VERDICTS[call] if mode == "review" else (ANALYSIS_BADGE if mode == "analysis" else BAR_BADGE)
    bar = d.get("bar") or {}
    agreed = bool(bar.get("agreed_by"))
    if mode == "bar" and not agreed:
        sub = DRAFT_BAR
    elif mode == "bar" and bar.get("before_results") is False:
        sub = "Agreed after results"
    elif mode == "bar" and bar.get("before_results") is not True:
        sub = "Agreed"  # never claim "before results" unless the file says so
    warnings = list(d.get("warnings", [])) + D.auto_warnings(d)

    # ----- header and verdict -----
    logo = T.brand_mark(theme)
    in_brand = " in-brand" if (verdict_colours or ("brand" if theme.get("brand") else "semantic")) == "brand" else ""
    docline = "".join(f"<div{short(k)}><dt>{k}</dt><dd>{val}</dd></div>" for k, val in (
        ("AI feature", e(d["feature"])),
        ("Stage", {"bar": "Quality bar", "analysis": "Error analysis"}.get(mode, "Readiness review")),
        ("Status", e(d.get("status", "draft").capitalize())),
        ("Date", e(fmt_date(d["date"]))),
    ) + ((("Version", str(version)),) if version else ()))
    people = []
    for key, name in (("decider", "Decider"), ("prepared_by", "Prepared by")):
        if d.get(key):
            people.append(f'<div><dt>{name}</dt><dd>{e(d[key])}</dd></div>')
    bar = d.get("bar") or {}
    if bar.get("judge"):
        people.append(f'<div><dt>Judges what good is</dt><dd>{e(bar["judge"])}</dd></div>')
    if d.get("decide_by"):
        people.append(f'<div><dt>Decide by</dt><dd>{e(fmt_date(d["decide_by"]))}</dd></div>')

    fms = d.get("failure_modes") or []
    if mode == "review":
        summary = v["summary"]
        foot = confidence(v["confidence"])
        vclass = f"v-{call}"
    elif mode == "analysis":
        an = d.get("analysis") or {}
        top = D.rank(fms)[0] if fms else None
        summary = d.get("summary") or (f"{an.get('failed')} of {an.get('reviewed')} conversations went wrong."
                                        + (f" The one that hurts most: {top['name']} ({top['count']})." if top else ""))
        foot = ""
        vclass = "v-bar v-analysis"
    else:
        must = sum(1 for fm in fms if fm.get("must_pass"))
        summary = d.get("summary") or f"{len(fms)} failure modes, {must} of them must pass before launch."
        foot = ""
        vclass = "v-bar"

    left_items = []
    if mode == "analysis" and not d.get("reasons"):
        an = d.get("analysis") or {}
        for fm in D.rank(fms)[:3]:
            left_items.append(f"<li><span><b>{e(fm['name'])}</b>: {fm.get('count')} of {an.get('reviewed')} read</span></li>")
        left = f'<div class="card"><h2 class="label">Biggest problems</h2><ol class="reasons">{"".join(left_items)}</ol></div>'
    elif mode in ("review", "analysis"):
        for r in d.get("reasons", []):
            txt, ev = text_or_item(r)
            left_items.append(f"<li><span>{e(txt)}</span>{chips(ev, idx) if ev else ''}</li>")
        left = f'<div class="card"><h2 class="label">{"What we found" if mode == "analysis" else "Why"}</h2><ol class="reasons">{"".join(left_items)}</ol></div>'
    else:
        for fm in fms:
            if fm.get("must_pass"):
                need = D.cases_needed(fm["target"]) if fm["target"] >= 95 else None
                left_items.append(f"<li><span><b>{e(fm['name'])}</b>: {allowance(fm['target'])}</span>"
                                  + (f'<span class="how">A test needs {need} or more cases with no failure to show this</span>' if need else "")
                                  + "</li>")
        left = f'<div class="card"><h2 class="label">Must pass before launch</h2><ol class="reasons">{"".join(left_items)}</ol></div>'

    flips = []
    for f in d.get("flip_facts", []):
        flips.append(
            f'<li><strong>{e(f.get("fact"))}</strong>'
            + (f'<span class="flip-to">Would change the call to: {e(VERDICTS.get(f.get("would_change_to"), (f.get("would_change_to"),))[0])}</span>' if f.get("would_change_to") else "")
            + (f'<span class="how">How to find out: {e(f.get("how_to_find"))}</span>' if f.get("how_to_find") else "")
            + "</li>")
    nx = d.get("next") or {}
    flip_title = "What would change the call"
    if not flips and mode in ("bar", "analysis"):
        flip_title = "Before results come in" if mode == "bar" else "Next steps"
        flips = [f"<li>{e(x)}</li>" for x in (nx.get("steps") or [])]
    warn_html = "".join(f'<div class="warn" role="note"><b>Warning</b><p>{e(w)}</p></div>' for w in warnings)

    top = f"""
<header class="top">
  <div class="brandline">{logo}{'<p class="madeup">Example page: all numbers are made up</p>' if d.get("made_up") else ""}<button type="button" class="pdf-btn" onclick="window.print()" title="Opens the print dialog: choose Save as PDF">Save as PDF</button></div>
  <dl class="docline">{docline}</dl>
  <h1>{e(d["question"])}</h1>
</header>
<div class="verdict {vclass}{in_brand}">
  <div class="v-badge"><span class="v-label">{e(label)}</span><span class="v-sub">{e(sub)}</span></div>
  <div class="v-body">
    <p class="v-summary">{e(summary)}</p>
    <div class="v-foot">{foot}<dl class="people">{''.join(people)}</dl></div>
  </div>
</div>
{changed_note(d, version)}{scorecard(d)}
{warn_html}
<div class="{grid_class(left, "".join(flips))}">
  {left}
  <div class="card flip"><h2 class="label">{flip_title}</h2><ul>{''.join(flips) or '<li>Nothing listed yet.</li>'}</ul></div>
</div>"""
    parts = [top]

    # ----- stakes -----
    st = d.get("stakes") or {}
    rows = []
    for key, name in (("who", "Who is affected by a wrong answer"), ("severity", "How bad"), ("reversible", "Can it be undone")):
        val = st.get(key)
        if val is None or val == "":
            continue
        if key == "severity":
            val = {"low": "Low: annoying", "medium": "Medium: costs time or money", "high": "High: harm, legal or trust damage"}.get(val, val)
        if key == "reversible":
            val = "Yes" if val is True else ("No" if val is False else val)
        rows.append(f"<div><dt>{name}</dt><dd>{e(val)}</dd></div>")
    body = f'<p class="lead">{e(st.get("text"))}</p><dl class="facts">{"".join(rows)}</dl>'
    if st.get("evidence"):
        body += f'<p class="cite">Evidence {chips(st.get("evidence"), idx)}</p>'
    parts.append(section("What's at stake", body, "stakes"))

    if mode == "analysis":
        parts += analysis_parts(d, idx)
    else:
        # ----- the bar and the results -----
        frows = []
        lo = scale_floor(fms)
        show_res = mode == "review" or any(fm.get("result") for fm in fms)
        for fm in fms:
            r = fm.get("result") or {}
            k = fm.get("every_time")
            how = CHECK_NAME.get(fm.get("check"), fm.get("check"))
            if fm.get("checked_by"):
                how += f", {fm['checked_by']}"
            must = '<span class="must">Must pass</span>' if fm.get("must_pass") else ""
            target = f'<span class="target">{pct(fm["target"])}</span>'
            if isinstance(k, int) and k > 1:
                target += f'<span class="how-checked">{k} runs in a row</span>'
            need = D.cases_needed(fm["target"]) if fm.get("must_pass") and not r and fm["target"] >= 95 else None
            if need:
                target += f'<span class="how-checked">Needs {need}+ cases with no failure</span>'
            elif fm.get("must_pass") and not r and fm["target"] >= 100:
                target += '<span class="how-checked">Check every output</span>'
            if r:
                ci = D.wilson(r.get("pass_rate"), r.get("cases"))
                ok = D.meets(fm)
                state = "met" if ok else ("missed" if ok is False else "")
                notes = []
                eff = D.effective_rate(fm)
                if isinstance(k, int) and k > 1 and eff is not None:
                    kind = "measured" if D._num(r.get("all_runs_pass_rate")) else "estimated"
                    notes.append(f'<span class="res-note{" bad" if ok is False else ""}">{pct(eff)} pass all {k} runs ({kind})</span>')
                if ci and not (isinstance(k, int) and k > 1):
                    notes.append(f'<span class="res-note">Likely {ci[0]:.0f}% to {ci[1]:.0f}%</span>')
                if ok is False:
                    notes.append('<span class="res-note bad">Below the bar</span>')
                res = (f'<div class="res-line"><span class="res-num">{pct(r["pass_rate"])}</span><span class="res-n">on {r["cases"]} cases</span></div>'
                       f'{result_svg(eff if eff is not None else r["pass_rate"], None if (isinstance(k, int) and k > 1) else ci, fm["target"], state, lo)}{"".join(notes)}{chips(r.get("evidence"), idx)}')
            else:
                res = '<span class="nores">No result yet</span>'
            frows.append(f"""<tr id="fm-{e(fm['id'])}">
      <th scope="row"><span class="rname"><span class="fid">{e(fm['id'])}</span>{e(fm['name'])}</span><span class="rq">{e(fm['definition'])}</span>{must}{chips(fm.get("evidence"), idx) if fm.get("evidence") else ""}</th>
      <td class="how" data-label="How it's checked"><span class="how-checked">{e(how)}</span></td>
      <td class="tgt" data-label="Bar">{target}</td>
      {f'<td class="res" data-label="Result">{res}</td>' if show_res else ""}
    </tr>""")
        legend = ('<div class="legend"><span><svg width="16" height="16" viewBox="0 0 16 16"><line x1="8" x2="8" y1="1" y2="15" stroke="var(--primary)" stroke-width="2"/></svg>Bar</span>'
                  '<span><svg width="30" height="16" viewBox="0 0 30 16"><line x1="3" x2="27" y1="8" y2="8" stroke="var(--text)" stroke-width="1.5"/><circle cx="15" cy="8" r="4" fill="var(--text)"/></svg>Result and its likely range (95%)</span>'
                  f'<span>Scale {lo}% to 100%</span></div>')
        has_results = any(fm.get("result") for fm in fms)
        bar_kicker = ("One row per way the feature can fail users. The bar is the pass rate needed before launch."
                      + (" The line under each result shows how far it could move with more cases." if has_results else ""))
        bar_when = ""
        if bar.get("set_on"):
            when = "before" if bar.get("before_results") else ("after" if bar.get("before_results") is False else "")
            if agreed:
                bar_when = (f' Agreed {e(fmt_date(bar.get("agreed_on") or bar["set_on"]))} by {e(bar["agreed_by"])}'
                            + (f", {when} results were seen." if when else "."))
            else:
                bar_when = (f' Drafted {e(fmt_date(bar["set_on"]))}' + (f", {when} results were seen" if when else "")
                            + ". Not yet agreed by the people who decide.")
        if has_results:
            bar_kicker = "One block per way the feature can fail users. The bar is the pass rate needed before launch."
            parts.append(section("Quality bar and results", (f'<div class="tk-first">{TK_KEY}{track(fms[0], idx)}</div>' + "".join(track(fm, idx) for fm in fms[1:])), "bar", bar_kicker + bar_when))
        else:
            parts.append(section("Quality bar", f"""<div class="tablewrap"><table class="bar{'' if show_res else ' no-res'}">
    <thead><tr><th scope="col">Failure mode</th><th scope="col">How it's checked</th><th scope="col">Bar</th>{'<th scope="col">Result</th>' if show_res else ''}</tr></thead>
    <tbody>{''.join(frows)}</tbody></table></div>""", "bar", bar_kicker + bar_when))

    # ----- trust checks -----
    trust = D.trust_index(d)
    if trust:
        trows = []
        for key, name in D.TRUST_CHECKS.items():
            t = trust.get(key)
            if not t:
                continue
            rating = t.get("rating", "unknown")
            trows.append(f"""<tr>
  <th scope="row"><span class="rname">{e(name)}</span><span class="rq">{e(TRUST_Q[key])}</span></th>
  <td><span class="pill t-{e(rating)}">{e(rating.capitalize())}</span></td>
  <td class="rsum">{e(t.get('summary'))}</td>
  <td class="rev">{chips(t.get('evidence'), idx) if t.get('evidence') else ''}</td>
</tr>""")
        tc = trust_counts(d)
        tcount = ('<p class="tcount">' + "".join(f'<span class="pill t-{r}">{n} {r}</span>' for r, n in tc)
                  + f'<span class="tc-of">of {sum(n for _, n in tc)} checks</span></p>')
        parts.append(section("Can we trust these results?", tcount + f"""<div class="tablewrap"><table class="trust">
<thead><tr><th scope="col">Check</th><th scope="col">Rating</th><th scope="col">What we found</th><th scope="col">Evidence</th></tr></thead>
<tbody>{''.join(trows)}</tbody></table></div>""", "trust", "Strong: you can rely on it. Medium: usable, with a known gap. Weak: it could mislead. Unknown: nobody has checked."))

    # ----- operations -----
    ops = d.get("operations") or {}
    orows = [f"<div><dt>{name}</dt><dd>{e(ops[key])}</dd></div>" for key, name in (
        ("cost", "Cost per answer"), ("latency", "Response time"), ("rollout", "Rollout"), ("rollback", "Rollback"),
        ("owner", "Owns quality after launch"), ("monitoring", "Watched after launch")) if ops.get(key)]
    if orows:
        parts.append(section("Running it", f'<dl class="facts rows">{"".join(orows)}</dl>', "operations"))

    # ----- next -----
    nb = []
    for key, name in (("limits", "How the launch is limited"), ("fixes", "Fix before the next review")):
        if nx.get(key):
            nb.append(f'<div class="card"><h3>{name}</h3><ul class="plain">' + "".join(f"<li>{e(x)}</li>" for x in nx[key]) + "</ul></div>")
    if nx.get("retest"):
        nb.append(f'<div class="card"><h3>Next review</h3><p>{e(nx["retest"])}</p></div>')
    if nx.get("first_step"):
        nb.append(f'<div class="card"><h3>First step</h3><p>{e(nx["first_step"])}</p></div>')
    if nx.get("instead"):
        nb.append(f'<div class="card"><h3>What we do instead</h3><p>{e(nx["instead"])}</p></div>')
    if nb:
        parts.append(section("Next steps", f'<div class="grid2">{"".join(nb)}</div>', "next"))

    # ----- evidence -----
    erows = []
    for ev in d.get("evidence", []):
        src = e(ev.get("source"))
        if ev.get("url"):
            src = f'<a href="{e(ev["url"])}">{src}</a>'
        erows.append(f'<tr id="ev-{e(ev["id"])}"><td class="eid">{e(ev["id"])}</td><td class="claim">{e(ev.get("claim"))}</td><td class="src">{src}</td><td class="str">{meter(ev.get("strength", 0))}</td></tr>')
    ebody = ""
    if erows:
        ebody += f'<div class="tablewrap"><table class="evidence"><thead><tr><th scope="col">#</th><th scope="col">What we know</th><th scope="col">Source</th><th scope="col">Strength</th></tr></thead><tbody>{"".join(erows)}</tbody></table></div>'
    gaps = d.get("gaps") or []
    if gaps:
        parts.append(section("What we don't know yet", "<ul class='plain gaps'>" + "".join(gap_item(g) for g in gaps) + "</ul>", "gaps"))
    asm = d.get("assumptions") or []
    if asm:
        ebody += "<h3>Assumptions</h3><ul class='plain'>" + "".join(
            f"<li>{e(text_or_item(a)[0])}{' <span class=who>(' + e(a.get('by')) + ')</span>' if isinstance(a, dict) and a.get('by') else ''}</li>" for a in asm) + "</ul>"
    if ebody:
        n_ev = len(erows)
        what = f"{n_ev} evidence item{'s' if n_ev != 1 else ''}" + (f" and {len(asm)} assumption{'s' if len(asm) != 1 else ''}" if asm else "")
        kicker = '<p class="kicker">Strength: assumption (no source), opinion, anecdote (a few cases), data (measured at scale), tested (measured on the shipped version or in production).</p>'
        # set apart below the decision, on its own band under its own heading (one thin line above it)
        parts.append(f'<div class="part part-appendix" id="part-appendix"><p class="part-h">Appendix</p>'
                     f'<section id="evidence" class="appendix"><details{" open" if for_print else ""}><summary><h2>Appendix: evidence</h2>'
                     f'<span class="sum-note">{e(what)}. <span class="open-word"></span></span></summary>{kicker}{ebody}</details></section></div>')

    if d.get("method"):
        method = two_rows(d["method"])
    else:
        method = two_rows("Error analysis and binary pass/fail per failure mode (Husain, Shankar), judge validation, pass^k for consistency (Anthropic), "
                          "95% Wilson ranges, evidence strength (Gilad's confidence meter).")
    footer = f'<footer><p>{method}</p><p class="made">Made with ship-ai-or-not<br>by Damjan Gataric</p></footer>'

    with open(os.path.join(ASSETS, "page.css"), encoding="utf-8") as fh:
        css = fh.read()
    vars_css = ":root{" + "".join(f"--{k}:{val};" for k, val in theme["vars"].items()) + "}"
    faces = T.font_faces(theme)
    body_class = f' class="brand{" own-marks" if in_brand else ""}"' if theme.get("brand") else ""
    links = theme.get("font_links") or []
    font_links = ""
    if links:
        font_links = ('<link rel="preconnect" href="https://fonts.googleapis.com">\n'
                      '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
                      + "".join(f'<link rel="stylesheet" href="{e(u)}">\n' for u in links))
    return f"""<!DOCTYPE html>
<html lang="{e(d.get('lang', 'en'))}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="generator" content="ship-ai-or-not">
<meta name="description" content="{e(label)}: {e(summary)}">
<title>{e(label)}: {e(d['title'])}</title>
{font_links}
<style>{faces}
{vars_css}
{css}</style>
<script>if (window.self !== window.top) document.documentElement.classList.add("framed"); // a preview inside an app: printing is blocked there</script>
</head>
<body{body_class}>
<main class="page">
{''.join(parts)}
{footer}
</main>
<script>
(function () {{
  var box = document.querySelector('#evidence details');
  if (!box) return;
  function openFor(hash) {{ if (hash && hash.indexOf('#ev-') === 0) box.open = true; }}
  document.addEventListener('click', function (ev) {{
    var a = ev.target.closest && ev.target.closest('a[href^="#ev-"]');
    if (a) openFor(a.getAttribute('href'));
  }});
  openFor(location.hash);
  window.addEventListener('beforeprint', function () {{ box.open = true; }});
}})();
</script>
</body>
</html>
"""


CHROME_CANDIDATES = [
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/opt/pw-browsers/chromium",
]


def find_browser():
    import glob
    import shutil
    for c in CHROME_CANDIDATES:
        path = shutil.which(c) or (c if os.path.isfile(c) else None)
        if path:
            return path
    for pattern in ("/opt/pw-browsers/chromium-*/chrome-linux*/chrome", os.path.expanduser("~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome")):
        hits = sorted(glob.glob(pattern))
        if hits:
            return hits[-1]
    return None


def save_pdf(html_path, pdf_path):
    """Print the page to an A4 PDF with a headless Chrome, Chromium or Edge, if one is installed. Returns an error or None."""
    import subprocess
    browser = find_browser()
    if not browser:
        return "no Chrome, Chromium or Edge found: open the page and use its Save as PDF button"
    url = "file://" + os.path.abspath(html_path).replace(os.sep, "/")
    cmd = [browser, "--headless", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
           "--virtual-time-budget=4000", f"--print-to-pdf={os.path.abspath(pdf_path)}", url]
    try:
        subprocess.run(cmd, check=True, capture_output=True, timeout=90)
    except (OSError, subprocess.SubprocessError) as err:
        return f"the browser could not print the page ({err}); open the page and use its Save as PDF button"
    return None if os.path.isfile(pdf_path) else "the browser did not write a PDF; open the page and use its Save as PDF button"


def file_stem(d):
    """The start of the downloaded files' names, before the version."""
    kind = {"bar": "quality-bar", "analysis": "error-analysis"}.get(d["mode"], "readiness-review")
    return f"{V.slug(d['feature'])}-{kind}"


def changed_note(d, version):
    """What changed since the last version, under the call, from version 2 on."""
    ch = [c for c in d.get("changes") or [] if c]
    if not ch or not version or version < 2:
        return ""
    return (f'<div class="changed"><b>What changed since v{version - 1}</b><ul>'
            + "".join(f"<li>{e(c)}</li>" for c in ch) + "</ul></div>\n")


def allowance(target):
    """A must-pass bar said as how often the failure may happen, so it can't be read backwards."""
    left = 100 - float(target)
    if left <= 0:
        return "never, checked on every output"
    return f"in at most {left:g}% of cases (bar {pct(target)})"


def gap_item(g):
    """An open question, with who answers it and by when, if known."""
    if not isinstance(g, dict):
        return f"<li>{e(g)}</li>"
    who = ", ".join(x for x in (g.get("who") and e(g["who"]), g.get("by") and "by " + e(fmt_date(g["by"]))) if x)
    return f"<li>{e(g['text'])}" + (f' <span class="who">({who})</span>' if who else "") + "</li>"


def open_note(d):
    """What to offer about the open questions in the message that shows the page, or None when there is nothing to offer."""
    answer = d.get("open_questions")
    if d.get("status") == "final" or answer in ("no", "done"):
        return None
    gaps = [g.get("text", "") if isinstance(g, dict) else str(g) for g in d.get("gaps") or []]
    facts = [f["fact"] for f in d.get("flip_facts") or [] if f.get("fact")]
    if not gaps and not facts:
        return None
    listed = "Could change the call: " + ("; ".join(facts) or "none listed") + ". Open questions on the page: " + ("; ".join(gaps) or "none")
    if len(gaps) + len(facts) == 1:
        return f"one thing is still open. Ask it straight away, unless only a test or someone else can answer it. {listed}"
    counts = [f"{len(gaps)} open question{'s' if len(gaps) != 1 else ''}"] if gaps else []
    if facts:
        counts.append(f"{len(facts)} fact{'s' if len(facts) != 1 else ''} that could change the call")
    when = ("the user said \"Ask me later\". Offer once more before the page is final, or now if they just came back to it"
            if answer == "later" else "offer this in the message that shows the page")
    return (f"{when}, as a clickable choice: \"Go through what's still open? {', and '.join(counts)}.\" "
            f"Yes, one at a time / Ask me later / No (references/asking.md). {listed}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("decision")
    ap.add_argument("-o", "--out", help="a folder for the versioned files, or an exact file name (then without a version)")
    ap.add_argument("--brand", help="a brand-system pack: its folder (brand.json with css/brand.css or tokens.json) or a .zip of it")
    ap.add_argument("--style", help="JSON file with a style given on the spot")
    ap.add_argument("--look", choices=["alpine"], help="alpine: the look of the demo pages, with the company's initials in place of a logo. "
                                                       "The name comes from `company` in the JSON file")
    ap.add_argument("--initials", metavar="XY", help="with --look alpine: other letters than the ones the script picks (up to 3; \"\" for none)")
    ap.add_argument("--verdict-colours", choices=["brand", "semantic"],
                    help="verdict box in the brand accent, or in the call colours (green ship, blue ship limited, amber hold, red stop). "
                         "Default: brand with a brand pack or style, semantic otherwise")
    ap.add_argument("--pdf", nargs="?", const="", metavar="FILE",
                    help="save an A4 PDF, using a headless Chrome, Chromium or Edge. Versioned files get one next to the "
                         "page without asking; use this for another file name, or together with -o page.html")
    ap.add_argument("--no-pdf", action="store_true", help="don't save a PDF")
    ap.add_argument("--check", action="store_true", help="only check decision.json")
    a = ap.parse_args(argv)
    if sum(map(bool, (a.brand, a.style, a.look))) > 1:
        ap.error("choose one look: --brand, --style or --look")

    d = D.load(a.decision)
    problems = D.check(d)
    if problems:
        print("decision.json has problems; fix them before rendering:", file=sys.stderr)
        for p in problems:
            print("-", p, file=sys.stderr)
        return 1
    if a.check:
        print("OK")
        return 0
    style = None
    if a.style:
        with open(a.style, encoding="utf-8") as fh:
            style = json.load(fh)
    th = T.resolve(brand=a.brand, style=style, base_dir=os.path.dirname(os.path.abspath(a.style)) if a.style else ".",
                   look=a.look, company=d.get("company"), letters=a.initials)
    version = None
    if a.out and a.out.endswith(("/", os.sep)):
        os.makedirs(a.out, exist_ok=True)
    if a.out and not os.path.isdir(a.out):
        out = a.out
    else:
        folder = a.out or os.path.dirname(os.path.abspath(a.decision))
        stem = file_stem(d)
        before = V.number(d)
        d[V.KEY] = V.next_version(d, render(d, th, a.verdict_colours), folder, stem)
        version = V.number(d)
        out = os.path.join(folder, f"{stem}-v{version}.html")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(render(d, th, a.verdict_colours, version=version))
    print(f"Wrote {out} (theme: {th['name']})")
    if version:
        saved = os.path.splitext(out)[0] + ".json"
        V.write_json(saved, d)
        print(f"Wrote {saved} (the saved state behind this page)")
        if version == before:
            print(f"  version note: nothing changed since v{version}, so the number stays")
        if not V.is_versioned(a.decision):
            V.write_json(a.decision, d)   # the working file remembers the number
        elif os.path.abspath(saved) != os.path.abspath(a.decision):
            print(f"  version note: {os.path.basename(a.decision)} is left as it was; continue in {os.path.basename(saved)}")
    for n in th["notes"]:
        print("  theme note:", n)
    if a.look and not d.get("company"):
        print("  theme note: no company name, so the page has no initials. Ask for the name and save it as `company`")
    for n in D.sharing_flags(d):
        print("  sharing note:", n)
    for n in W.report(d):
        print("  writing note:", n)
    if open_note(d):
        print("  open questions note:", open_note(d))
    if version and version > 1 and not d.get("changes"):
        print(f"  changes note: this is v{version}. Say in `changes` what is new since v{version - 1} (2-4 short lines) and render again")
    if version and a.pdf is None:
        a.pdf = ""   # apps that preview the page block printing, so the PDF comes as a file with every version
    if a.pdf is not None and not a.no_pdf:
        pdf = a.pdf or os.path.splitext(out)[0] + ".pdf"
        printable = os.path.splitext(out)[0] + ".print.html"
        with open(printable, "w", encoding="utf-8") as fh:
            fh.write(render(d, th, a.verdict_colours, for_print=True, version=version))
        try:
            err = save_pdf(printable, pdf)
        finally:
            os.remove(printable)
        print(f"Wrote {pdf}" if not err else f"  pdf note: {err}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
