## Context

Mockup M2. Page: `docs/mockups/terrain.html`. Rules: `lib/core.js`. Drawing: `lib/world3d.js`.

## Decisions

- **One seed, one map.** Planet, size and seed decide everything. The generator is forked per step.
- **Sea level is a share**, not a height, so an oceanic world is about 80% water on any seed.
- **Land**: the top 9% is peaks and the top 32% hills. Rivers run along hex edges, downhill to a liquid.
- **The coast is a curve.** Hexes hold the rules. The drawing takes a smooth signed distance to the waterline, bent by noise, and shapes beach, lagoon, shelf and deep from it. The waterline wanders inside the edge hexes and never moves a rule.
- **Liquids** and their look: water (steel teal), blackwater (amber to black), open ocean (vivid blue), warm water (jade), meltwater (milky turquoise), brine under ice (ice blue), methane (amber to near black), acid (yellow green), purple bloom (violet), lava, oasis water (emerald) and salt brine (pink).
- **Sites**: 3 ruins, 2 vents and 8 lodes on a standard map, kept apart. Magmatic worlds have more vents.
- **Hazards** are one per class. They are named here and played in mockup M10.
- **Cost**: not measured. The cloud session has no graphics card.

## Open questions

| Id | Question | Built this way for now |
|---|---|---|
| L1 | Which planets take the Alpha Centauri palette | Only the temperate class |
| G6 | Whether the planet answers | Hazard and strain are named, not played |
