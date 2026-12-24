#!/usr/bin/env python3
"""Load and check a decision.json file. Standard library only.

The JSON file is the saved state of an ship-ai-or-not run: Claude writes it, render.py turns it into the page.
It has three modes:
  "analysis" error analysis: what goes wrong, found by reading real conversations (failure modes with counts and examples)
  "bar"      the quality bar, agreed before results exist (failure modes, thresholds, who judges, rollout)
  "review"   the readiness review: results against the bar, a trust check on the results, and a ship call
check() returns a list of problems; an empty list means the file is fine to render.

Usage:
  python decision.py path/to/decision.json      print problems, exit 1 if any
"""
import json
import math
import re
import sys

MODES = ("analysis", "bar", "review")
CALLS = ("ship", "ship-limited", "hold", "stop")
CONFIDENCE = ("low", "medium", "high")
STATUSES = ("draft", "final")
OPEN_ANSWERS = ("later", "no", "done")   # what the user said to "Go through what's still open?"
CHECKS = ("code", "llm-judge", "human", "mixed")
TRUST_RATINGS = ("strong", "medium", "weak", "unknown")
SEVERITY = ("low", "medium", "high")
# The eight trust checks (references/trust-checks.md), in page order.
TRUST_CHECKS = {
    "sample": "Enough cases",
    "realism": "Real inputs",
    "grading": "Grading checked",
    "breakdown": "Scored per failure mode",
    "consistency": "Consistent over runs",
    "freshness": "Matches what ships",
    "cost": "Cost and speed measured",
    "regression": "Past failures covered",
}
STRENGTHS = {
    0: "Assumption",
    1: "Opinion",
    2: "Anecdote",
    3: "Data",
    4: "Tested",
}


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _need(d, key, where, problems, kind=str):
    v = d.get(key)
    if v is None or (kind is str and not str(v).strip()):
        problems.append(f"{where}.{key} is missing")
        return None
    if not isinstance(v, kind):
        problems.append(f"{where}.{key} should be {kind.__name__}")
        return None
    return v


def _enum(value, allowed, where, problems):
    if value is not None and value not in allowed:
        problems.append(f"{where} is {value!r}; use one of {', '.join(allowed)}")


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def evidence_index(d):
    return {e.get("id"): e for e in d.get("evidence", []) if isinstance(e, dict)}


def wilson(rate, n, z=1.96):
    """95% Wilson interval for a pass rate (0-100) measured on n cases. Returns (low, high) in percent, or None."""
    if not _num(rate) or not isinstance(n, int) or n <= 0:
        return None
    p = rate / 100.0
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return max(0.0, (centre - half) * 100), min(100.0, (centre + half) * 100)


def every_time(rate, k):
    """Chance that k runs in a row all pass, if each passes at rate (0-100) independently (pass^k). Percent."""
    if not _num(rate) or not isinstance(k, int) or k < 1:
        return None
    return ((rate / 100.0) ** k) * 100


def effective_rate(fm):
    """The rate to compare with the target: the all-runs rate when the mode needs it right every time."""
    r = fm.get("result") or {}
    k = fm.get("every_time")
    if isinstance(k, int) and k > 1:
        if _num(r.get("all_runs_pass_rate")):
            return r["all_runs_pass_rate"]
        return every_time(r.get("pass_rate"), k)
    return r.get("pass_rate")


def meets(fm):
    rate = effective_rate(fm)
    target = fm.get("target")
    if not _num(rate) or not _num(target):
        return None
    return rate >= target


