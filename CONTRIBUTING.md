# Contributing

Thanks for helping.

## Principles
- **Evidence first.** The skill must never present an unsourced number as fact. Keep that true in code, references and examples.
- **For leaders, not engineers.** Plain words on the page. Eval jargon goes in `references/glossary.md`.
- **Standard library only** for scripts. Optional dependencies must degrade gracefully (the schema test skips without `jsonschema`).
- **Data then page.** Change what goes into `decision.json` and how `render.py` shows it. Never hand-write decision pages.
- **Small SKILL.md.** Detail goes in `references/`, loaded only when needed.

## Before a pull request
```bash
cd tests && python -m unittest
python ship-ai-or-not/scripts/render.py examples/support-assistant/decision.json -o /tmp/decision.html
```
If you change the review example, copy it to `ship-ai-or-not/assets/example-decision.json` too (a test checks they match). If you change the page, re-render `docs/index.html` and `docs/bar.html`.

## Test cases
`ship-ai-or-not/evals/` uses the `claude plugin eval` layout. From `ship-ai-or-not/`: `claude plugin eval . --allow-tools Write,Edit,Bash --scaffold`. These are real model runs and cost tokens.
