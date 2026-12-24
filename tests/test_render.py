import copy
import json
import os
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "ship-ai-or-not", "scripts"))
import decision as D  # noqa: E402
import render as R  # noqa: E402
import theme as T  # noqa: E402

REVIEW = os.path.join(REPO, "examples", "support-assistant", "decision.json")
BAR = os.path.join(REPO, "examples", "meeting-summaries-bar", "decision.json")


def sample():
    return D.load(REVIEW)


def bar():
    return D.load(BAR)


def fm(d, fid):
    return next(f for f in d["failure_modes"] if f["id"] == fid)


class CheckTests(unittest.TestCase):
    def test_samples_are_valid(self):
        self.assertEqual(D.check(sample()), [])
        self.assertEqual(D.check(bar()), [])

    def test_unknown_evidence_reference(self):
        d = sample()
        d["reasons"][0]["evidence"].append("E99")
        self.assertTrue(any("E99" in p for p in D.check(d)))

    def test_review_needs_all_eight_trust_checks(self):
        d = sample()
        d["trust"] = [t for t in d["trust"] if t["check"] != "grading"]
        self.assertTrue(any("grading" in p for p in D.check(d)))

    def test_bar_needs_no_trust_or_verdict(self):
        d = bar()
        self.assertNotIn("verdict", d)
        self.assertEqual(D.check(d), [])
        d["verdict"] = {"call": "ship", "confidence": "high", "summary": "x"}
        self.assertTrue(any("no verdict" in p for p in D.check(d)))

    def test_ship_refused_when_must_pass_is_below_bar(self):
        d = sample()
        d["verdict"]["call"] = "ship"
        self.assertTrue(any("F3" in p and "below its bar" in p for p in D.check(d)))

    def test_ship_needs_rollback_and_owner(self):
        d = sample()
        fm(d, "F3")["result"]["pass_rate"] = 95
        d["verdict"]["call"] = "ship"
        d["operations"] = {}
        probs = D.check(d)
        self.assertTrue(any("rollback" in p for p in probs))
        self.assertTrue(any("owner" in p for p in probs))

    def test_call_specific_fields(self):
        for call, field in (("ship-limited", "limits"), ("hold", "fixes"), ("stop", "instead")):
            d = sample()
            d["verdict"]["call"] = call
            d["next"] = {}
            self.assertTrue(any(f"next.{field}" in p for p in D.check(d)), call)

    def test_must_pass_needs_result_in_review(self):
        d = sample()
        del fm(d, "F1")["result"]
        self.assertTrue(any("no result" in p for p in D.check(d)))

    def test_result_needs_evidence(self):
        d = sample()
        fm(d, "F2")["result"]["evidence"] = []
        self.assertTrue(any("cites no evidence" in p for p in D.check(d)))

    def test_bad_enums(self):
        d = sample()
        d["verdict"]["call"] = "launch"
        fm(d, "F1")["check"] = "vibes"
        probs = D.check(d)
        self.assertTrue(any("decision.mode" in p for p in D.check(dict(d, mode="audit"))))
        self.assertTrue(any("verdict.call" in p for p in probs))
        self.assertTrue(any(".check" in p for p in probs))

    def test_missing_info_as_evidence_is_rejected(self):
        d = sample()
        d["evidence"].append({"id": "E9", "claim": "No judge check exists", "source": "user", "strength": 0})
        self.assertTrue(any("gaps" in p for p in D.check(d)))

    def test_skipped_field_must_stay_empty(self):
        d = sample()
        d["skipped"] = ["decider"]
        self.assertTrue(any("skipped" in p for p in D.check(d)))
        del d["decider"]
        self.assertEqual(D.check(d), [])


class MathTests(unittest.TestCase):
    def test_wilson(self):
        low, high = D.wilson(84, 50)
        self.assertAlmostEqual(low, 71.5, delta=0.5)
        self.assertAlmostEqual(high, 91.7, delta=0.5)
        self.assertIsNone(D.wilson(90, 0))

    def test_every_time(self):
        self.assertAlmostEqual(D.every_time(75, 3), 42.2, delta=0.1)
        self.assertAlmostEqual(D.every_time(90, 3), 72.9, delta=0.1)

    def test_effective_rate_prefers_measured_all_runs(self):
        d = sample()
        self.assertEqual(D.effective_rate(fm(d, "F4")), 92)
        del fm(d, "F4")["result"]["all_runs_pass_rate"]
        self.assertAlmostEqual(D.effective_rate(fm(d, "F4")), 91.3, delta=0.1)


