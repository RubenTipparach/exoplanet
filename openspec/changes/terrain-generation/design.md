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

## Movie mode

Owner, 2026-12-22: "I need a movie mode on terrain map stuff so the shaders don't destroy my phone". The water draws the world three times a picture, which a phone pays for in heat.

- `lib/movie.js` keeps the page's own script asleep on a phone. It shows a still, plays a recording when asked, and starts the live world only on "Live 3D".
- Recordings are made by `tools/mockups/film.mjs` from the live page: 960 x 960, 24 pictures a second, H.264, the end faded into the start.
- Live on a phone: one pixel a point, no smoothing of edges, at most 30 pictures a second, and it rests after 5 s untouched.
- A desktop opens live and has a Movie key.

## Open questions

| Id | Question | Built this way for now |
|---|---|---|
| L1 | Which planets take the Alpha Centauri palette | Only the temperate class |
| G6 | Whether the planet answers | Hazard and strain are named, not played |
