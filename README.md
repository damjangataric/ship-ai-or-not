# ship-ai-or-not

[![CI](https://github.com/damjangataric/ship-ai-or-not/actions/workflows/ci.yml/badge.svg)](https://github.com/damjangataric/ship-ai-or-not/actions/workflows/ci.yml)

**Turn eval results into a ship call for your AI feature.** A Claude skill for product leaders: it sets the quality bar before results exist, checks whether the eval results can be trusted, and ends in a decision page anyone can read in 30 seconds.

[![The top of a sample readiness review in Vertigoat's night blue and orange: verdict "Ship limited, with guard rails", each failure mode against its bar, the reasons with evidence chips, and what would change the call](docs/images/review-sample.png)](https://damjangataric.github.io/ship-ai-or-not/)

*A sample readiness review for Ask Billy, the AI assistant that tells people when their parcel will arrive at Vertigoat, a made-up company that gets parcels to places vans give up on, in Vertigoat's own brand. [Open the full sample review](https://damjangataric.github.io/ship-ai-or-not/), [the same page in the default look](https://damjangataric.github.io/ship-ai-or-not/default-look.html), which is what you get without a brand pack, [Ask Billy's quality bar](https://damjangataric.github.io/ship-ai-or-not/bar.html), [a sample error analysis](https://damjangataric.github.io/ship-ai-or-not/analysis.html), or [the expert's review sheet](https://damjangataric.github.io/ship-ai-or-not/review-sheet.html).*

Created by [Damjan Gataric](https://github.com/damjangataric). For CPOs, Heads of Product, and Principal and Senior PMs who sign off on AI features. The companion to [build-or-not](https://github.com/damjangataric/build-or-not), which decides whether to build something at all.

---

## Why

Your team shows you "87% on our evals". Is that good enough to ship? Can you trust it? Most AI eval tools and guides are written for the engineers who build the evals. The leader who has to make the call gets a number and a gut feeling.

In 2026 surveys, 35% of teams with AI in production ran no evals at all ([Inngest](https://www.inngest.com/blog/ai-in-production-report-2026)) and 48% still used "vibes" as a quality check ([Theory Ventures](https://theoryvc.com/blog-posts/ai-in-practice-survey-2026)).

ship-ai-or-not helps at three moments:

- **Before anyone knows what's wrong: find out.** Give it a trace export from a pilot or production. It picks the conversations worth reading, makes an offline review sheet for your domain expert (about an hour for 60 conversations), groups their notes into failure modes with counts and real examples, and tells you when you've read enough. No code. The findings become the quality bar.
- **Before results: set the bar.** The failure modes that would hurt users (from real failures, not generic "hallucination"), a pass rate for each, which ones must pass, how each is checked (code, an AI judge, a person), who judges what good is, and how the launch is run: rollout, rollback, owner, cost and speed limits.
- **When results come in: review readiness.** Eight plain-language trust checks: enough cases, real inputs, an AI judge checked against people, scored per failure mode instead of one blended number, consistent over repeated runs, measured on what will ship, cost known, past failures covered. Then one of four calls.

## The four calls

**Ship** · **Ship limited** (a segment, a beta, a person in the loop, a feature flag) · **Hold and fix** (it names what to fix) · **Stop** (it says what to do instead).

The page draws every result against its bar with its likely range, so "96% on 50 cases" visibly could be 86%. It warns by itself when the bar was set after the results, when an unchecked AI judge grades a must-pass failure mode, when there are too few cases to be sure, and when something that must work every time only works most times.

## Install

**Claude apps:** download [`ship-ai-or-not.skill`](https://github.com/damjangataric/ship-ai-or-not/releases/latest/download/ship-ai-or-not.skill) from the [latest release](https://github.com/damjangataric/ship-ai-or-not/releases/latest), then add it as a skill where your Claude settings allow uploading skills. On Team and Enterprise plans, an admin may need to enable skills, or can add it for the whole organisation.

**Claude Code:** install it as a plugin:
```bash
claude plugin marketplace add damjangataric/ship-ai-or-not
claude plugin install ship-ai-or-not@ship-ai-or-not
```
Or copy the folder by hand: `cp -r ship-ai-or-not/ship-ai-or-not ~/.claude/skills/`.

Requirements: Python 3.8+ (Claude's code environment has it). Standard library only.

## Use

Just ask:
- *"Customers complain about our support bot and nobody knows why. Here is two weeks of conversations. What is going wrong?"*
- *"Our support assistant scores 91% on evals. Is it ready to launch? The results are in Langfuse."*
- *"Here's the eval CSV for the summariser. Can we trust these numbers?"*
- *"We're starting an AI meeting-notes feature. What does good enough mean before we launch?"*
- *"Engineering wants to ship the agent on Friday. Go or no-go?"*

It reads results pasted, as CSV or JSON, or from Jira, Confluence and eval platforms such as Langfuse or Braintrust when they're connected (read only).

**Fastest start:** hand it your eval export. It works out the pass rate, case count and every-run rate per score itself, and asks only what the file can't say: the bar, who judges and how you'll launch. No results yet? It offers a starter bar for your kind of feature (answer assistant, summarizer, extraction, agent, writing assistant) for you to edit.

## What you get

- `decision.json`: the working file Claude keeps up to date. A bar becomes a review later in the same file.
- `<feature>-<kind>-v1.html`, for example `ask-billy-arrival-times-readiness-review-v1.html`: the page. The call and a strip with each failure mode against its bar sit at the top, so the answer reads without scrolling; trust checks, how it runs and next steps follow, and the evidence sits in an appendix. Share the file. In your brand if you have a [brand-system](https://github.com/damjangataric/brand-system) pack.

- `<feature>-<kind>-v1.pdf`: the same page as an A4 PDF, with every version. The Claude app blocks printing inside previews, so the PDF comes as its own file.

The page comes with a matching `.json`, the saved state behind it. The number in the names goes up each time something changed, and the page shows it, so the highest number in your downloads is the latest. Review sheets and saved labels carry the date and time instead.

**Optional: a writing skill.** If you have a skill that edits text so it doesn't sound machine-written, the page's texts go through it first, whatever it is called. One example is [unslop](https://github.com/jlwin/unslop_ai) by Jean-Luc Winkler (MIT, English and German).

## What it doesn't do

It doesn't write judge prompts, eval code or datasets, and it doesn't set up monitoring. For that, use an evals engineering toolkit such as Hamel Husain and Shreya Shankar's `evals` plugin, or your eval platform. ship-ai-or-not is for the person who signs off, not the person writing the judge prompt.

## Honest limits

- **What was tested, and what wasn't:**
  - **Evals on earlier versions only.** 8 cases for setting a bar and reviewing results (18 Dec 2026: 33/33 with the skill, 25/33 without) and 3 cases for finding what goes wrong (21 Dec: 12/12 against 7/12), on Claude Sonnet with best-guess answers instead of a live user. The baseline made the right call in every case too; the skill adds the structure, the warnings and the page. Not run again on 0.2.0. Details: [ship-ai-or-not/evals/RESULTS.md](ship-ai-or-not/evals/RESULTS.md).
  - **One real test in a Claude chat:** the author set a quality bar for a real AI feature (two versions, including going through the open questions). Everything it found is fixed in 0.2.0, but the fixed version has not been run on that product again.
  - **Not tried on real data yet:** reviewing real eval results, finding what goes wrong in a real trace export, and the review sheet with real generated images. The samples use a made-up company and made-up numbers.
- **It won't invent numbers.** No pass rate, case count, cost or threshold appears without a source. Weak inputs give low-confidence calls, which is the point.
- **Connectors are read only.**
- **The page is in English by default.** Set `lang` in `decision.json` for other languages; labels aren't translated yet.

## Credits

Built on the practice taught by Hamel Husain and Shreya Shankar (error analysis, binary pass/fail per failure mode, one domain expert as judge, checking AI judges against human labels), Anthropic's ["Demystifying evals for AI agents"](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) (capability and regression evals, pass^k), and Itamar Gilad's confidence meter. None of their text is reproduced.

Page built on build-or-not's design, polished with the floor rules of [Hallmark](https://github.com/Nutlope/hallmark) (MIT). Default fonts: [Piazzolla](https://github.com/huertatipografica/piazzolla) by Huerta Tipográfica and [IBM Plex Sans](https://github.com/IBM/plex) by IBM, both under the SIL Open Font License 1.1; the Alpine look uses [Archivo](https://github.com/Omnibus-Type/Archivo) by Omnibus-Type, under the same licence (licence texts in `ship-ai-or-not/assets/fonts/`).

## Licence

MIT. See [LICENSE](LICENSE). If you build on it, a credit is appreciated: see [CITATION.cff](CITATION.cff).
