# ship-ai-or-not for your team

A one-page guide for product teams sharing this skill.

## What it is
A Claude skill that helps decide whether an AI feature is good enough to ship. Before results, it sets the quality bar. When results come in, it checks whether they can be trusted and makes a call: ship, ship limited, hold and fix, or stop. It produces a page you can share. It reads Jira, Confluence and eval platforms if they're connected to your Claude account. It never writes to them.

## Get it
Pick one:
1. **Whole organisation (admin):** upload `ship-ai-or-not.skill` as an organisation skill, so everyone has it.
2. **Just you:** download `ship-ai-or-not.skill` from the latest release, then upload it in your Claude settings under skills.
3. **Claude Code:** `claude plugin marketplace add damjangataric/ship-ai-or-not`, then `claude plugin install ship-ai-or-not@ship-ai-or-not`. To turn it on for a whole repo, add `--scope project` and commit `.claude/settings.json`.

## Make the pages look like your company
If your team has a brand pack made with [brand-system](https://github.com/damjangataric/brand-system) (a skill named `<company>-brand`), install it too. ship-ai-or-not finds it and offers your colours, fonts and logo.

**More than one brand?** Install a pack for each. ship-ai-or-not shows them as choices. To set a default, write "Use the <Company> brand unless I name another" in your Claude settings under Instructions, or name a client's brand in that project's instructions. Your default comes first in the list.

## Use it well
- **Set the bar first.** Agree what good enough means before anyone shows numbers. A bar set afterwards shows a warning on the page.
- **Bring real failures.** Support tickets, prototype reviews, examples you'd be embarrassed by. They make the best failure modes.
- **Bring the results split by failure mode,** with case counts, and say how each was graded. An export from your eval platform is ideal.
- **Share the page, not the chat.** Keep the `.json` with the same name and version next to it, so the review can be repeated after fixes.

## Good to know
- Results graded by an AI judge count fully only once someone has checked the judge against people.
- A must-pass failure mode below its bar rules out a plain "ship".
- Questions or bugs: open an issue at https://github.com/damjangataric/ship-ai-or-not/issues.
