# Setting the quality bar

The bar says, before any result is seen, what an AI feature must get right to launch. It turns "it feels good" into a few pass rates the team agrees to. The leader owns it; engineering builds the checks.

## 1. Failure modes
A failure mode is one way the feature lets a user down, written so a reviewer can mark a single output pass or fail.

- **Start from real failures.** Support tickets, a prototype review, beta feedback, the user's own examples, an incident. Ask: "Show me 3 answers you'd be embarrassed by." If nothing real exists yet, draft from the stakes and mark each as an assumption, then plan to read about 100 real outputs once they exist (error analysis) and revise.
- **Specific, not generic.** "States a refund rule that contradicts the help centre" beats "hallucination". "Keeps answering when the customer asks for a person" beats "poor escalation".
- **Outcome, not mechanics.** Judge what the user gets ("the booking was made"), not whether a tool call ran.
- **3 to 7 modes.** More than 10 means some are the same failure in different words: merge them.
- **Pass or fail, not 1-5.** A 1-5 scale hides what "3" means and drifts between reviewers. If a mode has degrees, split it into two pass/fail modes.
- Fill `id` (F1, F2…), `name` (3-5 words), `definition` (one sentence a new reviewer could apply), and cite evidence for why it matters.

## 2. Must pass or nice to have
`must_pass: true` for modes that would hurt users, money, trust or the law. Usually 2 to 4. A must-pass mode below its bar blocks a `ship` call. Other modes are tracked and can be fixed after launch.

## 3. How each mode is checked (`check`)
Pick the cheapest check that gives a trustworthy answer:

| Check | Use for | Watch out |
|---|---|---|
| `code` | Format, length, a link present, forbidden words, language, valid JSON | Can't judge meaning |
| `llm-judge` | Meaning and quality: correct per source, tone, relevance | Must be checked against a human on 30-100 labelled cases before its numbers count |
| `human` | High stakes, small volume, subtle judgement | Slow; needs one consistent reviewer or written guidance |
| `mixed` | A code filter plus a judge or a person | Say which part decides |

Put who checks in `checked_by` ("support lead", "AI judge checked against the support lead").

## 4. The bar per mode (`target`)
The pass rate needed before launch, 0-100.
- **Set it from the stakes and today's alternative**, not from the current results. What does a human agent, the old search, or doing nothing get right today? A bar under that needs a reason.
- **High stakes, high bar.** Harm, legal exposure or money lost: 98-99% and usually human-checked. Annoyances: 80-90% can be fine.
- **Every time** (`every_time`: k): if a customer needs the same right answer on repeated asks, or an agent must succeed on every step, set k (for example 3). The page then compares the rate of passing all k runs with the bar, so the bar is for all k together. 90% per run is about 73% for 3 in a row. Put `every_time` on the mode itself; a separate "all 3 in a row" mode double counts.
- **Enough cases to tell.** With 20 cases, 95% could really be anywhere from 76% to 99%. For a 95% bar, plan at least 100-200 cases for that mode; for 99%, several hundred.

## 5. Who judges good (`bar.judge`)
One person, usually the PM or a domain expert, whose judgement defines pass and fail. A committee makes the line blurry. Others contribute examples; one person decides.

## 6. Running it (`operations`)
- `cost` and `latency`: limits per answer, from the business case.
- `rollout`: who gets it first (internal, a %, a segment, a beta).
- `rollback`: how to turn it off and how fast.
- `owner`: the named role who owns quality after launch.
- `monitoring`: what is watched after launch (a weekly sample graded the same way, user corrections, hand-overs, complaints).

## 7. Before results come in (`next.steps`)
Typical steps: collect 100-200 real inputs (with consent), add known hard cases and past failures, label 30-100 cases by hand to check any AI judge, run the eval, then review against this bar.

Record `bar.set_on` and `bar.before_results`.
