## Context

Mockup M5. Page: `docs/mockups/units.html`. Data: `data/units.json`. Rules: `lib/core.js`. Models: `lib/units3d.js`, `lib/rosters3d.js`.

## Decisions

- **Every unit belongs to one faction.** Eight each: a scout, a colony, a builder, a line unit, and four that only that faction would think of. The last is a late unit you build a war around.
- **A design comes from what a faction believes**, never from a nation or a body. Charter: public things, spoked wheels, canopies. Understory: grown, legs and leaves. Halden: treads, stacks, melt. Watch: faceted, closed, one red lamp. Archive: vaults, ribs, lanterns. Tidewrights: hulls, sails, rope. Quorum: many small like things, rings, petals.
- **One rule each**, a line long. The rules are written and not yet played.
- **The planet still matters, lightly.** Over 1.4 g a ground unit loses a move, under 0.6 g it gains one. Flyers need air. Haze cuts a beam to one hex. A horn is silent without air.
- **Models move**: wheels turn, legs step, rotors spin, only while the unit moves.
- **Triangles**: up to 29,000 for one unit in the mockup, about 15,000 for most. That is too many for a full map; far units need a lighter copy in the game. Not measured on real hardware.

## Open questions

| Id | Question | Built this way for now |
|---|---|---|
| U1 | How many units a faction should have | Eight |
| U2 | How big a unit stands on its hex | Larger than life, so it reads from above |
