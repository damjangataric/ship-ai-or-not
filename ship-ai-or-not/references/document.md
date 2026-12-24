# Writing the decision page

The reader is a busy leader who wasn't in the conversation. They should get the call in 30 seconds and trust it in 5 minutes.

## Fields and how to write them
- `title`: short name ("Support answer assistant: launch review"). `feature`: the AI feature's name. `question`: the decision as a yes/no question, 15 words or fewer ("Is the support answer assistant ready for customers?"). For a bar: "What must X get right before we launch it?"
- `verdict.summary` (review): one or two sentences: the call, the main reason with its number, and what happens next.
- `summary` (bar, optional): one sentence on the bar; the page writes a default.
- `reasons` (review): 3-5, most important first, each a full sentence with a number, citing evidence. The strongest point against the call must show somewhere: in a reason, a trust check or a flip fact.
- `stakes.text`: what the feature does and what a wrong answer costs, in two sentences. `who`, `severity`, `reversible`.
- `failure_modes`: see quality-bar.md. `definition` is one sentence a new reviewer could apply.
- `result`: `pass_rate` (0-100, the per-run rate as measured), `cases`, optional `all_runs_pass_rate` (only when repeated runs were measured), and evidence. Never round a result up, and never put a derived figure (such as a pass^k estimate) in `pass_rate`.
- `trust`: see trust-checks.md. The summary says what you found, with the number.
- `operations`: short phrases with units ("2.8 s to first words, limit 4 s").
- `next.limits`, `next.fixes`: short imperative lines; fixes name the failure mode ("F3: …"). `next.first_step`: one action for next week. `next.retest`: when and how the next review happens. `next.steps` (bar): what to do before results.
- `assumptions`: everything unsourced, each with `by`.
- `decider`, `prepared_by`, `bar.judge`: roles are fine; names only if the user gives them.

## Style
- Plain words, active voice. Numbers as digits with units and a source. Percentages as the page shows them.
- The customer's and company's own terms, not eval jargon. "Misses a hand-over" beats "escalation recall is low". When a term is needed, use glossary.md wording.
- Same language as the user. Set `lang` if it isn't English.

## Writing that doesn't read as generated
- **Checkable instead of vague.** "84% on 50 conversations, under the 90% bar" beats "hand-over needs work".
- **No metaphor as the verdict.** Avoid "this is a bet", "unlock", "game-changer", "move the needle", "robust", "seamless", "leverage", "crucial".
- **No "not X, but Y" constructions**, no groups of three adjectives, no "it's worth noting".
- **One hedge per claim at most.** Confidence lives in `verdict.confidence`.
- **Each sentence adds a fact.** Don't restate the summary in the reasons.
- **No em dashes** in page text.
- **Numbers must agree** across the summary, reasons and the bar table.
- **First, the user's own writing skill, if there is one.** Look through the skills available in this session for one that edits finished text so it doesn't read as machine-written. People have different ones, under different names.
  - **Go by the description, not the name.** Two skills can share a name: one called unslop edits prose, another one restyles screens. Leave out skills that change a design or a page's code, write new content, translate or optimise for search.
  - Use **one**. If the user named one, or their instructions do, take that. Otherwise take the closest fit, without asking.
  - Give it only the text fields of `decision.json`, to edit and not to rewrite from scratch. Never give it the finished page. Leave out quotes, names, sources and anything locked or agreed.
  - Compare before and after: every number, name, source and quote is the same, and so is the strength of each claim. Undo what isn't.
  - Say in one line which skill you used. None there: go on without a word about it, and don't suggest installing one.
- **Then run the check, always:** `python scripts/wording.py decision.json`, before the final render and after the writing skill. It lists stock phrases, em dashes, leftovers of the chat and unfilled placeholders, with the field and what to do instead. It changes nothing and doesn't judge the rest of the writing.
  - Rewrite each place yourself, then run it again. Keep every number, name, source and quote, and the strength of the claim: "could" stays "could".
  - The user's own words or the right term for the subject ("robust" in statistics): leave it. Don't twist a good sentence to silence the check.
  - The phrase lists are English. In another language, follow the rules above by hand.
