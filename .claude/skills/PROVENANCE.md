# Where the skills came from

Copied 2026-12-22 from the owner's repositories under `RubenTipparach/`. The text is the source's, unchanged but for
one note in `blender-humanoid-characters`, so a later
copy can be compared. It names other games and engines: read it for the method, and follow `CLAUDE.md` where they differ.

| Skill | Source | Revision |
|---|---|---|
| `openspec-*`, `../commands/opsx/*`, `html-survey`, `mockup-tracker`, `threejs-mockups`, `clean-code`, `testing-practices`, `game-ui-frontend`, `ui-ux-pro-max`, `blender-hard-surface`, `blender-ui-panels`, `panel-textures`, `light-baking`, `material-maker`, `material-maker-headless`, `ship-detailing`, `planet-shaders`, `music-authoring`, `sound-effects`, `obs-record`, `painted-bake` | fleet-command | `a4a02f63` |
| `blender-humanoid-characters`, `perf-measure`, `combined-lowpoly-vehicle`, `lowpoly-car-surface-shell`, `deterministic-simulation` | crab-breeze | `96c1a23` |
| `procedural-geometry`, `thumbnails` | falchion | `5d128af` |

`game-ui-frontend` (OpenAI) and `ui-ux-pro-max` (NextLevelBuilder) are MIT licensed, with their licenses beside them.
`openspec-*` and `opsx/*` belong to the OpenSpec CLI 1.14.0.

This repository is public, so skills are copied only from public repositories. Mining Mike's `organic-creature` and Pale Blue
Dot's `animation` are in private ones and wait for the owner's word.

## What differs in Exoplanet

- **`blender-humanoid-characters`: no MakeHuman and no MPFB** (owner, 2026-12-22: "no make human is allowed"). Skip every
  step that starts from such a body. What holds: one table is the source, the build is repeatable, a budget fails the
  build, and a render is looked at. Bodies, heads, hair and clothes come from `tools/blender/sculpt.py`.
- **`clean-code`, `testing-practices`**: written for Godot. Here the rules are plain JavaScript, tested with `node --test`.
- **`html-survey` and Mining Mike** (owner, 2026-12-24: "can you pull in survey skills from mining mike?"): checked, and it is the
  same skill from the same public source, Crab Breeze, with the same `template.html`. Nothing was copied.
- **`html-survey`, `mockup-tracker`**: the pages are `docs/mockups/survey.html` and `tracker.html`, on `lib/store.js`.
  Answers are in the collections `answers` and `reviews`.
- **`blender-ui-panels`, `panel-textures`**: the look here is glazed bone ceramic, titanium screws and smoked glass
  (`tools/blender/build_ui_kit.py`).
- **`threejs-mockups`**: three.js 0.147 from a CDN, shared code in `docs/mockups/lib/`.

Tools copied: `tools/mockups/dom_fit.mjs` and `shrink_png.py` (fleet-command `a4a02f63`). `tools/mockups/shoot.mjs` is after
fleet-command's.
