## Why

"this will require another research tree that will need various resource under our control in order to unlock research nodes, much like high frontiers spectral types" (owner, 2026-12-24).

## What Changes

- A second tree of 20 techs in four branches and five eras
- It is paid in field data, which comes from yards, claims, works and colonies
- From the second era a tech also asks for claims or works on kinds of ground

## Capabilities

### New Capabilities

- `space-research`: a research tree unlocked by holding kinds of ground in space.

### Modified Capabilities

None.

## Impact

Data: `data/space_techs.json`. The tree is drawn by `lib/tree.js`, which now draws any tree. Rules: `lacks` and `learn` in `lib/space.js`.
