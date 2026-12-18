import json
import os
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "ship-ai-or-not", "scripts"))
import import_results as I  # noqa: E402

CSV_CASE = os.path.join(REPO, "ship-ai-or-not", "evals", "csv-results", "files", "run-2026-12-15.csv")


def write(tmp, name, text):
    path = os.path.join(tmp, name)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


def by_name(summary):
    return {s["name"]: s for s in summary}


class ImportTests(unittest.TestCase):
    def test_wide_csv(self):
        s = by_name(I.summarise(I.read_rows(CSV_CASE)))
        self.assertEqual(s["answer_correct"]["cases"], 120)
        self.assertAlmostEqual(s["answer_correct"]["pass_rate"], 89.2)
        self.assertEqual(s["no_offensive_content"]["pass_rate"], 100.0)
        self.assertNotIn("case_id", s)

    def test_long_rows_with_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = write(tmp, "long.csv", "case_id,run,name,value\nq1,1,acc,1\nq1,2,acc,1\nq1,3,acc,0\n"
                                       "q2,1,acc,true\nq2,2,acc,pass\nq2,3,acc,1\n")
            s = by_name(I.summarise(I.read_rows(p)))["acc"]
        self.assertEqual(s["cases"], 2)
        self.assertEqual(s["runs_per_case"], 3)
        self.assertAlmostEqual(s["pass_rate"], 83.3)
        self.assertEqual(s["all_runs_pass_rate"], 50.0)
        fm = I.draft_modes([s])[0]
        self.assertEqual(fm["every_time"], 3)
        self.assertEqual(fm["result"]["all_runs_pass_rate"], 50.0)

    def test_scores_jsonl_and_threshold(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = write(tmp, "bt.jsonl", '{"id":"a","scores":{"helpful":0.9}}\n{"id":"b","scores":{"helpful":0.6}}\n')
            low = by_name(I.summarise(I.read_rows(p), 0.5))["helpful"]
            high = by_name(I.summarise(I.read_rows(p), 0.7))["helpful"]
        self.assertEqual(low["pass_rate"], 100.0)
        self.assertEqual(high["pass_rate"], 50.0)
        self.assertFalse(low["binary"])

    def test_cli_json(self):
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(I.main([CSV_CASE, "--json"]), 0)
        self.assertEqual(len(json.loads(buf.getvalue())["failure_modes"]), 3)

    def test_nothing_to_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = write(tmp, "notes.csv", "question,answer\nhi,hello\n")
            self.assertEqual(I.summarise(I.read_rows(p)), [])


if __name__ == "__main__":
    unittest.main()
