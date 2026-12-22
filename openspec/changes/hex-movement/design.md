## Context

Mockup M3. Page: `docs/mockups/movement.html`. Rules: `lib/core.js`.

## Decisions

- **Cost** of a step depends on the ground and on how the unit travels: wheel, track, leg, hull, submarine or air. A river costs one move more.
- **The last step.** With any move left, a unit may take one more step.
- **Long orders** use A* over many turns, and the page numbers each stop with the turn it is reached.
- **Zones**: stepping beside an enemy ends the move.
- **Sight**: hills and peaks hide what is behind them. Ground seen earlier stays drawn, in gray, without its units.
- **Damage** follows the ratio of strengths to the power 0.7, on a base of 12 out of 24 health, with cover and up to 20% of seeded luck either way. The panel shows the range before the player commits.

## Open questions

| Id | Question | Built this way for now |
|---|---|---|
| G4 | How units share a hex | One to a hex |
| G5 | Who you play first | Computer factions; the rules repeat exactly, for online play later |
