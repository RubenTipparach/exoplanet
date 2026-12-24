## Why

"Every asteroid, planet, moon will have a map where you can lay a foundation for a city. Any other npc can go there and contest" (owner, 2026-12-24). Until now a colony in space was only a number beside a works.

## What Changes

- Every body with ground to stand on has a hex map of its own, grown from the game's seed: small for a rock, larger for a planet
- A ship lays the foundation of a city there, on the hex its player picks, and the city is a city like any other
- Anyone may land there. A Buggy drives off its ship as a unit, and an armed unit takes a works or a city of a people it is at war with by driving in
- The same screen and the same orders show and play every ground, in 3D and flat

## Capabilities

### New Capabilities

- `other-grounds`: a map for each body, with cities on it that others can contest.

### Modified Capabilities

None.

## Impact

Rules: `lib/core.js` (a map can stand beside another), `lib/game.js`, `lib/space.js`. Screens: `lib/play.js`, `lib/starmap.js`. Data: `grounds` and `crew` in `data/space.json`.
