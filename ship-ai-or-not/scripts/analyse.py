#!/usr/bin/env python3
"""Count what the review found, check whether enough was read, and turn the findings into a quality bar.
Standard library only.

  python analyse.py summary labels.json
      Marked, passed, failed and skipped, and every fail note in review order, for grouping.

  python analyse.py count labels.json groups.json [--sample sample.json] [--json]
      groups.json names each failure mode and the conversations in it:
        {"F1": {"name": "Wrong return rule", "definition": "States a return rule that contradicts the policy",
                "severity": "high", "traces": ["tr-0233", "tr-0101"]}, ...}
      Prints a count per failure mode, the failed conversations not in any group yet, and the saturation check:
      where in the review the last new failure mode turned up. With --json, prints the "analysis" block and
      "failure_modes" for decision.json (examples quoted from the sample when --sample is given).

  python analyse.py to-bar decision.json -o bar.json
      Starts a quality bar (mode "bar") from an error analysis: the same failure modes, with the
      bar, the check and must-pass left for the user to agree. The new file won't pass the check until they are.
"""
import argparse
import json
import sys

QUIET_TAIL = 0.25   # saturated when the last quarter of the review turned up no new failure mode
MIN_TAIL = 15       # ... and that quarter is at least this many conversations


def _short(text, n=200):
    text = " ".join(str(text).split())
    return text if len(text) <= n else text[: n - 3].rstrip() + "..."


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def labels_in_order(lab):
    rows = [x for x in lab.get("labels", []) if x.get("verdict") in ("pass", "fail", "skip")]
    return sorted(rows, key=lambda x: x.get("position") or 0)


def summary(lab):
    rows = labels_in_order(lab)
    marked = [x for x in rows if x["verdict"] in ("pass", "fail")]
    fails = [x for x in rows if x["verdict"] == "fail"]
    return {
        "reviewer": lab.get("reviewer") or "",
        "reviewed": len(marked),
        "passed": sum(1 for x in rows if x["verdict"] == "pass"),
        "failed": len(fails),
        "skipped": sum(1 for x in rows if x["verdict"] == "skip"),
        "not_marked": (lab.get("conversations") or len(lab.get("labels", []))) - len(rows),
        "from_suggestion": sum(1 for x in rows if x.get("from_suggestion")),
        "fails_without_note": [x["id"] for x in fails if not (x.get("note") or "").strip()],
        "notes": [{"id": x["id"], "position": x.get("position"), "note": x.get("note", "")} for x in fails],
    }


def saturation(lab, groups):
    """Position, among the marked conversations, where each failure mode first turned up."""
    where = {}
    for gid, g in groups.items():
        for t in g.get("traces", []):
            where.setdefault(t, []).append(gid)
    first, n = {}, 0
    for x in labels_in_order(lab):
        if x["verdict"] not in ("pass", "fail"):
            continue
        n += 1
        if x["verdict"] == "fail":
            for gid in where.get(x["id"], []):
                first.setdefault(gid, n)
    last = max(first.values()) if first else None
    quiet = n - last if last else n
    saturated = bool(last) and quiet >= max(MIN_TAIL, int(QUIET_TAIL * n))
    return first, last, n, quiet, saturated


def count(lab, groups, sample=None):
    rows = {x["id"]: x for x in labels_in_order(lab)}
    failed = {i for i, x in rows.items() if x["verdict"] == "fail"}
    seen, problems, modes = {}, [], []
    for gid, g in groups.items():
        traces = g.get("traces", [])
        for t in traces:
            if t not in rows:
                problems.append(f"{gid}: {t} is not in the labels")
            elif rows[t]["verdict"] != "fail":
                problems.append(f"{gid}: {t} was marked {rows[t]['verdict']}, not fail")
            if t in seen:
                problems.append(f"{t} is in both {seen[t]} and {gid}; keep it under its first failure only")
            seen[t] = gid
        modes.append((gid, g, [t for t in traces if t in failed]))
    ungrouped = sorted(failed - set(seen), key=lambda i: rows[i].get("position") or 0)
    first, last, n, quiet, saturated = saturation(lab, groups)
    turns = {}
    if sample:
        turns = {c["id"]: c.get("turns", []) for c in sample.get("conversations", [])}
    out_modes = []
    for gid, g, traces in modes:
        examples, quotes = [], set()
        for t in traces:
            if len(examples) == 2:
                break
            ex = {"trace": t, "quote": rows[t].get("note", "")}
            tt = turns.get(t, [])
            for k, m in enumerate(tt):
                if str(m.get("role", "")).lower() in ("assistant", "ai", "bot"):
                    ex["quote"] = _short(m.get("content", ""))
                    users = [u.get("content", "") for u in tt[:k] if str(u.get("role", "")).lower() not in ("assistant", "ai", "bot", "system")]
                    if users:
                        ex["asked"] = _short(users[-1])
                    break
            if ex["quote"] in quotes:
                continue
            quotes.add(ex["quote"])
            examples.append(ex)
        rnd = sum(1 for t in traces if rows[t].get("why") == "random")
        fm = {"id": gid, "name": g.get("name", ""), "definition": g.get("definition", ""), "count": len(traces),
              "random_count": rnd if any(x.get("why") for x in rows.values()) else None,
              "severity": g.get("severity"), "examples": examples, "first_seen": first.get(gid)}
        out_modes.append(fm)
    s = summary(lab)
    return {
        "analysis": {"reviewer": s["reviewer"], "reviewed": s["reviewed"], "failed": s["failed"],
                     "random_reviewed": sum(1 for x in rows.values() if x.get("why") == "random" and x["verdict"] in ("pass", "fail")),
                     "skipped": s["skipped"], "from_suggestion": s["from_suggestion"], "last_new_at": last},
        "failure_modes": out_modes,
        "ungrouped": ungrouped,
        "problems": problems,
        "saturation": {"reviewed": n, "last_new_at": last, "quiet_after": quiet, "saturated": saturated},
    }


