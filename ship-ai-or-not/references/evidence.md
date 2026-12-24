# Evidence strength

Every fact goes in `evidence[]` with `id` (E1, E2…), `claim`, `source`, optional `url`, and `strength` 0-4.
Simplified from Itamar Gilad's confidence meter. Rate what the evidence *is*, not how much you like it.

| Strength | Name | Typical examples for an AI feature | Not this |
|---|---|---|---|
| 0 | Assumption | Your guess; a pass rate or cost nobody measured; "the model is good at this" | — |
| 1 | Opinion | "It looks good in the demo", an exec's impression, a vendor's benchmark claim, one loud user | A senior title does not raise the level |
| 2 | Anecdote | A handful of outputs read by hand, a few support tickets, an engineer's cost estimate, a small prototype review | 30 tickets from one account |
| 3 | Data | An eval run on 100+ cases, a checked AI judge, a labelling study, usage metrics, many tickets across accounts | A score nobody can split by failure mode, or graded by an unchecked judge (treat as 2) |
| 4 | Tested | Measured on the exact version that ships with real users: a beta, a limited launch, an A/B test, a weekly production sample | A test with colleagues as the only users |

Rules
- **Missing information is not evidence.** "No judge check yet" goes in `gaps` (shown as "What we don't know yet"), never in `evidence`. The checker rejects evidence claims that start with "No …".
- **One fact, one item.** Split "the eval and the beta show…" into two items.
- **Source must be findable.** "Langfuse dataset support-v3, run 15 Dec" beats "evals". Add a `url` when you read it from a connector.
- **Case counts belong in the claim.** "96.5% on 200 cases" not "96.5%".
- **The team's estimate is level 2** if it comes from the people who measured or built it, otherwise level 1. Say "estimate" in the claim.
- **Conflicting evidence:** keep both items, and say which one you weighted and why.
- **A plan is not a fact.** A spec, PRD or roadmap says what is planned, not what is true. Write such a claim as planned ("Creators review every image before export (planned)") and rate it 1, or 0 when nobody has agreed it yet. A document that records a measurement keeps that measurement's level.
- **Cite where it fits.** Link an item only to the claims it supports. After the user's answers change the scope, take out citations that no longer fit, and evidence nothing cites any more.
- **Old evidence:** results from an older model, prompt or data are at most level 2 for the version that ships.
