## Why

"Hex grid movement system" is on the owner's list of things to mock up (2026-12-22).

## What Changes

- One unit to a hex
- A move is planned first and made by a second click or by End turn, and can be canceled at any time
- Units can sleep, stand guard and explore by themselves
- Reach, long orders, sight, rivers, zones of control and a fight
- No game code. It waits for the gate in CLAUDE.md, section 2.

## Capabilities

### New Capabilities

- `hex-movement`: how units move, see and fight on the hex map.

### Modified Capabilities

None.

## Impact

Page: `docs/mockups/movement.html`. Rules: `lib/core.js`.