def to_bar(d):
    bar = {k: d[k] for k in ("title", "feature", "lang", "decider", "prepared_by", "stakes", "evidence", "assumptions", "gaps")
           if k in d}
    bar.update({
        "question": f"What must {d.get('feature', 'the feature')} get right before launch?",
        "date": d.get("date"),
        "mode": "bar",
        "status": "draft",
        "bar": {"judge": (d.get("analysis") or {}).get("reviewer"), "before_results": True},
        "failure_modes": [],
        "operations": {},
        "next": {"steps": ["Agree a pass rate for each failure mode, and which ones must pass before launch",
                           "Decide how each is checked: code, an AI judge (checked against the reviewer's labels), or a person"]},
    })
    for fm in d.get("failure_modes", []):
        bar["failure_modes"].append({
            "id": fm.get("id"), "name": fm.get("name"), "definition": fm.get("definition"),
            "check": fm.get("check"), "target": fm.get("target"),
            "must_pass": fm.get("severity") == "high" or None,
            "evidence": fm.get("evidence", []),
        })
    return bar


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a1 = sub.add_parser("summary")
    a1.add_argument("labels")
    a1.add_argument("--json", action="store_true")
    a2 = sub.add_parser("count")
    a2.add_argument("labels")
    a2.add_argument("groups")
    a2.add_argument("--sample")
    a2.add_argument("--json", action="store_true")
    a3 = sub.add_parser("to-bar")
    a3.add_argument("decision")
    a3.add_argument("-o", "--out", default="bar.json")
    a = ap.parse_args(argv)

    if a.cmd == "summary":
        s = summary(load(a.labels))
        if a.json:
            print(json.dumps(s, indent=1, ensure_ascii=False))
            return 0
        print(f"{s['reviewed']} marked ({s['passed']} pass, {s['failed']} fail), {s['skipped']} skipped, {s['not_marked']} not marked yet"
              + (f"; reviewer: {s['reviewer']}" if s["reviewer"] else ""))
        if s["from_suggestion"]:
            print(f"{s['from_suggestion']} labels were taken from Claude's suggestions")
        if s["fails_without_note"]:
            print(f"Fails with no note ({len(s['fails_without_note'])}): {', '.join(s['fails_without_note'])}. Ask the reviewer what went wrong.")
        print("Fail notes, in review order:")
        for x in s["notes"]:
            print(f"  {x['position']:>3}  {x['id']}: {x['note']}")
        return 0

    if a.cmd == "count":
        res = count(load(a.labels), load(a.groups), load(a.sample) if a.sample else None)
        if a.json:
            out = {"analysis": res["analysis"], "failure_modes": res["failure_modes"]}
            print(json.dumps(out, indent=1, ensure_ascii=False))
            return 1 if res["problems"] else 0
        an = res["analysis"]
        print(f"{an['failed']} of {an['reviewed']} conversations failed")
        for fm in res["failure_modes"]:
            print(f"- {fm['id']} {fm['name']}: {fm['count']} ({fm.get('severity') or 'severity not set'}), first seen at {fm['first_seen']}")
        if res["ungrouped"]:
            print(f"Not in any group yet ({len(res['ungrouped'])}): {', '.join(res['ungrouped'])}")
        sat = res["saturation"]
        if sat["last_new_at"]:
            msg = (f"The last new failure mode turned up at conversation {sat['last_new_at']} of {sat['reviewed']}; "
                   f"the {sat['quiet_after']} after it found nothing new.")
            print(msg + (" That's enough reading." if sat["saturated"] else
                         " Read about 20 more before trusting the list: new problems may still be turning up."))
        for prob in res["problems"]:
            print("problem:", prob)
        return 1 if res["problems"] else 0

    bar = to_bar(load(a.decision))
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(bar, fh, indent=2, ensure_ascii=False)
    print(f"Wrote {a.out}: a draft bar with {len(bar['failure_modes'])} failure modes. "
          "Still to agree: target, check and must_pass for each, and operations (owner, rollback, rollout).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
