## Context

Mockup M3. Page: `docs/mockups/movement.html`. Rules: `lib/core.js`.

## Decisions

- **Cost** of a step depends on the ground and on how the unit travels: wheel, track, leg, hull, submarine or air. A river costs one move more.
- **The last step.** With any move left, a unit may take one more step.
- **Plan, then confirm** (owner, 2026-12-23: "need to plan first, then click again to confirm move, can plan multi turn moves, if plan, and player clicks end turn move at end of turn, if planned, can click to cancle at any time, units can also sleep, guard, auto explroe"). The first click draws the plan. A second click on the same hex spends this turn's moves now. A plan left alone is walked at End turn, before the enemy moves, then a turn's worth at each End turn after.
- **Cancel** is a key in the order bar, Esc, or a click on the unit. A unit already walking stops at the next free hex and keeps the moves it has not spent.
- **An attack** keeps its own two clicks. End turn never makes an attack the player only previewed. Clicking an enemy out of reach plans a walk to its side.
- **Sleep** lasts until an enemy that was not there comes in sight, or the unit is hit.
- **Guard** gives 25% cover at once and 50% from the next turn (`data/movement.json`). It lasts until canceled, or the unit moves or attacks.
- **Explore** plans its own next stop, draws it like any plan and goes at End turn. It walks only over ground already seen, keeps away from enemies in sight, and stops when nothing new can be reached.
- **Units with orders are passed over** by Next unit. The panel counts those still waiting. End turn is never blocked.
- **Long orders** use A* over many turns, and the page numbers each stop with the turn it is reached.
- **Zones**: stepping beside an enemy ends the move.
- **Sight**: hills and peaks hide what is behind them. Ground seen earlier stays drawn, in gray, without its units.
- **Damage** follows the ratio of strengths to the power 0.7, on a base of 12 out of 24 health, with cover and up to 20% of seeded luck either way. The panel shows the range before the player commits.

## Open questions

| Id | Question | Built this way for now |
|---|---|---|
| G4 | How units share a hex | One to a hex |
| G8 | What guard does | Better cover only |
| G9 | Whether End turn stops for units with no orders | It counts them and never stops |
| G5 | Who you play first | Computer factions; the rules repeat exactly, for online play later |
