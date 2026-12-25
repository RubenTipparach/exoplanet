## Context

Mockup M5. Page: `docs/mockups/units.html`. Data: `data/units.json`. Rules: `lib/core.js`. Models: `lib/units3d.js`, `lib/rosters3d.js`.

## Decisions

- **Every unit belongs to one faction.** Eight each: a scout, a colony, a builder, a line unit, and four that only that faction would think of. The last is a late unit you build a war around.
- **A design comes from what a faction believes**, never from a nation or a body. Charter: public things, glass, screens, speakers. Understory: grown shells and living skins on legs. Halden: treads, rams, radiators, heat. Watch: faceted, closed, one red light. Archive: lenses, rings, vaults. Tidewrights: hulls, floats, rigid wings. Quorum: many small like things, rings, one light. No cloth, wood, rope, hats or carriages: the units follow CLAUDE.md's "the future, not a storybook".
- **Three ages of make** (`ages` in `data/units.json`, `ageOf` in `core.js`). Landing, eras 0 and 1: made from the ship, with foil tanks, open trusses, sprung mesh wheels, soft suits and patched plate. Settlement, eras 2 and 3: fitted plate, sealed cabs, deep tires. Mastery, era 4 on: one smooth shell, open wheels, parts that hang on light. The hull paint, wear and panel size follow the age in the shader, so an age reads before a shape does.
- **A Line unit is re-equipped** as each age begins, because it is fielded all game. It is the same people with new gear. Its attack and defense grow too: 1.4 times in Settlement, twice in Mastery (owner, 2026-12-24).
- **Surface**: one shader for every part. It finds panels, bolts, chips and worn edges from the part's own shape, and shade in the corners is worked out once when the model is built.
- **One rule each**, a line long. The rules are written and not yet played.
- **The planet still matters, lightly.** Over 1.4 g a ground unit loses a move, under 0.6 g it gains one. Flyers need air. Haze cuts a beam to one hex. A horn is silent without air.
- **Models move**: wheels turn, legs step, rotors spin, only while the unit moves.
- **Triangles**: up to 41,000 for one unit in the mockup, most between 9,000 and 30,000. Squads of five are the heavy ones. The budget went up from 29,000 to give people real suits and gear up close. That is too many for a full map: far units need a lighter copy in the game. Not measured on real hardware.

## Open questions

| Id | Question | Built this way for now |
|---|---|---|
| U1 | How many units a faction should have | Eight |
| U2 | How big a unit stands on its hex | Larger than life, so it reads from above |
| G10 | What a new age does for a Line unit | Answered: "Stronger each age" |
