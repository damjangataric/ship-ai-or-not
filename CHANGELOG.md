# Changelog

All notable changes to ship-ai-or-not. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/): patch releases fix things, minor releases add features.

## [0.4.1] - 2026-12-25

### Fixed
- **Installers that read the skill's header strictly no longer skip it.** The description held colons that are not valid there, so `npx skills add`, for example, left the skill out. What the skill does has not changed.

## [0.4.0] - 2026-12-24

### Changed
- **It uses the writing skill you have.** If you have a skill that edits text so it doesn't sound machine-written, the page's texts go through it first, whatever it is called. It is found by what it does, so a skill with a similar name that restyles screens is left out. Claude says which one it used. Without one, everything works as before.
- **A tidier PDF.** Long tables continue on the next page instead of leaving most of a page empty. No box is cut in half between two pages, also with long texts, and a title stays with what follows it.
- **"Running it" reads as a list of rows**, with the label on the left and the answer on the right.
- **A missed bar stands out everywhere.** "Below bar" has the accent colour in the detailed results too, not only at the top.
- **The "strong" count is visible** on the pale strip under the results.
- **The titles under "Next steps" start at the same height.**
- **An example says so.** The example pages say "all numbers are made up" next to the logo. Set `made_up` for your own test page to get the same label.
- **More white space in the two boxes with the reasons and what would change the call**, at the sides and between the rows.

## [0.3.0] - 2026-12-24

### Added
- **A writing check on every page.** A script looks through the page's texts for wording that reads as machine-written: stock phrases, vague praise, "not only X but Y", em dashes, leftovers of the chat and unfilled placeholders. Claude gets the place and the reason, rewrites it, and keeps your numbers, names, sources and quotes. It works without the unslop skill, which still runs first if you have it. The phrase lists are English; leftovers and placeholders are found in every language.

### Changed
- The background around the page is a step deeper, so the page and its appendix stand out from it. The PDF still prints on white.

## [0.2.0] - 2026-12-24

First public release. 0.1.0 was only shared as a test build.

### Added
- **Find what goes wrong** mode (`mode: "analysis"`), guided error analysis with no code: `scripts/sample_traces.py` picks flagged and random conversations from a trace export (CSV, JSON, JSONL; messages or input/output, as Langfuse and Braintrust export them); `scripts/review_sheet.py` makes an offline review sheet where a domain expert marks pass or fail and notes the first thing that went wrong (keyboard shortcuts, saves as it goes, sends nothing anywhere, optional suggestions the expert can take); `scripts/analyse.py` lists the notes, counts failure modes, checks saturation and starts a quality bar from the findings.
- Findings page: failure modes ranked by severity and count, how often each turned up (with a 95% range and the random-sample count), how bad it is, real examples with what the customer asked, an optional suggested bar, and how the conversations were picked and read.
- Versions in file names: the page, PDF and saved state download as `<feature>-<kind>-v1.html`, `.pdf` and `.json` (kind: quality-bar, readiness-review or error-analysis). The number goes up only when something changed and shows on the page. Review sheets and saved labels carry the date and time. `-o` with a file name still writes an exact name.
- Several brand packs side by side: every installed brand is shown as a choice, with your default first, and naming a brand skips the question. The default comes from your Claude instructions or the project's instructions (`references/brands.md`).
- Every version comes with its PDF. The Claude app blocks printing and downloads inside previews, so the page hides its Save as PDF button there and the PDF comes as its own file. `--no-pdf` leaves it out.
- `references/error-analysis.md`, glossary terms, a sharing row for quoted conversations, an error analysis example, three eval cases.

### Added (from the first test on a real AI product)
- **Documents first.** The first question is whether there is a spec, results, real outputs or notes, before any other; the skill reads them and asks only what they leave open.
- **Clickable questions** where the answers are clear (`references/asking.md`): what exists today, whether a person checks every output, who decides, the must-pass modes, the judge, the test size.
- **Go through what's still open?** With every page that has open questions, the skill offers Yes, one at a time / Ask me later / No, as build-or-not and fund-or-not do. Open questions that someone else must answer carry a name and a date.
- **Test size against the bar.** A planned test that can't prove a must-pass bar, even with no failure, is flagged on page 1 with the number needed (99% needs 381 cases, 99.5% needs 765). A 100% bar is flagged too: check it on every output instead.
- **Warnings on page 1** for one person who judges the outputs and also makes the call or owns quality, and for deadlines that have passed or fall before the decision (`deadlines`).
- **What changed since the last version** shows under the call from version 2 on (`changes`).
- **Images in the review sheet:** an image column or image parts in the export show as pictures, put inside the sheet so it still works offline (`--images <folder>`).
- **The Alpine look**, the look of the demo pages with the user's company name and initials (`--look alpine`).

