## Context

Mockup M5. Page: `docs/mockups/workshop.html`. Rules: `lib/core.js`, `data/components.json`. Drawing: `lib/build3d.js`, `lib/units3d.js`.

## Decisions

- **No fixed unit types.** A unit is one chassis, one power source, tools, a skin and fittings.
- **The planet decides.** Weight is mass times gravity. Moves come from spare power against weight. Solar power follows the light at the ground. Lift grows with air pressure and falls with gravity. A laser reaches three hexes in clear air and one in haze.
- **One part for each faction** that nobody else can fit.
- **Names** are built from the tool and the chassis, so a design has a name before the player gives it one.

## Open questions

| Id | Question | Built this way for now |
|---|---|---|
| F2 | How far factions differ | One own part each |
