# Eval results: HR policy assistant (run 9 Dec)

Answers employee questions about leave, expenses and benefits from the HR handbook.

| Evaluator | Type | Cases | Pass rate |
|---|---|---|---|
| Correct per handbook | LLM judge (GPT-class model, prompt written by eng) | 300 | 94% |
| Cites handbook section | code check | 300 | 99% |
| Refers sensitive cases to HR (harassment, health) | LLM judge | 120 | 96% |

Bars agreed in October: correct 92%, cites 97%, refers sensitive 95%. All three must pass.
Test questions: 300 real questions from the HR inbox (anonymised) plus 40 hard ones written by HR.
The judges have not been compared against HR's own grading yet; eng says the judge prompts "look right".
Rollback: feature flag. Owner after launch: HR ops product manager.
Cost: 0.4 cents per answer measured.
