## Why

"with a dash of high frontier: build and launch space ship parts in to low orbit, assemble a ship, and launch it to mine/exploit solar system. build a map with rails similar to my high frontier game, I want to explore other planets, produce exotic space ship parts that will allow me to fly farther and do more industrialization of the solar system." (owner, 2026-12-24)

## What Changes

- A Launch yard district, and ship parts as things a city builds
- Lifting parts and fuel to low orbit for energy, by weight and by the planet's gravity
- Ships put together from parts, with fuel, burns and mass by the rocket equation
- A rail map of the planet's own system: zones, transfer points, burns, landings, air and radiation, and 24 sites
- Surveying, claiming, works that send things home, cities (openspec change `other-grounds`), and six exotic parts each made on one kind of ground

## Capabilities

### New Capabilities

- `space-program`: ships built from parts and flown over a rail map to mine the system.

### Modified Capabilities

None.

## Impact

Rules: `lib/space.js`. Screens: `lib/starmap.js`. Models: `lib/ship3d.js`, the Launch yard in `lib/city3d.js`. Data: `data/space.json`, `pad` in `data/districts.json`.