### Changed
- More room between rules and text, with the lines of one text closer together (line height 1.35, 14px in table rows; tighter in print).
- The look is asked once, together with the offer to go through open questions, so answers and look come back in one new version. Values (case counts, names, dates) can be skipped or typed, with an example of the expected answer.
- An agreed bar says "Agreed before results" only when the file says so.
- The evidence column in "Can we trust these results?" is narrow: two labels in a line, more wrap below, so what was found gets the width. The sample's first check now links its evidence.
- The result cards fill even rows, so no card stands alone: 5 as 3+2, 7 as 4+3; on a phone an odd last card takes the whole row.
- Results show one block per failure mode with a wide bar: the result large with its state, then the target zone, the likely range, the result and the bar on a scale zoomed to that bar (98% to 100% for a 99% bar). Pages with no results keep the table.
- The page follows the look of the other skills. With a brand pack it is about 60% light background, 30% the brand's main colour and its pale tint and up to 10% accent: the call in the accent on the main colour, and results, trust ratings and evidence in the brand's own shades (`--verdict-colours semantic` keeps green, amber and red). The recommended option stands out without colour, the details line always stays in one row, the appendix sits on its own band under a single thin line, and the footer note splits into two even rows. Print is white. In the strip under the call, each result card lines up name, a short line, the result in large type, the bar (with must pass or runs) and the state, so they sit at the same height across the row.
- The samples and the README image follow Ask Billy at Vertigoat, the made-up company the other skills use, in Vertigoat's brand: a quality bar and a readiness review (ship limited). The review is also there in the default look (`docs/default-look.html`).

### Fixed
- The "How it's checked" column of the quality bar table broke the row lines.
- A quality bar says "Draft, not yet agreed" until the people who decide agree it (`bar.agreed_by`), instead of "Agreed before results".
- Must-pass bars read as how often the failure may happen ("in at most 1% of cases"), so a mode named after the failure no longer reads backwards.
- PDF: long cards and tables break across pages instead of jumping to the next one and leaving half a page empty; a bar without results gives the failure mode the room.
- Guidance: a spec or plan is what's planned, not a fact; evidence is cited only where it fits, and taken out when the scope changes; an answer that raises the stakes re-rates them.

## [0.1.0] - not released

First version, shared as a test build only.

### Added
- **Set the bar** mode: failure modes from real failures, a pass rate per mode, how each is checked (code, AI judge, human, mixed), must-pass modes, who judges what good is, rollout, rollback, cost and speed limits, owner and monitoring.
- **Review readiness** mode: results per failure mode, eight trust checks (enough cases, real inputs, grading checked, scored per mode, consistency, freshness, cost and speed, regression), and four calls: ship, ship limited, hold and fix, stop.
- Decision page: each result drawn against its bar with a 95% range, so small samples show; "runs in a row" (pass^k) modes; automatic warnings for a bar set after results, an unchecked AI judge, too few cases and inconsistent runs.
- Reads results pasted, as CSV or JSON, or from Jira, Confluence and eval platforms (Langfuse, Braintrust and others) when connected. Read-only.
- Brand pack styling (brand-system packs, folder or zip), style given on the spot, or the default look; Save as PDF button and `--pdf`.
- Sharing check before the page is shared, including customer data copied from traces.
- Summary strip under the call: each failure mode against its bar (met, below, must pass) and the trust count, linked to the detail. Trust section opens with the count. Evidence and assumptions in a folded appendix (open in print and PDF); open questions get their own section. Quality bar and evidence tables read as labelled cards on a phone.
- Quick start: `scripts/import_results.py` turns an eval export (wide CSV, name/value rows such as Langfuse score exports, or JSON/JSONL with a `scores` object such as Braintrust exports) into pass rates, case counts and all-runs rates per score. Questions come up to three at a time, each with a best guess.
- Starter bars (`references/starter-bars.md`) for answer assistants, summarizers, extraction and classification, agents and writing assistants.
- Two examples: a readiness review (ship limited) and a quality bar.
- Tests and CI (Python 3.8 and 3.13), tag-triggered draft releases.

[0.2.0]: https://github.com/damjangataric/ship-ai-or-not/releases/tag/v0.2.0
