---
tags: [ship-ai-or-not]
max_turns: 30
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Our scheduling agent books meetings across calendars. On 200 test requests it books the right slot 75% of the time; our bar was 70%. Each customer onboarding needs it to book 3 meetings (kickoff, training, review) and if any one fails, the customer has to sort it out by hand, which is exactly what we promised they won't have to do. Ship it? Step by step is fine but keep it short; best guess where you need to. Results come from our eval run on 12 Dec, graded by code against the calendar API.
