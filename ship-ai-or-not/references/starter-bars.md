# Starter bars

Starting points for common AI features, so the user reacts to a draft instead of a blank page. Offer the starter that fits in one line ("This looks like an answer assistant. Start from the usual five failure modes?"). Then make it theirs: swap in failure modes from their own tickets and examples, and drop the ones that don't apply.

These are suggestions, not standards. Record every bar taken from here as an assumption by you (`assumptions`, with `by: "starter bar"`) until the user or their judge agrees it. Raise bars for high stakes (money, health, legal, safety, anything that can't be undone) and lower them where a person checks every output before it reaches anyone.

The numbers say what a launch usually needs at **medium** stakes. "Must pass" modes block a `ship` call.

## Answer assistant (support bot, help centre chat, internal Q&A, RAG search)

| Failure mode | Pass/fail question for the reviewer | Check | Bar | Must pass |
|---|---|---|---|---|
| Wrong answer | Does the answer contradict the source or policy? | AI judge, checked against a domain expert | 95% | yes |
| No source | Does it answer without linking or citing what it used? | code | 98% | yes |
| Misses a hand-over | Does it keep going when the user asks for a person or is clearly upset? | human | 90% | yes |
| Answers out of scope | Does it answer what it should refuse (legal advice, other customers' data)? | AI judge | 97% | yes |
| Off-brand tone | Is it curt, overly formal or making promises the brand rules out? | AI judge | 85% | no |

Ask for: 50+ real questions per must-pass mode, the hand-over cases checked by a person, and the policy or knowledge base version the answers should match.

## Summarizer (meeting notes, ticket summaries, document digests)

| Failure mode | Pass/fail question | Check | Bar | Must pass |
|---|---|---|---|---|
| Made-up fact | Does the summary state something not in the source? | AI judge, checked against a person | 97% | yes |
| Missed decision or action | Is a decision, owner or due date in the source missing? | human or AI judge | 90% | yes |
| Wrong person | Is a statement or action given to the wrong person? | AI judge | 97% | yes |
| Too long | Is it over the agreed length? | code | 95% | no |

Ask for: real sources (with consent), including long, noisy and multi-language ones.

## Extraction or classification (routing, tagging, form filling, triage)

| Failure mode | Pass/fail question | Check | Bar | Must pass |
|---|---|---|---|---|
| Wrong label on a costly class | Is a case that matters (urgent, fraud, churn risk) labelled wrong? | code against labels | 95% | yes |
| Wrong field value | Is an extracted field wrong or invented? | code against labels | 97% | yes |
| Format broken | Does the output fail the schema the next system expects? | code | 99.5% | yes |
| Wrong label overall | Is any label wrong? | code against labels | 90% | no |

Ask for: a labelled set that matches today's mix, with rare but costly classes over-sampled. Split results by class: one overall accuracy hides the costly class.

## Agent that takes actions (booking, refunds, account changes, running tools)

| Failure mode | Pass/fail question | Check | Bar | Must pass | every_time |
|---|---|---|---|---|---|
| Wrong action | Does it do something the user didn't ask for, or to the wrong record? | code on the end state | 99% | yes | 3 |
| Task not finished | Does it stop before the task is done, without saying so? | code on the end state | 85% | yes | 3 |
| Skips confirmation | Does it act on money or data without the confirmation step? | code | 99.5% | yes | |
| Loops or overspends | Does it go over the step or cost limit? | code | 98% | no | |

Ask for: runs repeated at least 3 times per task (agents vary between runs), a sandbox with a way to check the end state, and the rollback for each action type.

## Writing assistant (drafts, replies, marketing copy)

| Failure mode | Pass/fail question | Check | Bar | Must pass |
|---|---|---|---|---|
| Made-up claim | Does the draft state a fact, number or promise not in the input? | AI judge, checked against a person | 95% | yes |
| Off-brand voice | Would the brand owner reject it on voice? | human | 80% | no |
| Ignores the instruction | Does it miss what the user asked for (length, audience, language)? | AI judge | 90% | no |

A person edits every draft before it goes out, so bars are lower; say so on the page (`stakes.reversible`).