def check(d):
    p = []
    if not isinstance(d, dict):
        return ["the file should hold one JSON object"]
    for key in ("title", "feature", "question", "date"):
        _need(d, key, "decision", p)
    mode = d.get("mode")
    if mode is None:
        p.append("decision.mode is missing (analysis, bar or review)")
    _enum(mode, MODES, "decision.mode", p)
    _enum(d.get("status", "draft"), STATUSES, "decision.status", p)
    _enum(d.get("open_questions"), OPEN_ANSWERS, "decision.open_questions", p)

    st = d.get("stakes")
    if not isinstance(st, dict) or not st.get("text"):
        p.append("stakes.text is missing: say who is hurt by a wrong answer and how badly")
    else:
        _enum(st.get("severity"), SEVERITY, "stakes.severity", p)

    # ----- evidence -----
    ids = set()
    for i, e in enumerate(d.get("evidence", [])):
        where = f"evidence[{i}]"
        eid = _need(e, "id", where, p)
        if eid in ids:
            p.append(f"{where}.id {eid!r} is used twice")
        ids.add(eid)
        _need(e, "claim", where, p)
        _need(e, "source", where, p)
        if e.get("strength") not in STRENGTHS:
            p.append(f"{where}.strength should be 0-4 (0 assumption, 1 opinion, 2 anecdote, 3 data, 4 tested)")
        claim = str(e.get("claim", "")).strip().lower()
        if claim.startswith(("no ", "none ", "there is no", "we have no", "nobody ")):
            p.append(f"{where} describes something missing ({e.get('claim')!r}); put it in gaps, not evidence")

    def cited(obj, where):
        for ref in obj.get("evidence", []) or []:
            if ref not in ids:
                p.append(f"{where} cites {ref!r}, which is not in the evidence list")

    # ----- error analysis -----
    if mode == "analysis":
        check_analysis(d, p, cited)

    # ----- failure modes (the bar) -----
    fms = d.get("failure_modes") or []
    if not 1 <= len(fms) <= 10:
        p.append("failure_modes: list 1 to 10 failure modes (3 to 7 is usual)")
    fids = set()
    for i, fm in enumerate(fms):
        where = f"failure_modes[{i}]"
        fid = _need(fm, "id", where, p)
        if fid in fids:
            p.append(f"{where}.id {fid!r} is used twice")
        fids.add(fid)
        _need(fm, "name", where, p)
        _need(fm, "definition", where, p)
        _enum(fm.get("check"), CHECKS, f"{where}.check", p)
        if mode != "analysis":
            if fm.get("check") is None:
                p.append(f"{where}.check is missing (code, llm-judge, human or mixed)")
            if not _num(fm.get("target")) or not 0 <= fm["target"] <= 100:
                p.append(f"{where}.target should be the pass rate needed, 0-100")
        elif fm.get("target") is not None and (not _num(fm.get("target")) or not 0 <= fm["target"] <= 100):
            p.append(f"{where}.target (a suggested bar) should be 0-100, or left out")
        k = fm.get("every_time")
        if k is not None and (not isinstance(k, int) or k < 1):
            p.append(f"{where}.every_time should be a whole number of runs (2 or more), or left out")
        cited(fm, where)
        r = fm.get("result")
        if mode == "review" and fm.get("must_pass") and not r:
            p.append(f"{where} is a must-pass failure mode with no result; add the result or say in gaps why it's missing")
        if r is not None:
            if not isinstance(r, dict):
                p.append(f"{where}.result should be an object")
                continue
            if not _num(r.get("pass_rate")) or not 0 <= r["pass_rate"] <= 100:
                p.append(f"{where}.result.pass_rate should be 0-100")
            if not isinstance(r.get("cases"), int) or r["cases"] < 1:
                p.append(f"{where}.result.cases should be the number of cases it was measured on")
            if r.get("all_runs_pass_rate") is not None and not _num(r.get("all_runs_pass_rate")):
                p.append(f"{where}.result.all_runs_pass_rate should be 0-100")
            cited(r, f"{where}.result")
            if not r.get("evidence"):
                p.append(f"{where}.result cites no evidence; every result needs a source")
    if mode == "bar" and not any(fm.get("must_pass") for fm in fms):
        p.append("failure_modes: mark at least one as must_pass")

    bar = d.get("bar") or {}
    if mode == "review" and bar.get("before_results") is None:
        p.append("bar.before_results is missing: say whether the bar was agreed before the results were seen")

    # ----- trust checks -----
    seen = set()
    for i, t in enumerate(d.get("trust", [])):
        where = f"trust[{i}]"
        _enum(t.get("check"), tuple(TRUST_CHECKS), f"{where}.check", p)
        _enum(t.get("rating"), TRUST_RATINGS, f"{where}.rating", p)
        _need(t, "summary", where, p)
        seen.add(t.get("check"))
        cited(t, where)
    if mode == "review":
        missing = [c for c in TRUST_CHECKS if c not in seen]
        if missing:
            p.append(f"trust: rate all eight checks (unknown is allowed); missing {', '.join(missing)}")

    # ----- verdict -----
    v = d.get("verdict")
    if mode == "review":
        if not isinstance(v, dict):
            p.append("decision.verdict is missing: a review ends in a call")
            v = {}
        _enum(v.get("call"), CALLS, "verdict.call", p)
        _enum(v.get("confidence"), CONFIDENCE, "verdict.confidence", p)
        for key in ("call", "confidence", "summary"):
            if not v.get(key):
                p.append(f"verdict.{key} is missing")
        reasons = d.get("reasons") or []
        if not 1 <= len(reasons) <= 5:
            p.append("reasons: give 1 to 5 key reasons")
        for i, r in enumerate(reasons):
            if isinstance(r, dict):
                cited(r, f"reasons[{i}]")
    elif v:
        p.append(f"{'an error analysis' if mode == 'analysis' else 'a bar'} has no verdict; set mode to review when results exist")
    if mode == "analysis":
        for i, r in enumerate(d.get("reasons") or []):
            if isinstance(r, dict):
                cited(r, f"reasons[{i}]")

    # ----- call-specific -----
    call = (v or {}).get("call")
    nx = d.get("next") or {}
    ops = d.get("operations") or {}
    if call == "ship":
        for fm in fms:
            if fm.get("must_pass") and meets(fm) is False:
                p.append(f"verdict.call is ship but must-pass {fm.get('id')} ({fm.get('name')}) is below its bar; "
                         f"use hold or ship-limited, or agree a new bar first (mode bar) and say why")
        for key in ("rollback", "owner"):
            if not ops.get(key):
                p.append(f"operations.{key}: a ship call needs a rollback path and a named post-launch owner")
    if call == "ship-limited":
        if not nx.get("limits"):
            p.append("next.limits: a ship-limited call says how it's limited (segment, beta, human review, feature flag)")
        if not ops.get("rollback"):
            p.append("operations.rollback: a ship-limited call needs a rollback path")
    if call == "hold" and not nx.get("fixes"):
        p.append("next.fixes: a hold call lists what to fix (failure mode ids or trust gaps) before the next review")
    if call == "stop" and not nx.get("instead"):
        p.append("next.instead: a stop call says what the team does instead")
    if mode == "bar" and not ops.get("owner"):
        p.append("operations.owner: the bar names who owns quality after launch")

    if d.get("gaps") is not None and not isinstance(d.get("gaps"), list):
        p.append("gaps should be a list of strings")
    for i, g in enumerate(d.get("gaps") or []):
        if isinstance(g, dict) and not g.get("text"):
            p.append(f"gaps[{i}] needs text")
        elif isinstance(g, dict) and g.get("by") and not DATE.fullmatch(str(g["by"])):
            p.append(f"gaps[{i}].by should be a date (YYYY-MM-DD)")
    for i, dl in enumerate(d.get("deadlines") or []):
        if not isinstance(dl, dict) or not dl.get("what") or not DATE.fullmatch(str(dl.get("date", ""))):
            p.append(f"deadlines[{i}] needs what and a date (YYYY-MM-DD)")
    for fm in d.get("failure_modes") or []:
        if fm.get("planned_cases") is not None and not (isinstance(fm["planned_cases"], int) and fm["planned_cases"] > 0):
            p.append(f"{fm.get('id')}.planned_cases should be a whole number above 0")
    if d.get("changes") is not None and not (isinstance(d["changes"], list) and all(isinstance(c, str) for c in d["changes"])):
        p.append("changes should be a list of strings")
    for key in d.get("skipped") or []:
        if d.get(key) not in (None, "", []):
            p.append(f"{key} was skipped by the user but has a value ({d.get(key)!r}); leave it out instead of guessing")
    return p


