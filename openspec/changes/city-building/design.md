## Context

Mockup M4. Page: `docs/mockups/city.html`. Rules: `lib/core.js`, `data/districts.json`. Drawing: `lib/city3d.js`.

## Decisions

- **Districts** earn from what they touch. The panel lists each part of the sum.
- **Strain** gathers each turn and fades by 0.4. At 30 native growth thickens, at 60 the hazard comes twice as often, at 90 swarms take the dirtiest district. Only the last is played in the mockup.
- **Gardens** take 1.8 strain away. An **arcology** puts a city on one hex so the rest can grow wild.
- **Growth**: a person eats 1 food. The store to grow is 10 plus 5 for each person.
- **Buildings**: streets join neighboring districts, plots fill what is left, taller toward the center. Each faction fills a plot its own way. The same city always grows the same buildings.

## Open questions

| Id | Question | Built this way for now |
|---|---|---|
| G1 | What "archology" means | Both arcologies and ruins |
| G6 | What strain leads to | The three steps above |
