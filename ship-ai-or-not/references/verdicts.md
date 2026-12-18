# Calls, confidence and warnings

## Which call
| Call | Fits when |
|---|---|
| `ship` | Every must-pass mode meets its bar, trust is mostly strong or medium (no weak `grading` on a must-pass mode), cost and speed are within limits, and a rollback path and owner exist |
| `ship-limited` | The bar is met but trust is weak in places; or a must-pass mode is close and the risk can be contained (a segment, a beta, a human reviewing, a feature flag, a hand-over always visible); or the bar was set after results were seen |
| `hold` | A must-pass mode is clearly below its bar, or results are too untrustworthy to judge (weak `grading` and `sample` together). List the fixes and when to review again |
| `stop` | It fails on what matters with no credible fix in sight, or the value doesn't justify the cost or risk. Say what the team does instead |

A must-pass mode below its bar rules out `ship` (the checker refuses it). If the leader believes the bar was wrong, agree a new bar first, with a reason, and note it on the page.

## Confidence
- `high`: results trustworthy on the checks that matter for this call, and the call is not close.
- `medium`: one or two medium or weak checks, or a result near its bar.
- `low`: several weak or unknown checks. A `low` call is fine if it's honest; then the flip facts say what would settle it.

## Warnings the page adds by itself
These show on a `ship` (and some on `ship-limited`) call whatever the text says. They don't block the call: the leader decides, the page stays honest. Mention each one in chat.
- The bar was set after the results were seen.
- An AI judge scores a must-pass mode and nobody checked it against human labels.
- A must-pass result clears its bar, but its 95% range reaches below it (too few cases to be sure).
- A mode that must work k times in a row passes per run but not k in a row.

## Flip facts
Up to 3 facts that would change the call, each with the call it would change to and how to find out. For `ship-limited` and `hold`, at least one should say what would make it `ship`.