def check_analysis(d, p, cited):
    """Error analysis: how the conversations were picked and read, and each failure mode with a count and examples."""
    a = d.get("analysis")
    if not isinstance(a, dict):
        p.append("analysis is missing: say what was read (source, reviewed, failed, reviewer)")
        return
    _need(a, "source", "analysis", p)
    _need(a, "reviewer", "analysis", p)
    reviewed, failed = a.get("reviewed"), a.get("failed")
    if not isinstance(reviewed, int) or reviewed < 1:
        p.append("analysis.reviewed should be the number of conversations read and marked")
        reviewed = None
    if not isinstance(failed, int) or failed < 0:
        p.append("analysis.failed should be the number marked fail")
        failed = None
    if reviewed is not None and failed is not None and failed > reviewed:
        p.append("analysis.failed can't be more than analysis.reviewed")
    sat = a.get("last_new_at")
    rr = a.get("random_reviewed")
    if rr is not None and (not isinstance(rr, int) or rr < 0 or (reviewed and rr > reviewed)):
        p.append("analysis.random_reviewed should be how many of the reviewed conversations were picked at random")
    if sat is not None and (not isinstance(sat, int) or sat < 1 or (reviewed and sat > reviewed)):
        p.append("analysis.last_new_at should be the position (1 to reviewed) of the conversation that showed the last new failure mode")
    cited(a, "analysis")
    total = 0
    for i, fm in enumerate(d.get("failure_modes") or []):
        where = f"failure_modes[{i}]"
        n = fm.get("count")
        if not isinstance(n, int) or n < 0:
            p.append(f"{where}.count should be how many conversations failed this way")
        else:
            total += n
        rc = fm.get("random_count")
        if rc is not None and (not isinstance(rc, int) or rc < 0 or (isinstance(n, int) and rc > n)):
            p.append(f"{where}.random_count should be how many of its conversations were picked at random")
        _enum(fm.get("severity"), SEVERITY, f"{where}.severity", p)
        if fm.get("severity") is None:
            p.append(f"{where}.severity is missing (low, medium or high: how much it hurts the user when it happens)")
        ex = fm.get("examples") or []
        if isinstance(n, int) and n > 0 and not ex:
            p.append(f"{where}.examples: give 1 to 3 real examples (trace id and a short quote) so readers see what it looks like")
        for j, e in enumerate(ex):
            if not isinstance(e, dict) or not e.get("trace") or not e.get("quote"):
                p.append(f"{where}.examples[{j}] needs trace (its id) and quote")
        if fm.get("result") is not None:
            p.append(f"{where}.result: an error analysis has counts, not eval results; use mode review for results")
    if failed is not None and total > failed:
        p.append(f"failure_modes: the counts add up to {total}, more than the {failed} conversations marked fail; "
                 "count each failed conversation once, under its first failure")


