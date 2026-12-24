## Why

"Playtest, make a a dozen playthroughs, add another 7 factions and then playtest those, double length of tech tree" (owner, 2026-12-24). Up to 12 can play, and there were seven factions, so a large map had some of them twice.

## What Changes

- Seven more factions, fourteen in all: the Loft, the Wakened, the Remade, Free Carriers, the Outbound, the Attendants and the Sixth Deck. Each has a belief, a doctrine with a gift and a cost that the game plays, an ending, eight units, a way of building, city names and interface hardware
- The leaders of the seven are drawn with their faces covered until they are sculpted
- The research tree is twice as long: 70 techs in fourteen eras, four more districts and more wonders
- A faction comes twice only past fourteen players, which the game does not allow
- Rivals seldom join a war against a people already fighting one
- A unit's shape is built once and shared, so going from one ground to another no longer rebuilds every machine

## Capabilities

### New Capabilities

- `seven-more`: the seven later factions, and how they play.

### Modified Capabilities

None.

## Impact

Data: `data/factions.json`, `data/units.json`, `data/techs.json`, `data/districts.json`, `data/wonders.json`, `data/combat.json`, `data/game.json`. Rules: `lib/core.js`, `lib/game.js`. Models: `lib/rosters3d.js`, `lib/city3d.js`, `lib/units3d.js`. Hardware and portraits: `tools/blender/build_ui_kit.py`, `tools/blender/build_masks.py`.
