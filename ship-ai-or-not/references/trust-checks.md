# Trust checks

Before comparing results with the bar, check whether the results deserve trust. A leader can't audit eval code, but can ask these eight questions. Rate each in `trust[]`:

- `strong`: you can rely on it
- `medium`: usable, with a known gap
- `weak`: it could mislead
- `unknown`: nobody has checked (say so; don't guess)

Write the `summary` in plain words with the number behind it, and cite evidence.

| Check (`check`) | Question | Strong | Weak |
|---|---|---|---|
| `sample` | Were enough cases tested for each failure mode? | 100+ per must-pass mode, more for bars of 98%+ | Under 30 for a must-pass mode, or only an overall count |
| `realism` | Do the test inputs look like real use, edge cases included? | Sampled from real traffic or logs, plus known hard cases | Written by the team, or generated, with no real sample |
| `grading` | Has someone checked the grader against human judgement? | AI judge checked on held-out human labels: catches most failures (true positive rate) and passes most good answers (true negative rate), both about 90%+; or graded by code or the expert | AI judge never checked; or checked on the same examples used to write it |
| `breakdown` | Is each failure mode scored on its own? | A pass rate per mode | One blended score, or an average of 1-5 ratings |
| `consistency` | Does it pass every time, not just once? | Repeated runs; all-runs pass rate measured where it matters | One run, for a mode that needs the same answer every time |
| `freshness` | Were results measured on the model, prompt and data that will ship? | Same versions as launch, measured recently | Older model or prompt; provider changed the model since |
| `cost` | Are cost and response time per answer known and acceptable? | Measured on the test run, within limits | Unknown |
| `regression` | Are past failures still tested? | Known past failures in the test set | Fixed bugs not added; no regression set |

## How to apply
- Ask for what you need, one check at a time, in plain words: "How many conversations did you test the hand-over on?" not "what's your n?".
- **Look at examples.** Ask for 3-5 failed outputs per must-pass mode and read them. If the "failures" are the grader's mistakes, `grading` is weak.
- **Small samples:** the page draws a 95% range for each result. Say it in words: "84% on 50 cases could really be 71% to 92%."
- **AI judge checks:** a judge's overall agreement can look high when failures are rare. Ask how many real failures it caught, out of how many.
- **Blended scores:** ask for the split. If nobody can split it, `breakdown` is weak and the call can't be `ship` with high confidence.
- Trust ratings feed the confidence of the call and the warnings (`verdicts.md`).
