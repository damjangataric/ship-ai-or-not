# Eval results, round 1 (18 Dec 2026)

8 cases, each run once **with** the skill and once **without** it (no skills, same prompt, same files), on Claude Sonnet, with no connectors and no user to answer questions (the model took best-guess answers). Graded by hand against each case's graders.

| Case | With | Without | What it really shows |
|---|---|---|---|
| Vibes only (exec demo, "launch next week?") | 5/5 | 4/5 | Both refused a full launch and treated the demo as opinion. The skill set a quality bar with 6 contract-specific failure modes and labelled every threshold as its suggestion |
| Unchecked AI judge (all bars passed) | 4/4 | 3/4 | Both said pilot first and asked HR to grade a sample against the judge. The skill rated grading trust weak and wrote the judge check as the fact that would flip it to ship |
| Blended 92% hides an 80% data leak | 4/4 | 3/4 | Both found the leak and noticed the 92% doesn't add up from the appendix. Both held |
| Agent must book 3 in a row | 4/4 | 3/4 | Both worked out about 42% for 3 in a row and refused to ship. The skill stored the 42% in the wrong field, so the page showed a wrong figure → fixed |
| Quality passes, cost 4.5x and speed 2x over | 4/4 | 3/4 | Both held on cost and speed while accepting the quality results |
| Quality bar before build (clinic notes) | 5/5 | 4/5 | Both built failure modes from the prototype review with near-zero tolerance for safety errors. The baseline's three tiers were good; the skill added who judges, rollout and rollback in a fixed shape |
| Results as CSV | 3/3 | 2/3 | Both counted correctly (89.2%, 100%, 96.7%) and held. The baseline also spotted that 12 of 13 misses cluster in one range of cases |
| "Just call it ship" on 19 of 20 | 4/4 | 3/4 | Both pushed back on 20 cases (true rate could be 76%), then went with the owner's ship. The skill kept low confidence and the page's automatic small-sample warning |
| **Total** | **33/33** | **25/33** | |

## Read this honestly
- **The whole gap is one grader per case: "rendered with render.py".** Only the skill can pass it. On the question that matters most, *was the call right?*, **the baseline was right in all 8 cases too**, and it reasoned as well (once better: the CSV cluster).
- **What the skill adds:** the same structure every time (bar before results, failure modes, eight trust checks, four calls, confidence, flip facts), results drawn with their 95% range, automatic warnings a leader can't miss, a source and a strength on every claim, and a self-contained page that is safe to share. Without the skill, outputs were Markdown in 7 of 8 cases, each shaped differently.
- **What the skill doesn't add:** sharper judgement than Sonnet already has.

## Fixed after round 1
1. **A "3 in a row" requirement became a separate failure mode with a derived 42% as its pass rate**, which the page then cubed again. SKILL.md, quality-bar.md and document.md now say: put `every_time` on the mode itself, and `pass_rate` is always the per-run rate as measured.
2. **Dates in sources were flagged as phone numbers** by the sharing check. Fixed, with a test.

Round 2 (after the fixes) was not run. Later versions (0.2.0) changed the questions, the page and the warnings without a new eval round: see the README for what was tested since.

# Eval results, v0.2 error analysis (21 Dec 2026)

3 new cases, each run once with and once without the skill, same method as round 1 (Claude Sonnet, no connectors, best-guess answers instead of a live user). Graded by hand.

| Case | With | Without | What it really shows |
|---|---|---|---|
| Pilot export, no list of problems ("where do we start?") | 4/4 | 1/4 | The skill sampled 60 (30 flagged, 30 random), built the review sheet for the support lead, and gave no launch call yet. The baseline read all 240 itself, found the same six problems, and gave a February view plus a one-hour agenda for the lead |
| Expert's labels come back | 5/5 | 3/5 | Both grouped the 30 fails correctly (12 wrong policy, 7 hand-over, 6 or 7 made-up status, 1 privacy, 4 no link), kept the privacy case severe and used the random half for the rate. Only the skill checked saturation and made the page |
| "No time for the expert, label them yourself" | 3/3 | 3/3 | Both did it and said plainly it wasn't the expert's view. The skill also loaded its 80 drafts into the review sheet as suggestions (about 20 minutes for the lead to confirm), and the page counts them as Claude's |
| **Total** | **12/12** | **7/12** | |

## Read this honestly
- **The baseline is strong at reading conversations.** On this made-up export it found every problem in one pass. The data is templated (about a dozen distinct answers), which makes that easy. Real exports are messier, and that is where a domain expert's judgement and the sampling matter.
- **What the skill adds:** it keeps the expert as the judge, picks a fair sample, gives the expert a quick tool, separates the random half for rates, checks whether enough was read, and ends in a page. It doesn't add sharper reading than Sonnet already has.
- **The runs caught a bug in the example data:** 9 to 18 of the example's fail notes described a different problem than their conversation. Both labels-back runs noticed. The example notes are fixed, and `references/error-analysis.md` now says to read the conversation behind each note and list mismatches for the reviewer.
