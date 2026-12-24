"""The files a user downloads carry a version, and one number never stands for two different contents."""
import json
import os
import re
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO

import sys
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "ship-ai-or-not", "scripts"))
import render as R  # noqa: E402
import review_sheet as RS  # noqa: E402
import versioning as V  # noqa: E402

SAMPLE = os.path.join(REPO, "examples", "support-assistant", "decision.json")
STEM = "support-answer-assistant-readiness-review"


class VersionedFiles(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.path = os.path.join(self.tmp, "decision.json")
        shutil.copyfile(SAMPLE, self.path)

    def render(self, *args, path=None):
        out = StringIO()
        with redirect_stdout(out):
            self.assertEqual(R.main([path or self.path, *args]), 0)
        return out.getvalue()

    def edit(self, path=None, **fields):
        path = path or self.path
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
        d.update(fields)
        V.write_json(path, d)

    def files(self, ext=".html"):
        return sorted(f for f in os.listdir(self.tmp) if f.endswith(ext) and f != "decision.json")

    def test_number_goes_up_only_when_something_changed(self):
        self.render()
        self.assertIn("nothing changed since v1", self.render())
        self.assertEqual(self.files(), [f"{STEM}-v1.html"])
        self.edit(prepared_by="Someone else")
        self.render()
        self.assertEqual(self.files(), [f"{STEM}-v1.html", f"{STEM}-v2.html"])
        self.assertEqual(self.files(".json"), [f"{STEM}-v1.json", f"{STEM}-v2.json"])
        with open(os.path.join(self.tmp, f"{STEM}-v2.html"), encoding="utf-8") as fh:
            self.assertIn("<dt>Version</dt><dd>2</dd>", fh.read())

    def test_new_look_is_a_new_version(self):
        self.render()
        style = os.path.join(self.tmp, "style")
        with open(style, "w", encoding="utf-8") as fh:
            json.dump({"primary": "#5B2A86"}, fh)
        self.render("--style", style)
        self.assertEqual(len(self.files()), 2)

    def test_saved_state_of_an_earlier_version_is_never_changed(self):
        self.render()
        v1 = os.path.join(self.tmp, f"{STEM}-v1.json")
        self.edit(v1, prepared_by="Someone else")
        with open(v1, encoding="utf-8") as fh:
            before = fh.read()
        self.assertIn("continue in", self.render(path=v1))
        with open(v1, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), before)
        self.assertIn(f"{STEM}-v2.json", self.files(".json"))

    def test_files_already_in_the_folder_are_not_overwritten(self):
        open(os.path.join(self.tmp, f"{STEM}-v4.html"), "w").close()
        self.render()
        self.assertIn(f"{STEM}-v5.html", self.files())

    def test_exact_name_has_no_version(self):
        self.render("-o", os.path.join(self.tmp, "page.html"))
        self.assertEqual(self.files(), ["page.html"])
        with open(self.path, encoding="utf-8") as fh:
            self.assertNotIn("file_version", json.load(fh))

    def test_folder_output(self):
        self.render("-o", os.path.join(self.tmp, "out") + os.sep)
        self.assertIn(f"{STEM}-v1.html", os.listdir(os.path.join(self.tmp, "out")))

    def test_slug(self):
        self.assertEqual(V.slug("Self-serve onboarding: Q3/Q4?"), "self-serve-onboarding-q3-q4")
        self.assertEqual(V.slug("Šport & Čaj"), "sport-caj")
        self.assertEqual(V.slug("Помощник"), "помощник")
        self.assertEqual(V.slug("../.."), "untitled")
        self.assertLessEqual(len(V.slug("long words " * 20)), 60)

    def test_kind_is_in_the_name(self):
        self.assertTrue(R.file_stem({"mode": "bar", "feature": "Notes"}).endswith("notes-quality-bar"))
        self.assertTrue(R.file_stem({"mode": "analysis", "feature": "Notes"}).endswith("notes-error-analysis"))

    def test_review_sheet_and_labels_are_dated(self):
        sample = os.path.join(self.tmp, "sample.json")
        shutil.copyfile(os.path.join(REPO, "examples", "support-assistant-analysis", "sample.json"), sample)
        with redirect_stdout(StringIO()):
            self.assertEqual(RS.main([sample]), 0)
        name = self.files()[0]
        self.assertTrue(re.match(r"^[\w-]+-review-sheet-\d{4}-\d\d-\d\d-\d{6}\.html$", name), name)
        with open(os.path.join(self.tmp, name), encoding="utf-8") as fh:
            self.assertIn("'-labels-' + stamp(", fh.read())


if __name__ == "__main__":
    unittest.main()