def rank(fms):
    """Failure modes in page order: how much they hurt (severity) times how often (count)."""
    w = {"high": 6, "medium": 3, "low": 1}
    return sorted(fms, key=lambda fm: (-(w.get(fm.get("severity"), 1) * (fm.get("count") or 0)), -(fm.get("count") or 0)))


def trust_index(d):
    return {t.get("check"): t for t in d.get("trust", []) if isinstance(t, dict)}


def cases_needed(target, z=1.96):
    """Cases with no failure at all that a test needs before its 95% Wilson range clears the bar (0-100).
    None for a bar of 100%, which no sample can prove."""
    if not _num(target) or target >= 100:
        return None
    t = target / 100.0
    return int(math.ceil(z * z * t / (1 - t) - 1e-9))


def provable(n, z=1.96):
    """The highest bar n cases can show, even with no failure (the Wilson low end of n out of n), in percent."""
    return 100.0 * n / (n + z * z) if isinstance(n, int) and n > 0 else None


def same_person(a, b):
    """True when two role fields name the same person or team (case and punctuation ignored, either inside the other)."""
    norm = lambda x: re.sub(r"[^a-z0-9 ]+", " ", str(x or "").lower()).split()
    x, y = " ".join(norm(a)), " ".join(norm(b))
    return bool(x and y) and (x == y or (len(x) > 6 and x in y) or (len(y) > 6 and y in x))


def plan_warnings(d):
    """Warnings about the bar itself, in every mode: a test too small for its bar, a bar of 100%, one person in
    every role, and deadlines that have passed or fall before the decision."""
    out = []
    fms = d.get("failure_modes") or []
    bar = d.get("bar") or {}
    for fm in fms:
        if not fm.get("must_pass") or fm.get("result"):
            continue
        t = fm.get("target")
        label = f"{fm.get('id')} {fm.get('name')}"
        if _num(t) and t >= 100:
            out.append(f"{label} asks for 100%, which no test can prove: one more case could always fail. Check it on every "
                       f"output before it reaches anyone (a check that blocks), and set the test bar at what a sample can show, such as 99%.")
            continue
        planned = fm.get("planned_cases", bar.get("planned_cases"))
        need = cases_needed(t)
        if isinstance(planned, int) and need and planned < need:
            out.append(f"{label}: the planned {planned} cases can't show {t:g}%, even with no failure at all "
                       f"(they show at most {provable(planned):.1f}%). Plan at least {need} cases, or set the bar at what {planned} can show.")
    judge, decider, owner = bar.get("judge"), d.get("decider"), (d.get("operations") or {}).get("owner")
    if judge and (same_person(judge, decider) or same_person(judge, owner)):
        both = [n for n, v in (("decides", decider), ("owns quality after launch", owner)) if same_person(judge, v)]
        out.append(f"The same person judges what good is and {' and '.join(both)}. Whoever makes the call can't also be the one "
                   f"who says the outputs are good. Ask someone who doesn't decide, such as a senior expert in the field, to judge.")
    page = d.get("date") or ""
    for dl in d.get("deadlines") or []:
        when, what = dl.get("date") or "", dl.get("what") or ""
        if when and page and when <= page:
            out.append(f"Overdue since {fmt_day(when)}: {what}. Settle this before anything else.")
        elif when and d.get("decide_by") and when <= d["decide_by"]:
            out.append(f"Due {fmt_day(when)}, before the decision: {what}.")
    return out


