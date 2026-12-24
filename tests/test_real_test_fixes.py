"""Fixes from the first real-product test: test size against the bar, 100% bars, roles, deadlines, draft bars,
open questions, what changed, the Alpine look and images in the review sheet."""
import base64
import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(REPO, "ship-ai-or-not", "scripts")
sys.path.insert(0, SCRIPTS)
import decision as D  # noqa: E402
import render as R  # noqa: E402
import review_sheet as RS  # noqa: E402
import theme as T  # noqa: E402
import versioning as V  # noqa: E402

BAR = os.path.join(REPO, "examples", "ask-billy-bar", "decision.json")
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")


def bar():
    d = D.load(BAR)
    d.pop("file_version", None)
    return d


class SampleSize(unittest.TestCase):
    def test_cases_needed(self):
        self.assertEqual(D.cases_needed(95), 73)
        self.assertEqual(D.cases_needed(99), 381)
        self.assertEqual(D.cases_needed(99.5), 765)
        self.assertIsNone(D.cases_needed(100))
        self.assertAlmostEqual(D.provable(300), 98.7, places=1)

    def test_too_few_planned_cases_warn(self):
        d = bar()
        for f in d["failure_modes"]:
            f.pop("planned_cases", None)
        d["bar"]["planned_cases"] = 300
        w = " ".join(D.auto_warnings(d))
        self.assertIn("can't show 99%", w)
        self.assertIn("at least 381", w)
        d["failure_modes"][0]["planned_cases"] = 400
        self.assertNotIn("can't show 99%", " ".join(D.auto_warnings(d)))

    def test_hundred_percent_bar_warns(self):
        d = bar()
        d["failure_modes"][0]["target"] = 100
        self.assertIn("no test can prove", " ".join(D.auto_warnings(d)))
        html = R.render(d, T.default())
        self.assertIn("never, checked on every output", html)


class Roles(unittest.TestCase):
    def test_judge_who_decides_warns(self):
        d = bar()
        d["bar"]["judge"] = d["decider"]
        self.assertIn("same person judges", " ".join(D.auto_warnings(d)))

    def test_different_people_dont_warn(self):
        self.assertNotIn("same person judges", " ".join(D.auto_warnings(bar())))


class Deadlines(unittest.TestCase):
    def test_overdue_goes_to_the_top(self):
        d = bar()
        d["deadlines"] = [{"what": "Agree the label with legal", "date": "2027-01-02"}]
        self.assertEqual(D.check(d), [])
        self.assertIn("Overdue since 2 Jan 2027", " ".join(D.auto_warnings(d)))

    def test_bad_deadline_is_a_problem(self):
        d = bar()
        d["deadlines"] = [{"what": "x", "date": "soon"}]
        self.assertTrue(any("deadlines" in p for p in D.check(d)))


class DraftBar(unittest.TestCase):
    def test_not_agreed_says_draft(self):
        d = bar()
        d["bar"].pop("agreed_by", None)
        html = R.render(d, T.default())
        self.assertIn("Draft, not yet agreed", html)
        self.assertIn("Not yet agreed by the people who decide", html)

    def test_agreed_says_agreed(self):
        d = bar()
        d["bar"]["agreed_by"] = "Greta Steinbock, CPO"
        html = R.render(d, T.default())
        self.assertIn("Agreed before results", html)
        self.assertIn("by Greta Steinbock, CPO", html)

    def test_agreed_without_timing_claims_no_timing(self):
        d = bar()
        d["bar"]["agreed_by"] = "Greta Steinbock, CPO"
        d["bar"].pop("before_results", None)
        html = R.render(d, T.default())
        self.assertNotIn("Agreed before results", html)
        self.assertIn(">Agreed<", html)

    def test_must_pass_reads_as_an_allowance(self):
        html = R.render(bar(), T.default())
        self.assertIn("in at most 1% of cases", html)
        self.assertNotIn("at least 99% pass", html)


class OpenQuestions(unittest.TestCase):
    def test_note_offers_and_stops(self):
        d = bar()
        d["gaps"] = ["a", {"text": "b", "who": "Legal", "by": "2027-01-20"}]
        self.assertIn("Go through what's still open? 2 open questions", R.open_note(d))
        d["open_questions"] = "no"
        self.assertIsNone(R.open_note(d))
        d["open_questions"] = "maybe"
        self.assertTrue(any("open_questions" in p for p in D.check(d)))

    def test_owner_and_date_on_the_page(self):
        d = bar()
        d["gaps"] = [{"text": "Which label the image needs", "who": "Legal", "by": "2027-01-20"}]
        self.assertIn("(Legal, by 20 Jan 2027)", R.render(d, T.default()))

    def test_open_questions_answer_is_not_a_new_version(self):
        d = bar()
        a = V.fingerprint(d, "page")
        d["open_questions"] = "later"
        self.assertEqual(a, V.fingerprint(d, "page"))


class Changes(unittest.TestCase):
    def test_shown_from_version_two(self):
        d = bar()
        d["changes"] = ["Judge is now the support lead"]
        self.assertNotIn("What changed since", R.render(d, T.default(), version=1))
        self.assertIn("What changed since v1", R.render(d, T.default(), version=2))


class Alpine(unittest.TestCase):
    def test_initials_and_name(self):
        d = bar()
        d["company"] = "Blue Lantern"
        th = T.resolve(look="alpine", company=d["company"])
        html = R.render(d, th)
        self.assertIn("co-mark", html)
        self.assertIn(">BL<", html)
        self.assertNotIn("Vertigoat", html.replace(d["feature"], ""))


class Images(unittest.TestCase):
    def test_sheet_embeds_local_images_and_links_web_ones(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "cover-1.png"), "wb") as fh:
                fh.write(PNG)
            sample = {"source": "covers.csv", "conversations": [{"id": "c1", "turns": [
                {"role": "user", "content": "Brief: boots"},
                {"role": "assistant", "content": "[image] cover-1.png"},
                {"role": "assistant", "content": "https://example.com/x.png"}]}]}
            notes = []
            html = RS.build(sample, folders=[tmp], notes=notes)
            self.assertIn("data:image/png;base64,", html)
            self.assertIn("https://example.com/x.png", html)
            self.assertEqual(notes, [])

    def test_sampler_keeps_an_image_column(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "covers.csv")
            with open(src, "w", encoding="utf-8") as fh:
                fh.write("id,input,image\nc1,Brief one,cover-1.png\n")
            out = os.path.join(tmp, "sample.json")
            subprocess.run([sys.executable, os.path.join(SCRIPTS, "sample_traces.py"), src, "-o", out, "--n", "1"],
                           check=True, capture_output=True)
            with open(out, encoding="utf-8") as fh:
                turns = json.load(fh)["conversations"][0]["turns"]
            self.assertEqual(turns[-1], {"role": "assistant", "content": "[image] cover-1.png"})


if __name__ == "__main__":
    unittest.main()