class WarningTests(unittest.TestCase):
    def _shippable(self):
        d = sample()
        fm(d, "F3")["result"].update(pass_rate=96, cases=300)
        d["verdict"]["call"] = "ship"
        return d

    def test_sample_ship_limited_is_quiet(self):
        self.assertEqual(D.auto_warnings(sample()), [])

    def test_clean_ship_is_quiet(self):
        d = self._shippable()
        fm(d, "F1")["result"]["cases"] = 2000
        fm(d, "F2")["result"]["cases"] = 2000
        self.assertEqual(D.check(d), [])
        self.assertEqual(D.auto_warnings(d), [])

    def test_small_sample_warns(self):
        d = self._shippable()
        w = D.auto_warnings(d)
        self.assertTrue(any("F1" in x and "as low as" in x for x in w), w)

    def test_bar_after_results_warns(self):
        d = self._shippable()
        d["bar"]["before_results"] = False
        self.assertTrue(any("after the results" in x for x in D.auto_warnings(d)))

    def test_unchecked_judge_warns(self):
        d = self._shippable()
        next(t for t in d["trust"] if t["check"] == "grading")["rating"] = "unknown"
        self.assertTrue(any("AI judge" in x for x in D.auto_warnings(d)))

    def test_every_time_warns_when_estimate_is_under_bar(self):
        d = self._shippable()
        f = fm(d, "F1")
        f["every_time"] = 3
        f["result"]["cases"] = 2000
        w = D.auto_warnings(d)
        self.assertTrue(any("3 times in a row" in x for x in w), w)

    def test_hold_never_warns(self):
        d = self._shippable()
        d["verdict"]["call"] = "hold"
        d["next"]["fixes"] = ["x"]
        self.assertEqual(D.auto_warnings(d), [])


