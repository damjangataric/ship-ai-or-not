#!/usr/bin/env python3
"""Turn an eval export into draft results per failure mode, so the review can start from the numbers.
Standard library only.

Reads CSV, JSON or JSONL in the shapes eval tools export:
  wide     one row per case, one 0/1 (or true/false, pass/fail) column per failure mode
           case_id,answer_correct,same_language
           q001,1,1
  long     one row per case and score
           case_id,name,value          (Langfuse score exports use name/value/traceId)
  scores   JSON or JSONL rows with a "scores" object (Braintrust exports)
           {"id": "q001", "scores": {"answer_correct": 1, "tone": 0.6}}
A column named run, repetition, attempt, epoch or trial marks repeated runs of the same case;
then the all-runs pass rate is measured as well.

Usage:
  python import_results.py run.csv                     summary in plain words
  python import_results.py run.csv --json              draft failure_modes for decision.json
  python import_results.py run.csv --threshold 0.7     what counts as a pass for scores between 0 and 1 (default 0.5)

It drafts results only. The bar, how each mode is checked and which ones must pass still come
from the user, and every result still needs an evidence item that names the file.
"""
import argparse
import csv
import json
import os
import sys
from collections import OrderedDict

CASE_KEYS = ("case_id", "case", "id", "example_id", "input_id", "traceid", "trace_id", "question_id", "row_id")
RUN_KEYS = ("run", "repetition", "attempt", "epoch", "trial", "run_id", "rep")
NAME_KEYS = ("failure_mode", "score_name", "name", "metric", "scorer", "eval", "check")
VALUE_KEYS = ("passed", "pass", "value", "score", "result", "outcome")
TRUE = {"1", "true", "yes", "pass", "passed", "y", "ok", "correct"}
FALSE = {"0", "false", "no", "fail", "failed", "n", "incorrect", "wrong"}
SKIP_COLS = set(CASE_KEYS) | set(RUN_KEYS) | {"input", "output", "expected", "question", "answer", "prompt",
                                              "response", "notes", "comment", "timestamp", "created_at", "model",
                                              "metadata", "tags", "latency", "cost", "tokens", "duration"}


def _key(row, options):
    low = {k.lower().strip(): k for k in row}
    for o in options:
        if o in low:
            return low[o]
    return None


def to_pass(v, threshold):
    """Returns (passed, was_binary) or (None, None) for a value that isn't a score."""
    if v is None:
        return None, None
    if isinstance(v, bool):
        return v, True
    s = str(v).strip().lower()
    if s == "":
        return None, None
    if s in TRUE:
        return True, True
    if s in FALSE:
        return False, True
    try:
        x = float(s.rstrip("%"))
    except ValueError:
        return None, None
    if s.endswith("%") or x > 1:
        x = x / 100.0
    if not 0 <= x <= 1:
        return None, None
    return x >= threshold, x in (0.0, 1.0)


def read_rows(path):
    ext = os.path.splitext(path)[1].lower()
    with open(path, encoding="utf-8-sig") as fh:
        if ext in (".json", ".jsonl", ".ndjson"):
            text = fh.read().strip()
            if text.startswith("["):
                return json.loads(text)
            if text.startswith("{") and "\n" not in text:
                obj = json.loads(text)
                return obj.get("rows") or obj.get("data") or obj.get("results") or [obj]
            return [json.loads(line) for line in text.splitlines() if line.strip()]
        sample = fh.read(4096)
        fh.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        return list(csv.DictReader(fh, dialect=dialect))


def observations(rows, threshold):
    """Yields (mode, case, run, passed, binary)."""
    if not rows:
        return
    first = rows[0]
    case_k = _key(first, CASE_KEYS)
    run_k = _key(first, RUN_KEYS)
    for i, row in enumerate(rows):
        case = str(row.get(case_k)) if case_k else str(i + 1)
        run = str(row.get(run_k)) if run_k else "1"
        if isinstance(row.get("scores"), dict):
            for name, v in row["scores"].items():
                p, b = to_pass(v, threshold)
                if p is not None:
                    yield name, case, run, p, b
            continue
        name_k, value_k = _key(row, NAME_KEYS), _key(row, VALUE_KEYS)
        if name_k and value_k:
            p, b = to_pass(row.get(value_k), threshold)
            if p is not None:
                yield str(row[name_k]), case, run, p, b
            continue
        for col, v in row.items():
            if col is None or col.lower().strip() in SKIP_COLS:
                continue
            p, b = to_pass(v, threshold)
            if p is not None:
                yield col.strip(), case, run, p, b


def summarise(rows, threshold=0.5):
    modes = OrderedDict()
    for name, case, run, p, b in observations(rows, threshold):
        m = modes.setdefault(name, {"runs": OrderedDict(), "binary": True})
        m["runs"].setdefault(case, []).append(p)
        m["binary"] = m["binary"] and bool(b)
    out = []
    for name, m in modes.items():
        results = [p for ps in m["runs"].values() for p in ps]
        cases = len(m["runs"])
        k = max(len(ps) for ps in m["runs"].values())
        item = {"name": name, "cases": cases, "pass_rate": round(100.0 * sum(results) / len(results), 1),
                "runs_per_case": k, "binary": m["binary"]}
        if k > 1:
            full = [ps for ps in m["runs"].values() if len(ps) == k]
            item["all_runs_pass_rate"] = round(100.0 * sum(all(ps) for ps in full) / len(full), 1) if full else None
        out.append(item)
    return out


def draft_modes(summary):
    fms = []
    for i, s in enumerate(summary, 1):
        r = {"pass_rate": s["pass_rate"], "cases": s["cases"], "evidence": ["E?"]}
        fm = {"id": f"F{i}", "name": s["name"].replace("_", " ").capitalize(), "definition": "", "check": "", "target": None,
              "must_pass": None, "result": r}
        if s["runs_per_case"] > 1:
            fm["every_time"] = s["runs_per_case"]
            if s.get("all_runs_pass_rate") is not None:
                r["all_runs_pass_rate"] = s["all_runs_pass_rate"]
        fms.append(fm)
    return fms


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--threshold", type=float, default=0.5, help="pass at or above this, for scores between 0 and 1 (default 0.5)")
    ap.add_argument("--json", action="store_true", help="print draft failure_modes for decision.json")
    a = ap.parse_args(argv)
    try:
        rows = read_rows(a.file)
    except (OSError, ValueError, csv.Error) as err:
        print(f"Could not read {a.file}: {err}", file=sys.stderr)
        return 1
    summary = summarise(rows, a.threshold)
    if not summary:
        print("No pass/fail or score columns found. Expected one 0/1 column per failure mode, name/value rows, "
              "or rows with a scores object.", file=sys.stderr)
        return 1
    if a.json:
        print(json.dumps({"failure_modes": draft_modes(summary)}, indent=2))
        return 0
    print(f"{a.file}: {len(rows)} rows, {len(summary)} scores")
    for s in summary:
        line = f"- {s['name']}: {s['pass_rate']:g}% pass on {s['cases']} cases"
        if s["runs_per_case"] > 1:
            line += f", {s['runs_per_case']} runs each"
            if s.get("all_runs_pass_rate") is not None:
                line += f", {s['all_runs_pass_rate']:g}% pass every run"
        if not s["binary"]:
            line += f" (scores between 0 and 1: pass at {a.threshold:g} or more; ask what the team counts as a pass)"
        print(line)
    print("Next: match each score to a failure mode in the bar, and cite this file as evidence.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
