# Error analysis: find out what goes wrong

Use this when the team has real conversations (from a pilot, a beta, a prototype or production) but no clear list of what goes wrong. It is the step before a quality bar: you can't set a bar for a problem nobody has named. It needs no code from the user. The work that matters is a domain expert reading conversations, and the skill's job is to make that reading quick and to turn it into numbers a leader can act on.

The method follows Hamel Husain and Shreya Shankar's error analysis: read real traces, write down the first thing that went wrong in plain words (open coding), group the notes into failure modes (axial coding), count them, and stop when new conversations stop showing new problems (saturation).

## 1. Get the conversations

- Ask for an export: CSV, JSON or JSONL from the eval or tracing tool (Langfuse, Braintrust, LangSmith, Phoenix), the chat vendor, or a spreadsheet. With a connector, read the traces directly (read-only) and save them as JSONL first.
- Two weeks of recent traffic is usually enough. If the feature isn't live yet, use pilot or internal-test conversations and say so on the page (`analysis.source`).
- Check for personal data before anything leaves the user's machine or goes on a page (`references/sharing.md`).
- **Images** (a feature that makes pictures, covers, product shots): a table with the input and the image file per row works, such as `brief,image` with `cover-01.png` (columns named image, image_url or image_path). Image parts inside messages work too. Put the image files next to the sample or pass `--images <folder>` to the review sheet: the sheet puts them inside itself, so it still works offline. Web links can't be shown offline: the sheet shows them as links, so ask for the files where you can. Keep each image under 8 MB.

## 2. Pick what to read

`python scripts/sample_traces.py traces.jsonl -o sample.json --n 60`

- 60 conversations is a good first round; 100 for a feature with many kinds of question.
- Half are flagged (thumbs down, low rating, hand-over or escalation, errors, unusually long), half random. Flagged ones find problems fast; random ones show problems nobody complains about and give a rough rate. Use `--flagged 0` if the user wants a plain random sample.
- If the export has no feedback or hand-over fields, all picks are random. Say so.
- The sampler shuffles the order so the reviewer doesn't read all the bad ones first.

## 3. The expert reads and marks

`python scripts/review_sheet.py sample.json --reviewer "<name>"` saves `<export>-review-sheet-<date>-<time>.html`.

- The **reviewer** is the one person who knows what good looks like for this feature (`bar.judge` later): a support lead, a clinician, a senior account manager. Not a committee, and not Claude.
- They open the sheet in a browser (it works offline and sends nothing anywhere), mark each conversation pass, fail or skip, and write one line on the **first** thing that went wrong. Plain words, what happened, not a category: "Says 60 days to return; our policy is 30", not "hallucination".
- About 1 to 2 minutes a conversation: an hour for 60. Tell the user this up front.
- They press **Save labels** and give the downloaded file back. Each save is a new file, `<export>-labels-<date>-<time>.json`, so the latest is easy to find. Copy the latest to `labels.json` for the next steps.

**Suggestions.** If the user asks, Claude can draft a verdict and note per conversation (`--suggest suggestions.json`). The sheet shows each draft as a suggestion the reviewer can take with one click. It never fills anything in by itself, and the page counts how many labels came from suggestions. Don't offer this by default: a reviewer who starts from Claude's view tends to keep it, and the point is their judgement. It helps most on a second round, once the reviewer has done one round alone.

## 4. Group the notes into failure modes

`python scripts/analyse.py summary labels.json` lists every fail note in review order.

- Read all the notes, then propose 3 to 7 failure modes. Each one: a short name, a definition a reviewer could mark pass or fail, and the conversations in it. Write them in `groups.json` (format in the script's help).
- Read the conversation behind each note as you group, not only the note. Where a note doesn't match what the conversation shows (a note from the wrong row is easy to make in a long review), group by the conversation and list the mismatches for the reviewer to check.
- Put each failed conversation in **one** group: the first thing that went wrong. Later problems in the same conversation are often caused by the first.
- Group by what went wrong for the user, not by guessed cause ("Wrong return rule", not "Retrieval failure").
- Leftovers that fit nothing: make an "Other" group only if it has fewer than 10% of fails, and list what's in it.
- Show the user the groups with counts and one example each, and ask them (or the reviewer) to merge, split or rename. Their names win.
- Ask for the **severity** of each: high (money, safety, legal, trust, or can't be undone), medium (costs time or money, can be fixed), low (annoying). Severity comes from the user, not from you.

## 5. Count and check you read enough

`python scripts/analyse.py count labels.json groups.json --sample sample.json`

- It counts each group, lists failed conversations not in a group yet, and reports saturation: where the last new failure mode first turned up.
- If the last quarter of the review (at least 15 conversations) found nothing new, the list is likely complete for this kind of traffic. If not, ask the reviewer to read about 20 more and run it again.
- With `--json`, it prints the `analysis` block and `failure_modes` (with real examples) for `decision.json`.

## 6. The findings page

`decision.json` with `mode: "analysis"`: the usual title, feature, question, date and stakes, plus:

- `analysis`: `source`, `sampled` (how picked, in words), `reviewer`, `reviewed`, `failed`, `skipped`, `random_reviewed`, `from_suggestion`, `last_new_at`, `evidence`.
- `failure_modes`: `id`, `name`, `definition`, `count`, `random_count`, `severity`, `examples` (trace id, the AI's answer as `quote`, and what the customer said as `asked`). Optionally a suggested bar: `target` and `check`.
- `reasons`: 2 to 5 findings in plain words, with evidence. `next.steps`: what to do now.
- No verdict: an error analysis finds problems; the ship call comes later, in a review.

The page ranks failure modes by severity times count, shows each with how often it turned up (and its 95% range), how bad it is and real examples, and says how the conversations were picked and whether enough were read.

**Counts and rates.** Flagged conversations are over-picked, so counts over the whole sample show which problems matter, not how often they happen. The random half gives a rough rate (`random_count` of `random_reviewed`). Say this plainly when the user quotes a rate.

## 7. From findings to a bar

`python scripts/analyse.py to-bar decision.json -o bar.json` starts a quality bar from the findings: same failure modes and definitions, with the reviewer as the judge. Then continue with step 2b of SKILL.md for each mode: the bar, how it's checked, must-pass, rollout, rollback and owner. High-severity modes start as must-pass. The fail notes from the review sheet make a ready labelled set for checking an AI judge later.