class ThemeTests(unittest.TestCase):
    def test_default(self):
        self.assertEqual(T.resolve()["name"], "Default")

    def test_unreadable_style_is_fixed(self):
        th = T.resolve(style={"text": "#EEEEEE", "primary": "#FAFAFA", "accent": "nope"})
        self.assertGreaterEqual(T.contrast(th["vars"]["text"], th["vars"]["bg"]), 4.5)
        self.assertGreaterEqual(T.contrast(th["vars"]["primary"], th["vars"]["bg"]), 3)
        self.assertTrue(th["notes"])

    def test_dark_background_becomes_default_for_print(self):
        th = T.resolve(style={"bg": "#111111", "text": "#FFFFFF"})
        self.assertEqual(th["vars"]["bg"], T.DEFAULT["vars"]["bg"])

    def test_brand_pack(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "css"))
            os.makedirs(os.path.join(tmp, "assets", "logo"))
            with open(os.path.join(tmp, "brand.json"), "w") as fh:
                json.dump({"brand": {"name": "Test Co"}}, fh)
            with open(os.path.join(tmp, "css", "brand.css"), "w") as fh:
                fh.write(":root { --color-primary: #3B2A20; --color-accent: #B5462F; --color-surface: #FBF8F4; --font-heading: Georgia, serif; }")
            with open(os.path.join(tmp, "assets", "logo", "horizontal-full.svg"), "w") as fh:
                fh.write("<svg xmlns='http://www.w3.org/2000/svg'/>")
            self.assertEqual(T.find_brand_packs([os.path.dirname(tmp)])[:0], [])
            th = T.resolve(brand=tmp)
            self.assertEqual(th["name"], "Test Co")
            self.assertEqual(th["vars"]["primary"], "#3B2A20")
            self.assertTrue(th["logo"].startswith("data:image/svg+xml;base64,"))

    def test_lists_several_brand_packs(self):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as tmp:
            for slug, name in (("hive-brand", "Hive"), ("acme-brand", "ACME Coffee Co.")):
                os.makedirs(os.path.join(tmp, slug, "css"))
                with open(os.path.join(tmp, slug, "brand.json"), "w") as fh:
                    json.dump({"brand": {"name": name, "version": "1.2.0"}}, fh)
                open(os.path.join(tmp, slug, "css", "brand.css"), "w").close()
            os.makedirs(os.path.join(tmp, "not-a-brand"))
            os.makedirs(os.path.join(tmp, "broken-brand", "css"))
            for f in ("brand.json", os.path.join("css", "brand.css")):
                open(os.path.join(tmp, "broken-brand", f), "w").close()
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                T.main([tmp])
            rows = [line.split("\t") for line in out.getvalue().splitlines()]
            self.assertEqual([r[:2] for r in rows], [["ACME Coffee Co.", "v1.2.0"], ["Hive", "v1.2.0"]])
            self.assertTrue(all(os.path.isdir(r[2]) for r in rows))
            self.assertIn("broken-brand", err.getvalue())

    def test_bundled_fonts_only_when_used(self):
        faces = T.font_faces(T.default())
        self.assertIn('font-family:"Piazzolla"', faces)
        self.assertIn('font-family:"IBM Plex Sans"', faces)
        self.assertIn("data:font/woff2;base64,", faces)
        own = T.resolve(style={"font": "Georgia", "heading_font": "Georgia"})
        self.assertEqual(T.font_faces(own), "")

    def _tokens_pack(self, tmp, accent="#FCAB01"):
        os.makedirs(os.path.join(tmp, "assets", "logo"))
        png = os.path.join(tmp, "assets", "logo", "primary.png")
        with open(png, "wb") as fh:
            fh.write(b"\x89PNG\r\n\x1a\n")
        with open(os.path.join(tmp, "brand.json"), "w") as fh:
            json.dump({"brand": {"name": "Hive"},
                       "logo": {"variants": [
                           {"file": "assets/logo/negative.png", "background": "dark"},
                           {"file": "assets/logo/primary.png", "background": "light", "primary": True}]},
                       "typography": {"fonts": [{"family": "Lexend", "role": "body", "source": "google-fonts"}]}}, fh)
        hexv = {"$type": "color", "$value": {"colorSpace": "srgb", "components": [0, 0, 0], "hex": accent}}
        with open(os.path.join(tmp, "tokens.json"), "w") as fh:
            json.dump({"color": {"brand": {"honey": hexv, "ink": {"$value": "#111111"}, "paper": {"$value": "#FFFFFF"}},
                                 "role": {"accent": {"$value": "{color.brand.honey}"}, "text": {"$value": "{color.brand.ink}"},
                                          "primary": {"$value": "{color.brand.ink}"}, "surface": {"$value": "{color.brand.paper}"}}},
                       "font": {"family": {"body": {"$value": ["Lexend", "sans-serif"]}}}}, fh)

    def test_tokens_only_pack_with_png_logo(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._tokens_pack(tmp)
            self.assertTrue(T.is_brand_pack(tmp))
            th = T.resolve(brand=tmp)
            self.assertEqual(th["name"], "Hive")
            self.assertEqual(th["vars"]["accent"], "#FCAB01")
            self.assertTrue(th["logo"].startswith("data:image/png;base64,"))
            self.assertEqual(th["font_links"], ["https://fonts.googleapis.com/css2?family=Lexend:wght@400;700&display=swap"])

    def test_light_accent_stays_as_fill(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._tokens_pack(tmp)
            v = T.resolve(brand=tmp)["vars"]
            self.assertEqual(v["accent"], "#FCAB01")
            self.assertGreaterEqual(T.contrast(v["accent-ink"], v["bg"]), 4.5)
            self.assertGreaterEqual(T.contrast(v["on-accent"], v["accent"]), 4.5)

    def test_zipped_pack(self):
        import zipfile
        with tempfile.TemporaryDirectory() as tmp:
            pack = os.path.join(tmp, "hive-brand")
            os.makedirs(pack)
            self._tokens_pack(pack)
            z = os.path.join(tmp, "hive.zip")
            with zipfile.ZipFile(z, "w") as zf:
                for root, _, files in os.walk(pack):
                    for f in files:
                        full = os.path.join(root, f)
                        zf.write(full, os.path.relpath(full, tmp))
            self.assertEqual(T.resolve(brand=z)["name"], "Hive")


class RenderTests(unittest.TestCase):
    def test_renders_every_call(self):
        for call in D.CALLS:
            d = sample()
            d["verdict"]["call"] = call
            d["next"].setdefault("instead", "x")
            if call == "ship":
                fm(d, "F3")["result"]["pass_rate"] = 95
            page = R.render(d, T.default())
            self.assertIn(f'v-{call}', page)
            self.assertIn(R.VERDICTS[call][0], page)

    def test_bar_page(self):
        page = R.render(bar(), T.default())
        self.assertIn("v-bar", page)
        self.assertIn("Quality bar", page)
        self.assertIn("Must pass before launch", page)
        self.assertNotIn('<th scope="col">Result</th>', page)
        self.assertNotIn("Can we trust these results?", page)

    def test_review_page_sections(self):
        page = R.render(sample(), T.default())
        for text in ("Quality bar and results", "Can we trust these results?", "Running it", "Below bar", "likely between 71% and 92%", "92% pass all 3 runs (measured)"):
            self.assertIn(text, page)

    def test_scale_starts_below_lowest_value(self):
        self.assertEqual(R.scale_floor(sample()["failure_modes"]), 60)
        self.assertEqual(R.scale_floor([]), 0)

    def test_escapes_text(self):
        d = sample()
        d["question"] = "<script>alert(1)</script>"
        fm(d, "F1")["definition"] = "<img src=x onerror=alert(1)>"
        page = R.render(d, T.default())
        self.assertNotIn("<script>alert", page)
        self.assertNotIn("<img src=x", page)

    def test_self_contained(self):
        page = R.render(sample(), T.default())
        self.assertNotIn("<link", page)
        self.assertNotIn('src="http', page)

    def test_footer_credit(self):
        self.assertIn("Made with ship-ai-or-not", R.render(sample(), T.default()))

    def test_sharing_flags(self):
        d = sample()
        self.assertEqual(D.sharing_flags(d), [])
        d["stakes"]["text"] += " Between us, legal hasn't seen it. Mail ana@example.com."
        flags = D.sharing_flags(d)
        self.assertTrue(any("confidence" in f for f in flags))
        self.assertTrue(any("email" in f for f in flags))

    def test_dates_are_not_phone_numbers(self):
        d = sample()
        d["evidence"][1]["source"] = "Eval run 2026-12-15, dataset support-v3"
        self.assertEqual(D.sharing_flags(d), [])
        d["evidence"][1]["source"] = "Call +49 170 1234567"
        self.assertTrue(any("phone" in f for f in D.sharing_flags(d)))

    def test_cli_refuses_broken_file(self):
        d = sample()
        del d["verdict"]
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "d.json")
            with open(path, "w") as fh:
                json.dump(d, fh)
            self.assertEqual(R.main([path, "-o", os.path.join(tmp, "d.html")]), 1)
            self.assertFalse(os.path.exists(os.path.join(tmp, "d.html")))

    def test_cli_renders(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "d.html")
            self.assertEqual(R.main([REVIEW, "-o", out]), 0)
            self.assertTrue(os.path.getsize(out) > 10000)


class PresentationTests(unittest.TestCase):
    def test_scorecard_on_review(self):
        html = R.render(sample(), T.default())
        self.assertIn('class="scorecard"', html)
        self.assertIn('href="#fm-F3"', html)
        self.assertIn('id="fm-F3"', html)
        self.assertIn("Below bar<", html)
        self.assertIn(", must pass</span>", html)
        self.assertIn("Bar 90%, all 3 runs", html)

    def test_no_scorecard_on_bar(self):
        self.assertNotIn('class="scorecard"', R.render(bar(), T.default()))

    def test_trust_count(self):
        html = R.render(sample(), T.default())
        self.assertIn('class="tcount"', html)
        self.assertIn("of 8 checks", html)
        self.assertEqual(sum(n for _, n in R.trust_counts(sample())), 8)

    def test_evidence_is_an_appendix(self):
        html = R.render(sample(), T.default())
        self.assertIn('<section id="evidence" class="appendix"><details>', html)
        self.assertIn('id="gaps"', html)
        self.assertLess(html.index('id="gaps"'), html.index('id="evidence"'))
        self.assertIn("<details open>", R.render(sample(), T.default(), for_print=True))

    def test_phone_labels(self):
        d = sample()
        for fm in d["failure_modes"]:
            fm.pop("result", None)
        self.assertIn('data-label="Bar"', R.render(d, T.default()))

    def test_results_as_wide_bars(self):
        html = R.render(sample(), T.default())
        self.assertIn('class="tk-key"', html)
        self.assertIn('class="tk-good"', html)
        self.assertNotIn('<th scope="col">Result</th>', html)

    def test_result_cards_never_leave_one_alone(self):
        d = sample()
        base = d["failure_modes"][0]
        for n, cols in ((3, 3), (4, 4), (5, 3), (6, 3), (7, 4), (8, 4)):
            d["failure_modes"] = [dict(base, id=f"F{i}") for i in range(n)]
            html = R.scorecard(d)
            self.assertIn(f'style="--cols:{cols}"', html)
            self.assertEqual("sc-wide" in html, n % 2 == 1)

    def test_row_scale_zooms_for_high_bars(self):
        self.assertEqual(R.row_scale([99, 99.6, 98.6]), (98, [98, 98.5, 99, 99.5, 100]))
        self.assertEqual(R.row_scale([90, 87, 84.1])[0], 80)
        self.assertEqual(R.row_scale([10])[0], 0)


class PdfLayout(unittest.TestCase):
    """Page 1 carries the whole summary, and no box is cut across two pages."""

    def setUp(self):
        with open(os.path.join(REPO, "ship-ai-or-not", "assets", "page.css"), encoding="utf-8") as fh:
            self.css = fh.read().split("@media print {\n  @page")[1]

    def test_summary_cards_print_side_by_side_and_whole(self):
        self.assertRegex(self.css, r"\.page > \.grid2 { display: grid; [^}]*break-inside: avoid; }")

    def test_very_long_cards_print_one_under_the_other(self):
        self.assertEqual(R.grid_class("<li>short</li>", "<li>short</li>"), "grid2")
        self.assertEqual(R.grid_class("<li>short</li>", "<li>" + "long text " * 200 + "</li>"), "grid2 stack")
        self.assertEqual(R.grid_class('<li title="' + "x" * 2000 + '">short</li>'), "grid2")
        self.assertRegex(self.css, r"\.grid2\.stack > \.card { break-inside: avoid;")

    def test_tables_can_break_and_titles_stay_with_what_follows(self):
        self.assertIn(".tablewrap { overflow: visible; }", self.css)
        self.assertRegex(self.css, r"\.part-h, summary, h2, h3[^{]*{ break-after: avoid; }")
        self.assertIn("#gaps { break-before: avoid; break-inside: avoid; }", self.css)

    def test_running_it_is_rows_and_a_missed_bar_uses_the_accent(self):
        with open(os.path.join(REPO, "examples", "ask-billy-review", "decision.json"), encoding="utf-8") as fh:
            html = R.render(json.load(fh), T.default())
        self.assertIn('class="facts rows"', html)
        self.assertRegex(html, r"\.own-marks [^{}]*\.st-missed[^{}]*{[^}]*var\(--accent\)")

    def test_an_example_says_so_on_page_one(self):
        with open(os.path.join(REPO, "examples", "ask-billy-review", "decision.json"), encoding="utf-8") as fh:
            d = json.load(fh)
        label = "Example page: all numbers are made up"
        html = R.render(d, T.default())
        self.assertLess(html.index(label), html.index("<h1>"))
        del d["made_up"]
        self.assertNotIn(label, R.render(d, T.default()))


if __name__ == "__main__":
    unittest.main()
