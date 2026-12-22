# Changelog

All notable changes to ship-ai-or-not. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/): patch releases fix things, minor releases add features.

## [Unreleased]

### Added
- **Find what goes wrong** mode (`mode: "analysis"`), guided error analysis with no code: `scripts/sample_traces.py` picks flagged and random conversations from a trace export (CSV, JSON, JSONL; messages or input/output, as Langfuse and Braintrust export them); `scripts/review_sheet.py` makes an offline review sheet where a domain expert marks pass or fail and notes the first thing that went wrong (keyboard shortcuts, saves as it goes, sends nothing anywhere, optional suggestions the expert can take); `scripts/analyse.py` lists the notes, counts failure modes, checks saturation and starts a quality bar from the findings.
- Findings page: failure modes ranked by severity and count, how often each turned up (with a 95% range and the random-sample count), how bad it is, real examples with what the customer asked, an optional suggested bar, and how the conversations were picked and read.
- Versions in file names: the page, PDF and saved state download as `<feature>-<kind>-v1.html`, `.pdf` and `.json` (kind: quality-bar, readiness-review or error-analysis). The number goes up only when something changed and shows on the page. Review sheets and saved labels carry the date and time. `-o` with a file name still writes an exact name.
- Several brand packs side by side: every installed brand is shown as a choice, with your default first, and naming a brand skips the question. The default comes from your Claude instructions or the project's instructions (`references/brands.md`).
- `references/error-analysis.md`, glossary terms, a sharing row for quoted conversations, an error analysis example, three eval cases.

## [0.1.0] - unreleased

First version.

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

[Unreleased]: https://github.com/damjangataric/ship-ai-or-not/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/damjangataric/ship-ai-or-not/releases/tag/v0.1.0
