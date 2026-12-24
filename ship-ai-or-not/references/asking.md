# Asking the user: clickable choices first

Choosing is faster than typing. Whenever you offer a choice, show it as **clickable options** if this session has a tool for that, and fall back to typed options only when it doesn't.

## Which tool
Check the tools available in this session. Don't name the tool to the user; just ask.
- **Claude apps (web, desktop, mobile):** the interactive-options tool (often named `ask_user_input`). It shows single-choice, multi-choice or ranking questions as tappable options, and the user can still type instead.
- **Claude Code and the Agent SDK:** `AskUserQuestion`. 1-4 questions per call, 2-4 options each, a header of up to 12 characters, `multiSelect` for several picks. An "Other" choice for free text is added automatically.
- **Neither available:** write the options as a short lettered list (A, B, C) with the recommended one first, and say the user can reply with a letter.

## How to ask
- **Keep the step label** in the question or header ("Start 2/4", "Bar 3/5"), so the steps still read in order.
- **2-4 options.** The recommended one first, marked "(recommended)", with a few words on why. Each option says in one line what happens if chosen.
- **Best guess as an option.** When you can guess (the decider, what exists today), offer the guess first and "Someone else" or "Skip" as others.
- **Leave room to type.** Every card lets the user answer in their own words.
- **Batch small questions.** Up to three related questions on one card, not one card per turn.
- **Facts stay open.** "What does it do?", "What did the pilot show?" and numbers are plain questions, not squeezed into options. A question can be part choice and part text: ask the choice on the card and the rest in one line.
- **Values can be skipped or filled in.** For a number, a name or a date (cases in the test, the decider, a deadline), give a text field or a line to type in, with a placeholder that shows the answer you expect ("e.g. 400 cases", "e.g. Greta, CPO", "e.g. 15 Feb"), and **Skip for now** as a choice. A skipped value stays open on the page; never fill it with a guess.
- **Never make the choice for the user** in text after the card. Wait for the answer.

## Where the skill offers choices
| Step | Question | Options |
|---|---|---|
| Start, first | Documents | I'll share them (spec, results, traces, example outputs, notes) · Look in my connected tools · No documents, ask me |
| Start | What exists today | Nothing measured yet (set the bar) · Outputs or conversations, but no list of what goes wrong (find what goes wrong) · Test or eval results (review them) |
| Start | Does a person check every output before anyone else sees it | Yes, always · Sometimes · No, it goes straight out (then ask in one line where it goes) |
| Start | Who decides and by when | Your guess · Someone else (type) · Skip |
| Start, user brought nothing | How to work | Step by step (recommended) · Paste everything · Best guess |
| Bar | Must-pass failure modes | Multi-choice over the drafted failure modes |
| Bar | Who judges what good is | Your guess (never the decider) · Someone else (type) |
| Bar | Planned test size, when it is too small for a must-pass bar | Test N cases (the number the bar needs) · Lower the bar to what the plan can show · Keep it and mark the test as a first look |
| Review | With the first page: go through what's still open? | Yes, one at a time (recommended) · Ask me later · No (see below) |
| Review | Each open question | Your best guess · Another likely answer · Don't know yet · Stop here |
| Review | After each draft, once the open questions are settled | Accept · Challenge a rating · Add context |
| Outcome | Status | Keep as draft · Mark final |
| Outcome | Sharing check, per item | Keep · Use the rewrite · Remove (several items on one card) |
| Outcome | Style (once, with the open-questions offer) | As in `brands.md`: brand packs, the Alpine look with their initials, colours given now, keep as it is |
| Outcome | Verdict colours (with a brand) | Brand colours · Call colours |

## Going through the open questions
A page often comes with things nobody knows yet: the open questions (`gaps`) and the facts that would change the call (`flip_facts`). Don't leave the user to find them. **Offer to go through them, in the message that shows the page:**

> **Go through what's still open?** 5 open questions, and 2 facts that could change the call.
> - **Yes, one at a time** (recommended): I ask, you tap or type, and then I update the page
> - **Ask me later**: I'll offer again before we finish, or when you come back to this page
> - **No**: they stay on the page as open, and I won't offer again

`render.py` prints an `open questions note` with the numbers and the list when the offer is due. Use the page's own count, so the chat and the page agree. Save the answer in `decision.json` as `open_questions`:

| Answer | `open_questions` | What happens |
|---|---|---|
| Yes | `done`, once you have gone through them | Ask as below. Afterwards ask only about questions that are new |
| Ask me later | `later` | Don't bring it up in the next replies. Offer once more before the page is final, and when the user comes back with the saved file |
| No | `no` | Don't offer again for this page. If the user asks for the questions themselves, go through them |

No answer, or an answer about something else, counts as "Ask me later". Ask the usual review question after this one is settled, not on the same card.

**After Yes:**
1. **One question per turn**, with progress ("Open question 2 of 5"). Start with the ones that could change the call or decide whether a must-pass mode applies at all, then the rest.
2. Say in half a sentence what the answer would change.
3. Make it clickable where the likely answers are clear: your best guess first, another likely answer, **Don't know yet**, **Stop here**. A fact or a number is a plain question. Never offer a made-up figure as an option.
4. Skip what only a test, interviews or somebody else can answer, and say so at the end: those stay open with **who** answers them and **by when** (`gaps` as `{"text", "who", "by"}`; ask the user for the name and date in one line). If that is all of them, don't offer. Offer to look first when a connected tool may hold the answer.
5. An answer is evidence like any other: save it with the user as its source and rate it honestly.
6. **Check what the answer touches.** An answer that changes who sees the output, whether a person checks it first, or whether it goes public (live, to customers, in an ad) means the stakes change: rate `stakes.severity` again and say so. Take out evidence that no longer fits (a fact about a group that is no longer in the launch). Roles: if one person now judges, decides and owns quality, say so and suggest another judge.
7. After the last one, or at "Stop here", update everything the answers touch, take the answered ones off the open list, write `changes` (what's new since the last version) and render **once**. Say in 2-4 lines what changed, whether the call moved, and what is still open. After "Stop here" with questions left, save `later`.
8. Then ask the review question.

**Only one thing open?** Ask it straight away, without the offer.

## The look, asked once
Content comes first. The first version uses the one installed brand pack if there is exactly one, otherwise the default look; don't open with a style question. Ask about the look **once**, on the same card as the open-questions offer (or as the review question when nothing is open): the brand packs, an upload, the Alpine look with their initials, colours given now, or keep it as it is. Then the answers and the look land in **one** new version, not one version per change. Don't ask again unless the user brings it up.
