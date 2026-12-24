## Why

"im not a fan of the unit workshop, each civ should have unique looking units with lots of unique ones for their civ, no need for unit workshop, I like the civ 5/civ 6 approach better" (owner, 2026-12-22). This replaces the unit workshop, in which players mixed parts.

"Make units look really good. Rep resent various ages" (owner, 2026-12-23). Every model was redrawn, and a unit now shows the age it was made in.

## What Changes

- 112 units, eight to a faction, none shared, each modeled by hand
- Three ages of make: Landing, Settlement, Mastery. A unit is made in the age of its tech, and a faction's Line unit is drawn in every age it lives through
- One special rule for each unit
- A tech opens each faction's own unit
- The planet still changes what a unit can do
- The workshop, its 37 parts and the one part per faction are gone
- No game code. It waits for the gate in CLAUDE.md, section 2.

## Capabilities

### New Capabilities

- `unit-rosters`: which units a faction has, and what a planet does to them.

### Modified Capabilities

None.

## Impact

Page: `docs/mockups/units.html`. Data: `data/units.json`. Rules: `unitOn` in `lib/core.js`. Models: `lib/units3d.js` (the kit), `lib/rosters3d.js` (the 112 designs).
