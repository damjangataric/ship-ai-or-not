#!/usr/bin/env python3
"""Load and check a decision.json file. Standard library only.

The JSON file is the saved state of an ship-ai-or-not run: Claude writes it, render.py turns it into the page.
It has two modes:
  "bar"     the quality bar, agreed before results exist (failure modes, thresholds, who judges, rollout)
  "review"  the readiness review: results against the bar, a trust check on the results, and a ship call
check() returns a list of problems; an empty list means the file is fine to render.

Usage:
  python decision.py path/to/decision.json      print problems, exit 1 if any
"""
import json
import math
import re
import sys

MODES = ("bar", "review")
CALLS = ("ship", "ship-limited", "hold", "stop")
CONFIDENCE = ("low", "medium", "high")
STATUSES = ("draft", "final")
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
        p.append("decision.mode is missing (bar or review)")
    _enum(mode, MODES, "decision.mode", p)
    _enum(d.get("status", "draft"), STATUSES, "decision.status", p)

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
        if fm.get("check") is None:
            p.append(f"{where}.check is missing (code, llm-judge, human or mixed)")
        if not _num(fm.get("target")) or not 0 <= fm["target"] <= 100:
            p.append(f"{where}.target should be the pass rate needed, 0-100")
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
        p.append("a bar has no verdict yet; set mode to review when results exist")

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
    for key in d.get("skipped") or []:
        if d.get(key) not in (None, "", []):
            p.append(f"{key} was skipped by the user but has a value ({d.get(key)!r}); leave it out instead of guessing")
    return p


def trust_index(d):
    return {t.get("check"): t for t in d.get("trust", []) if isinstance(t, dict)}


def auto_warnings(d):
    """Warnings the page always shows, whatever Claude wrote. They cap a ship call at ship-limited in spirit,
    but don't block it (the same rule as build-or-not's D11): the leader decides, the page stays honest."""
    out = []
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
                if k not in ("skipped", "date", "decide_by", "set_on", "mode", "status", "lang", "schema_version"):
                    scan(v, f"{where}.{k}" if where else k)
        elif isinstance(value, list):
            for i, v in enumerate(value):
                scan(v, f"{where}[{i}]")
    scan(d, "")
    return out


if __name__ == "__main__":
    sys.exit(main(sys.argv))
