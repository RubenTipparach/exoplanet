## Why

"more like civ 5: bigger maps, barbarians, city states." and "i did say bigger maps right? with like up 8-12 players?" (owner, 2026-12-24). The seven factions had the planet to themselves.

## What Changes

- Five map sizes, up to 92 by 58 hexes, with the number of players picked apart from the size: 2 to 12
- Raiders: camps in unseen ground that send out units, rob cities with nobody on guard and can be burned
- Free cities: one-town peoples who trade gifts for friendship and ask for things
- Past seven players a faction appears twice, the second time as a colony of its own with its own name, leader and colors

## Capabilities

### New Capabilities

- `wild-and-free`: big maps for up to 12 peoples, raiders in camps, and free cities.

### Modified Capabilities

None.

## Impact

Rules: `lib/wild.js`, `lib/game.js`. Data: `data/wild.json`, `sizes` and `seconds` in `data/game.json`. Page: `lib/play.js`, `lib/menu.js`, `lib/world3d.js` (ground and plants in chunks), `lib/city3d.js` (the camp).
