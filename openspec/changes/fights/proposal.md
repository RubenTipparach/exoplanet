## Why

"show me mockup of fight" (owner, 2026-12-23). Until now a fight was one line of text in the Movement mockup: numbers changed and a
unit vanished.

## What Changes

- A page of its own, M13, with two small forces drawn up on a planet
- The likely loss on both sides is shown first. A second tap attacks
- The fight is played out on the map with each unit's own weapon: mauls, melt, rails, light, thorns, sound, rockets
- Soldiers fall and machines burn as health is lost, and a beaten unit leaves a mark on the ground
- Slow, Skip, Again and Close up keys
- No game code. It waits for the gate in CLAUDE.md, section 2.

## Capabilities

### New Capabilities

- `fights`: how a fight is previewed, shown and remembered on the map.

### Modified Capabilities

None. The damage rule stays the one `hex-movement` describes, now in one function both pages call.

## Impact

Page: `docs/mockups/fight.html`. Library: `lib/fight3d.js`. Rules: `clash`, `shares` and `standing` in `lib/core.js`. Data: `data/combat.json`.
