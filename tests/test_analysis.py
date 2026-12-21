import copy
import json
import os
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "ship-ai-or-not", "scripts"))
import analyse as A  # noqa: E402
import decision as D  # noqa: E402
import render as R  # noqa: E402
import review_sheet as RS  # noqa: E402
import sample_traces as S  # noqa: E402
import theme as T  # noqa: E402

EX = os.path.join(REPO, "examples", "support-assistant-analysis")


def ex(name):
    with open(os.path.join(EX, name), encoding="utf-8") as fh:
        return json.load(fh)


class AnalysisCheckTests(unittest.TestCase):
    def test_example_is_valid(self):
        self.assertEqual(D.check(ex("decision.json")), [])

    def test_counts_cannot_exceed_fails(self):
        d = ex("decision.json")
        d["failure_modes"][0]["count"] = 99
        self.assertTrue(any("add up to" in p for p in D.check(d)))

    def test_needs_examples_and_severity(self):
        d = ex("decision.json")
        d["failure_modes"][0]["examples"] = []
        del d["failure_modes"][1]["severity"]
        probs = D.check(d)
        self.assertTrue(any("examples" in p for p in probs))
        self.assertTrue(any("severity is missing" in p for p in probs))

    def test_no_verdict_and_no_results(self):
        d = ex("decision.json")
        d["verdict"] = {"call": "ship", "confidence": "high", "summary": "x"}
        d["failure_modes"][0]["result"] = {"pass_rate": 90, "cases": 10, "evidence": ["E2"]}
        probs = D.check(d)
        self.assertTrue(any("no verdict" in p for p in probs))
        self.assertTrue(any("counts, not eval results" in p for p in probs))

    def test_analysis_block_needed(self):
        d = ex("decision.json")
        del d["analysis"]
        self.assertTrue(any(p.startswith("analysis is missing") for p in D.check(d)))

    def test_rank_puts_severe_first(self):
        fms = [{"id": "a", "count": 4, "severity": "low"}, {"id": "b", "count": 1, "severity": "high"},
               {"id": "c", "count": 12, "severity": "high"}]
        self.assertEqual([f["id"] for f in D.rank(fms)], ["c", "b", "a"])


class AnalysisPageTests(unittest.TestCase):
    def test_findings_page(self):
        html = R.render(ex("decision.json"), T.default())
        self.assertIn("What goes wrong", html)
        self.assertIn("Error analysis", html)
        self.assertIn('id="found"', html)
        self.assertIn("of 79 read", html)
        self.assertIn("picked at random", html)
        self.assertIn("last new failure mode turned up at conversation 29 of 79", html)
        self.assertIn("Customer: ", html)
        self.assertNotIn('class="scorecard"', html)
        self.assertLess(html.index('id="fm-F1"'), html.index('id="fm-F3"'))

    def test_not_enough_read(self):
        d = ex("decision.json")
        d["analysis"]["last_new_at"] = 75
        self.assertIn("more problems may still turn up", R.render(d, T.default()))


class SampleTests(unittest.TestCase):
    def rows(self):
        out = []
        for i in range(100):
            out.append({"trace_id": f"t{i}", "input": f"q{i}", "output": f"a{i}",
                        "feedback": "down" if i % 10 == 0 else None})
        return out

    def test_flagged_share(self):
        picked = S.sample(self.rows(), n=20, flagged_share=0.5, seed=1)
        self.assertEqual(len(picked), 20)
        self.assertEqual(sum(1 for p in picked if p["why"] != "random"), 10)
        self.assertEqual(len({p["id"] for p in picked}), 20)
        self.assertEqual(picked[0]["turns"][0]["role"], "user")

    def test_reads_message_lists_and_nested_input(self):
        row = {"id": "x", "input": {"messages": [{"role": "user", "content": "hi"}]}, "output": {"content": "hello"}}
        self.assertEqual(S.turns(row), [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "hello"}])
        row = {"messages": json.dumps([{"role": "user", "content": "a"}, {"role": "assistant", "content": "b"}])}
        self.assertEqual(len(S.turns(row)), 2)

    def test_negative_feedback(self):
        self.assertTrue(S._negative_feedback("thumbs_down"))
        self.assertTrue(S._negative_feedback(2))      # 2 of 5
        self.assertFalse(S._negative_feedback(1))     # 1 on a 0-1 scale is good
        self.assertTrue(S._negative_feedback(0.2))
        self.assertFalse(S._negative_feedback(4))
        self.assertFalse(S._negative_feedback("up"))

    def test_example_export(self):
        rows = S.read_rows(os.path.join(EX, "traces.jsonl"))
        self.assertEqual(len(rows), 240)
        self.assertEqual(len(S.sample(rows, n=80)), 80)


