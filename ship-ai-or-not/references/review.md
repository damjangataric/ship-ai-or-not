# Review loop

After the first full draft, render the page and show the draft in chat in 3-5 lines: the call, the confidence, the key reasons, and the flip facts.

## Flip facts
A flip fact is a fact we don't have that would change the call if we learned it. Good ones are specific and findable:
- "Hand-over passes 90% or more on 100 new conversations" (findable in a week) beats "quality improves".
- Each has `would_change_to` and `how_to_find` (who, how, by when).
- Up to 3. If there are more, the call is probably `hold` with low confidence.

## The loop
1. Ask one question, as clickable options when the app allows (`asking.md`). If the page has open questions and the user hasn't been asked yet, that is the offer to go through them: **Yes**, **Ask me later** or **No** ("Going through the open questions" in `asking.md`). Otherwise: **Accept**, **Challenge a rating** or **Add context**.
2. If the user adds results or context, or disputes a rating, update only those items in `decision.json`, re-run the trust checks that depend on them, check whether the stakes, the roles and the cited evidence still fit, write `changes`, and re-render.
3. If the user pushes for a different call, follow "assess before you agree" in SKILL.md.
4. Stop when the user accepts, or when every flip fact needs work outside this conversation (more cases, a judge check, a fix). The flip facts then become next steps.
