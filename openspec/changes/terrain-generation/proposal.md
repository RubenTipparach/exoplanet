## Why

"Truly alien worlds" on hexes, with "curved shore look and beautiful oceans", Proxima in the Alpha Centauri palette, and "different colored waters for different liquid types" (owner, 2026-12-22).

## What Changes

- A seeded generator for a hex map in twelve classes
- Shores drawn as curves over the hex grid
- A named liquid with its own colors for each class
- No game code. It waits for the gate in CLAUDE.md, section 2.

## Capabilities

### New Capabilities

- `terrain-generation`: how a planet's class and a seed become a hex map, and how it is drawn.

### Modified Capabilities

None.

## Impact

Page: `docs/mockups/terrain.html`. Rules: `lib/core.js`. Drawing: `lib/world3d.js`.
