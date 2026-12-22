## Context

Mockup M7. Page: `docs/mockups/factions.html`. Data: `data/factions.json`. People: `tools/blender/build_colonists.py`.

## Decisions

- **A faction is an idea** held on the voyage, never a nation, a look or a body. People of any background belong to any faction.
- **A doctrine** is one rule nobody else has, with a gift and a cost. Double Shift, Open Water and keeping native growth are played in the city mockup. The rest are written only.
- **People** come from one table of measurements and `tools/blender/sculpt.py`: solid forms joined and cut as distance fields, then turned to triangles. No MakeHuman and no other body. The budget is 19,000 triangles for a leader and the build fails above it.
- **Not done**: a skeleton and motion, hands that hold things, more than one person for each faction.

## Open questions

| Id | Question | Built this way for now |
|---|---|---|
| F1 | Names and beliefs | The seven drafts |
| F2 | How far they differ | One rule, a gift, a cost, a part, a district |
| F3 | Who writes the culture | Claude drafts, the owner corrects |
| L3 | The style of the people | Smooth low-poly |
