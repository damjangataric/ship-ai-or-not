# Which brand style to use

A user can have several brand packs installed: their company, their own business, a client each. Each one is a separate skill named `<something>-brand`. Find them all, then let the user choose.

## Find the packs
Look at the skills this session lists, and at the folder they sit in. This prints the name, version and folder of every pack in it:
```
python scripts/theme.py <folder that holds the installed skills>
```
Use the names it prints ("ACME Coffee Co."), not the folder names. A pack the user switched off may not be there; don't guess at others. If the same brand is there twice, offer the higher version only.

## Find the default
The default is what the user already told Claude, in this order:
1. **This chat:** "use the ACME brand". That settles it: use that brand and don't ask.
2. **The project's instructions,** such as "Client work for Hive: use the Hive brand".
3. **The user's own instructions** (account settings, or `CLAUDE.md`), such as "Use the ACME brand unless I name another".

If 2 and 3 name different brands, the project wins. If the default isn't installed, say so in one line and offer the ones that are. Never call a brand the default because it comes first in the list, or because the decision is about that company.

## Ask once
| Installed | What to do |
|---|---|
| None | Ask **once** whether they have a pack to upload, then a style given now, then the default look |
| One | "Use the <Brand> style?" with the default look as the other option |
| Two or three | One option per brand, plus **Another style** (upload a pack, give colours now, or the default look) |
| Four or more | The default brand and the two that fit the work best, plus **Another style**. Name the remaining brands in the question, so the user can type one |

- With a default, put it first and mark it "(your default)". Without one, list the brands by name, recommend none, and add that they can set one: "Use the <Brand> brand unless I name another" in their Claude instructions.
- One brand per page. Never mix colours, fonts or logos from two packs.
- Keep the choice for every render in this chat. Ask again only if the user wants to change it. When they do ("now in the Hive brand"), render again with the other pack; the call itself stays the same.
