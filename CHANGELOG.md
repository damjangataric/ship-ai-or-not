# Changelog

All notable changes to ship-ai-or-not. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/): patch releases fix things, minor releases add features.

## [Unreleased]

## [0.1.0] - unreleased

First version.

### Added
- **Set the bar** mode: failure modes from real failures, a pass rate per mode, how each is checked (code, AI judge, human, mixed), must-pass modes, who judges what good is, rollout, rollback, cost and speed limits, owner and monitoring.
- **Review readiness** mode: results per failure mode, eight trust checks (enough cases, real inputs, grading checked, scored per mode, consistency, freshness, cost and speed, regression), and four calls: ship, ship limited, hold and fix, stop.
- Decision page: each result drawn against its bar with a 95% range, so small samples show; "runs in a row" (pass^k) modes; automatic warnings for a bar set after results, an unchecked AI judge, too few cases and inconsistent runs.
- Reads results pasted, as CSV or JSON, or from Jira, Confluence and eval platforms (Langfuse, Braintrust and others) when connected. Read-only.
- Brand pack styling (brand-system packs, folder or zip), style given on the spot, or the default look; Save as PDF button and `--pdf`.
- Sharing check before the page is shared, including customer data copied from traces.
- Two examples: a readiness review (ship limited) and a quality bar.
- Tests and CI (Python 3.8 and 3.13), tag-triggered draft releases.

[Unreleased]: https://github.com/damjangataric/ship-ai-or-not/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/damjangataric/ship-ai-or-not/releases/tag/v0.1.0