def fmt_day(iso):
    try:
        y, m, dd = (int(x) for x in iso.split("-"))
        return f"{dd} {('Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec')[m - 1]} {y}"
    except (ValueError, IndexError):
        return iso


def auto_warnings(d):
    """Warnings the page always shows, whatever Claude wrote. They cap a ship call at ship-limited in spirit,
    but don't block it (the same rule as build-or-not's D11): the leader decides, the page stays honest."""
    out = plan_warnings(d)
    if d.get("mode") != "review":
        return out
    call = (d.get("verdict") or {}).get("call")
    if call not in ("ship", "ship-limited"):
        return out
    fms = d.get("failure_modes") or []
    trust = trust_index(d)
    if (d.get("bar") or {}).get("before_results") is False and call == "ship":
        out.append("The quality bar was set after the results were seen. A bar set afterwards tends to fit the results. "
                   "Treat this as ship limited, or agree the bar now and re-run.")
    grading = (trust.get("grading") or {}).get("rating")
    judged = [fm for fm in fms if fm.get("must_pass") and fm.get("check") in ("llm-judge", "mixed")]
    if call == "ship" and judged and grading in ("weak", "unknown", None):
        names = ", ".join(f"{fm.get('id')} {fm.get('name')}" for fm in judged)
        out.append(f"An AI judge scores {names}, and nobody has checked it against human labels. "
                   f"Its pass rates may be wrong in either direction. Check 30-50 of its grades by hand before a full launch.")
    for fm in fms:
        if not fm.get("must_pass"):
            continue
        r = fm.get("result") or {}
        ci = wilson(r.get("pass_rate"), r.get("cases"))
        k = fm.get("every_time")
        if ci and call == "ship" and not (isinstance(k, int) and k > 1) and meets(fm) and ci[0] < fm.get("target", 0):
            out.append(f"{fm.get('id')} {fm.get('name')}: {r['pass_rate']:g}% on {r['cases']} cases could really be as low as "
                       f"{ci[0]:.0f}%, under the {fm['target']:g}% bar. More cases would settle it.")
        if isinstance(k, int) and k > 1 and _num(r.get("pass_rate")) and not _num(r.get("all_runs_pass_rate")):
            est = every_time(r["pass_rate"], k)
            if est is not None and est < fm.get("target", 0) <= r["pass_rate"]:
                out.append(f"{fm.get('id')} {fm.get('name')} must work {k} times in a row. At {r['pass_rate']:g}% per run, "
                           f"that happens about {est:.0f}% of the time, under the {fm['target']:g}% bar.")
    return out


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    problems = check(load(argv[1]))
    for prob in problems:
        print("-", prob)
    if not problems:
        print("OK")
    return 1 if problems else 0


SENSITIVE = [
    (r"[\w.+-]+@[\w-]+\.[\w.]+", "an email address"),
    (r"\+?\d[\d ()-]{8,}\d", "a phone number"),
    (r"\b(between us|off the record|in confidence|confidential|don'?t tell|not for sharing|rumou?r)\b", "something said in confidence"),
    (r"\b(salary|salaries|performance review|sick leave|fired|firing|lay ?offs?|redundanc\w*)\b", "people data"),
]


DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")


def sharing_flags(d):
    """Text on the page that may not be meant for its readers. A prompt for the sharing check, not a verdict."""
    out = []

    def scan(value, where):
        if isinstance(value, str):
            for pat, kind in SENSITIVE:
                m = re.search(pat, value, re.I)
                if m and kind == "a phone number" and DATE.search(m.group(0)):
                    m = None
                if m:
                    out.append(f"{where} has {kind} ({m.group(0)!r}): ask before sharing")
        elif isinstance(value, dict):
            for k, v in value.items():
                if k not in ("skipped", "date", "decide_by", "set_on", "mode", "status", "lang", "schema_version", "file_version"):
                    scan(v, f"{where}.{k}" if where else k)
        elif isinstance(value, list):
            for i, v in enumerate(value):
                scan(v, f"{where}[{i}]")
    scan(d, "")
    return out


if __name__ == "__main__":
    sys.exit(main(sys.argv))
