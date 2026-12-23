## Why

"build me a game, with AI so I can play" and "build github io pipeline deply" (owner, 2026-12-23). The mockups each show one part. Nothing
yet lets the owner land, build, research, meet rivals and win or lose.

"no rotating camera, zoom pitchs camera up if out, down slight if zoom in" (owner, 2026-12-23).

## What Changes

- M11 becomes a whole game on one page: one to three computer factions, any of the 87 planets, from landing to an ending
- The rules of a whole game in one file with no drawing in it, played start to finish by the tests
- Computer factions that found cities, build, research, explore, make war and peace by the same rules as the player
- The camera never turns, on any map. Zoom alone sets its tilt
- A pipeline puts the game on GitHub Pages
- It lives with the mockups, on their shared libraries. There is still no `src/`: the gate in CLAUDE.md, section 2, stands for the
  finished game, and this playable page is how the owner checks the play.

## Capabilities

### New Capabilities

- `full-turn`: a game from landing to an ending, against computer factions.

### Modified Capabilities

None. Cities, moves, fights and research keep the rules the other changes describe.

## Impact

Page: `docs/mockups/play.html`. Rules: `lib/game.js`, with small additions to `lib/core.js`. Data: `data/game.json`. Camera:
`lib/world3d.js`. Pipeline: `.github/workflows/pages.yml`, `tools/build_site.mjs`.
