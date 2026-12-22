## Why

"Our approach: pick from 87 known earth like exoplanets known to science, each with its unique size, star, planetary terrain" (owner, 2026-12-22).

## What Changes

- A list of 87 real planets with their measured values
- Twelve classes of surface, and one class for each planet
- A chooser with a globe, filters and Earth's size drawn at the same scale
- No game code. It waits for the gate in CLAUDE.md, section 2.

## Capabilities

### New Capabilities

- `worlds`: the planets a game can be played on, what is known of them and the class each is given.

### Modified Capabilities

None.

## Impact

Page: `docs/mockups/worlds.html`. Data: `data/worlds.json`, built by `tools/build_worlds.py`; `data/world_classes.json`.