class SheetTests(unittest.TestCase):
    def test_hostile_text_stays_text(self):
        sample = {"source": "x", "conversations": [
            {"id": "a", "why": "random", "turns": [{"role": "user", "content": "</script><script>alert(1)</script>"}]}]}
        html = RS.build(sample, {"a": {"verdict": "fail", "note": "<b>x</b>"}})
        data = html.split('id="data">', 1)[1].split("</script>", 1)[0]
        self.assertNotIn("<", data)
        self.assertEqual(json.loads(data)["conversations"][0]["turns"][0]["content"], "</script><script>alert(1)</script>")
        self.assertIn("Content-Security-Policy", html)
        self.assertIn("connect-src 'none'", html)

    def test_example_sheet(self):
        html = RS.build(ex("sample.json"), reviewer="Support quality lead")
        self.assertIn("Read and mark: 80 conversations", html)
        self.assertIn("Save labels", html)


class AnalyseTests(unittest.TestCase):
    def test_summary(self):
        s = A.summary(ex("labels.json"))
        self.assertEqual((s["reviewed"], s["failed"], s["skipped"]), (79, 30, 1))
        self.assertEqual(len(s["notes"]), 30)

    def test_count_and_saturation(self):
        res = A.count(ex("labels.json"), ex("groups.json"), ex("sample.json"))
        self.assertEqual(res["problems"], [])
        self.assertEqual(res["ungrouped"], [])
        self.assertEqual(sum(f["count"] for f in res["failure_modes"]), 30)
        self.assertTrue(res["saturation"]["saturated"])
        f1 = next(f for f in res["failure_modes"] if f["id"] == "F1")
        self.assertTrue(f1["examples"][0]["asked"])
        self.assertNotEqual(f1["examples"][0]["quote"], f1["examples"][1]["quote"])

    def test_double_grouping_is_a_problem(self):
        g = ex("groups.json")
        g["F2"]["traces"].append(g["F1"]["traces"][0])
        self.assertTrue(any("in both" in p for p in A.count(ex("labels.json"), g)["problems"]))

    def test_not_saturated(self):
        lab = ex("labels.json")
        g = ex("groups.json")
        last = [x for x in A.labels_in_order(lab) if x["verdict"] == "fail"][-1]["id"]
        for k in g:
            if last in g[k]["traces"]:
                g[k]["traces"].remove(last)
        g["F9"] = {"name": "Late", "definition": "x", "severity": "low", "traces": [last]}
        self.assertFalse(A.count(lab, g)["saturation"]["saturated"])

    def test_to_bar(self):
        bar = A.to_bar(ex("decision.json"))
        self.assertEqual(bar["mode"], "bar")
        self.assertEqual(len(bar["failure_modes"]), 5)
        self.assertEqual(bar["bar"]["judge"], "Support quality lead")
        high = [f for f in bar["failure_modes"] if f["must_pass"]]
        self.assertEqual(len(high), 4)
        probs = D.check(bar)
        self.assertTrue(any("operations.owner" in p for p in probs))


if __name__ == "__main__":
    unittest.main()
