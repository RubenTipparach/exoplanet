# Exoplanet

A 4X strategy game on real exoplanets, played on hexagons in the browser. A colony ship broke up into seven factions
with seven ideas about how to live on a new world. You pick one of 87 known planets, land, build, research, design your
own units from parts, and find out what the planet thinks of you.

**There is no game yet.** The repository holds mockups. No game code is written until the owner has approved the look
and the play of every one (CLAUDE.md, section 2).

| Look at | Where |
|---|---|
| The mockups and where each stands | `mockup-work.md`, and the tracker linked there |
| The rules for working here | `CLAUDE.md` |
| What is designed | `openspec/changes/` |
| Data the mockups run on | `data/` |

Open a mockup by serving the folder: `python3 -m http.server -d docs/mockups`, then `http://localhost:8000/tracker.html`.

Check everything: `tools/check.sh`.

Planet data: [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/) and the
[Habitable Worlds Catalog](https://phl.upr.edu/hwc) (PHL, University of Puerto Rico at Arecibo). Sizes, stars, light and
orbits are measured, some of them as limits or estimates. Every surface is invented.
