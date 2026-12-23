## Context

Mockup M1. Page: `docs/mockups/worlds.html`. Data: `data/worlds.json`, built by `tools/build_worlds.py`; `data/world_classes.json`.

## Decisions

- **The list.** 70 planets are the [Habitable Worlds Catalog](https://phl.upr.edu/hwc)'s: 29 conservative, 41 optimistic. It does not hold 87, so 17 are added from the [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/): 3 cold worlds for the ice and methane classes, and the 14 next closest to Earth by size and starlight. Each row says which list it is from.
- **Measured and invented stay apart.** `measured` holds the archive's values. `setting` holds what we made up: class, seed. The page labels both.
- **Gravity** is mass over radius squared. Where only a limit on mass is known it is estimated from the radius.
- **Classes** are temperate, pluvial, oceanic, hycean, eyeball, glacial, titan, shroud, miasma, magmatic, arid and saline. A class fits the planet's size and light, then the classes are spread so each is used by at least four planets.
- **Proxima Cen b** is the first planet offered: Alpha Centauri's own.

## Open questions

| Id | Question | Built this way for now |
|---|---|---|
| G2 | What "miamatic" means | Both a miasma and a magmatic class |
| G3 | The 17 added planets | Kept |
