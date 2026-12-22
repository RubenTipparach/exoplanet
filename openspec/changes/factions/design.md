## Context

Mockup M7. Page: `docs/mockups/factions.html`. Data: `data/factions.json`. People: `tools/blender/build_leaders.py`.

## Decisions

- **A faction is an idea** held on the voyage, never a nation, a look or a body. People of any background belong to any faction.
- **A doctrine** is one rule nobody else has, with a gift and a cost. Double Shift, Open Water and keeping native growth are played in the city mockup. The rest are written only.
- **A leader stands in a place that is theirs**, an interior or a landscape, never on the game map (owner, 2026-12-22). Each has a silhouette, a face and an outfit of their own.
- **People** are sculpted by `tools/blender/build_leaders.py` from a table of measurements: solid forms joined and cut as distance fields (`sculpt.py`), hair as real strands, clothes with their own weave. No MakeHuman and no other body.
- **Two layers.** The place and the person are rendered apart and laid over each other, so the view shifts when the player drags. This is a picture of a 3D model, not live 3D.
- **The interface changes with the faction** (`ui-kit`).
- **Not done**: motion, speech, a face for each mood, more than one person for each faction.

## Open questions

| Id | Question | Built this way for now |
|---|---|---|
| F1 | Names and beliefs | The seven drafts |
| F2 | How far they differ | One rule, a gift, a cost, eight units, a district |
| F3 | Who writes the culture | Claude drafts, the owner corrects |
| L3 | The style of the people | Stylized and detailed, rendered |
| L4 | How leaders reach the screen | Rendered in two layers |
