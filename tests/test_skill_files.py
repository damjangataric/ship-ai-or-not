import json
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(REPO, "ship-ai-or-not")


class SkillFileTests(unittest.TestCase):
    def test_frontmatter(self):
        with open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8") as fh:
            head = fh.read().split("\n---", 1)[0]
        self.assertIn("name: ship-ai-or-not", head)
        desc = re.search(r"^description: (.+)$", head, re.M).group(1)
        self.assertLessEqual(len(desc), 1024)
        self.assertNotRegex(desc, r"[<>]")
        # Unquoted, ": " and " #" are not valid in a YAML value, and strict installers then skip the skill.
        self.assertNotRegex(desc, r":(\s|$)|\s#")

    def test_referenced_files_exist(self):
        with open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8") as fh:
            text = fh.read()
        for ref in set(re.findall(r"`((?:references|scripts|schemas|assets)/[\w./-]+)`", text)):
            if "<" in ref:
                continue
            self.assertTrue(os.path.exists(os.path.join(SKILL, ref)), ref)

    def test_bundled_example_matches_repo_example(self):
        a = json.load(open(os.path.join(SKILL, "assets", "example-decision.json"), encoding="utf-8"))
        b = json.load(open(os.path.join(REPO, "examples", "support-assistant", "decision.json"), encoding="utf-8"))
        self.assertEqual(a, b)

    def test_example_matches_schema(self):
        try:
            import jsonschema
        except ImportError:
            self.skipTest("jsonschema not installed")
        schema = json.load(open(os.path.join(SKILL, "schemas", "decision.schema.json"), encoding="utf-8"))
        for path in (os.path.join(SKILL, "assets", "example-decision.json"),
                     os.path.join(REPO, "examples", "meeting-summaries-bar", "decision.json"),
                     os.path.join(REPO, "examples", "support-assistant-analysis", "decision.json")):
            jsonschema.validate(json.load(open(path, encoding="utf-8")), schema)

    def test_skill_md_under_500_lines(self):
        with open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8") as fh:
            self.assertLess(len(fh.read().splitlines()), 500)


if __name__ == "__main__":
    unittest.main()
