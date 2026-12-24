# Exoplanet: rules for Claude

Exoplanet is a 4X strategy game in three.js on hexagons, a spiritual successor to Alpha Centauri, played on real
exoplanets by fourteen factions of one colony ship.

These rules are binding. **This file is the only copy**: `AGENTS.md` and `openspec/config.yaml` point here. Most rules are
adapted from the owner's other repositories (Fleet Command, Pale Blue Dot, Mining Mike, Crab Breeze).

## 1. Owner direction

Quotes are the owner's words, 2026-12-22.

- **The game**: "taking inspiration from Alpha Centauri, Exoplanet is a 4x strategy game thats a spiritual successor.
  Build in 3 JS with hexagons like Civ 5, it focuses on a group of different colonist faction."
- **What it is known for**: beautiful alien worlds, hard science fiction, ecology and archology, truly alien planets,
  events, a unique doctrine for each faction, units that belong to their faction, a modeled and
  pre-rendered UI that grounds the player in the world, and cutscenes of stock footage with our own renders.
- **The planets**: "pick from 87 known earth like exoplanets known to science, each with its unique size, star, planetary
  terrain from hycean, oceanic, dense cloudy, rainy, titan - methane lakes, europa ice planet with liquid oceans,
  miamatic landscape, eyeball planet".
- **The gate**: "Not a single game gets made until I've verified gameplay in and look in each and every mockup."
- **No MakeHuman**: "no make human is allowed". No MakeHuman, MPFB, scanned, bought or generated bodies, anywhere. People
  are sculpted by `tools/blender/build_leaders.py`.
- **Shores and seas**: "look at how vbrant and curvy civ 5 is, I expect explanet to have this kind of curved shore look
  and beautiful oceans". A coast is a curve, never a hex edge, and runs beach, lagoon, shelf, deep.
- **The palette**: "look at this color pallete, alpha centauri planet should look just like this game!" Proxima Cen b, the
  `temperate` class, is rose and crimson fungus, moss, brown rock, dark green forest and steel-teal water.
- **Units** (replaces the workshop): "each civ should have unique looking units with lots of unique ones for their civ, no
  need for unit workshop, I like the civ 5/civ 6 approach better". A roster per faction, every unit designed by hand. No
  part mixing, no unit designer. "Make units look really good. Rep resent various ages": three ages of make, Landing, Settlement
  and Mastery (`ages` in `data/units.json`), each plain to see on the model. Soldiers of the Line are "stronger each age" (`line_strength`).
- **Leaders**: "also see how unique their outfits are" (of Civ VI's), "the people portraits (3d) should be in an interior or
  beautiful landscape scenery, not a giant person standing on the game map". Each leader has a silhouette, face and outfit of
  their own and a scene that is theirs. No outfit is another's recolored.
- **Leaders have names**: "I dont know anyones name, hard to refer to them, put name underneath portrait". A leader's name is under
  their portrait wherever one is shown, and replies call them by it. Beards are even: "beard is uneven".
- **Leaders are live**: "These characters should be live in engine, rigged and animated", "We want full chars". A leader is a
  skinned figure, crown to boots, whose body and face move. "Watch out for geometry clipping": `tools/blender/leader_fit.py`
  measures it, and nothing goes more than 4 mm through a face, hand or foot. Look at hands and necks close up, before showing.
  "The eyes can be improved. They are small and beedy, we can make them more expressive", "Lips are messed up": eyes are
  expressive, not staring ("Suniva eyes too big"): the upper lid covers the top of the iris and has a dark fold above it. No
  "funny sausage lips": near the skin's own color, a thin shaded upper lip, a lower lip full only in its middle, and a line
  that runs on past both. Hold a face beside Civ V and VI leaders before showing it.
  "all these little features make the model concept art attractive": every face has a faint
  philtrum, faint folds beside the mouth, round nose wings with open nostrils and a lower lid with a rim and a roll, none so strong it reads as a scar.
  Each leader's mouth is their own, by character, never one shared half smile.
  Hair is one combed mass, never wires and never a pile of petals ("not all hair needs to be like driplets"): short and tied hair is
  `cap` in `leader_kit.py`, separate locks are for curls and long beards. No tint on bare skin ("I dont like spraty painted heads"). A head is longer than it is wide, with a brow, cheekbone
  and jaw that read. One strong light, a colored rim, a darker place behind. "You can see through seams where she should have skin": there is
  a body under every outfit, and `rig_leaders.py` measures holes and z-fighting on the finished model.
- **The future, not a storybook**: "more futuristic factions", sent with a council vote screen from Alpha Centauri. Leaders wear worn,
  engineered gear: suits, seals, plates, lit seams, instruments. No ruffs, robes, aprons, rope or leaves as clothes. Their places
  are built the same way. "Ilse has weird bones in her cheeks": one smooth plane from cheekbone to jaw.
- **Set 1, with new eyes** (the owner's pick of two sets: "Set 1 with new eyes"): "did you look at these leaders? make another batch so I can compare the two sets", of the reference council's portraits.
  Set 2 (`build_leaders_2.py`, `people/2/`) is adults at a grown face's true proportions, in plain dark clothes with one made thing near the face, under one
  strong light, kept to compare. Set 1 goes forward: its faces, gear and places, with set 2's eyes (`lidded` in `leader_kit.py`). "Their eye sockets have a kind of weird shape": lids wrap forward over the ball and the lower lid
  runs into the cheek, never a round bowl with a ball in it. "I don't like how make human looks": a face that reads as that kind of stock body is redone.
- **Faces are topology and classical form**: "super uncanny still", "It's all about topology in 3d face modeling show your topology", "michelangelo
  sculptures have the best reference", "Classical Renaissance era probably best". "the nose topology is not quite right". "do you see the difference?" (of a grid with holes beside a proper face). A face is quads in nested closed loops: round each eye, a mask round
  both and over the bridge, one over the nose and under the chin, the mouth's inside it, and the nose wings and nostrils
  (`tools/blender/face_mesh.py`), over a skull judged as bare clay under one side light before any paint or hair. The crown is laid out like the lid of a box, never
  rings closing on a point ("the head is more box than a dome", "in terms of topology not geometry"), on "human protions". Show the wireframe with a new face.
- **A face has life and character**: "you blanked the changes, so overall it looks worse", "make their face more full of life and characteer".
  Cleaning up a face never costs it its brows, lines, marks or expression. No face is the same on both sides, each wears an expression
  that is its owner's, and it keeps moving between gestures. "The green lady's mouth is too low": a mouth lies a third of the way from nose to chin, and the
  face check measures it. Compare old and new faces side by side, close up, before showing.
- **Expressions** (2026-12-24): "realistic smiles, not manic ones", "try differnt face shapes for different expressions". A smile goes out and back more than up and
  the eyes are in it. An expression is a mix of small shapes (`faces` in `data/leader_moves.json`), and each leader feels different things.
- **No overfitting**: "overfitting, means you made adjustments to fit the image, but they arent meaningful or needed adjustments to make the work
  beter as a whole". A reference is a guide to appeal, never a picture to trace. A change stays only if it holds from every angle, in motion and at
  portrait size. What makes one leader better goes to all seven, and the cast is judged together.
- **The interface is dark machined hardware**: "also take inspiration from that pre-rendered ui". Cast metal with inset glowing screens,
  heavy enough to be a machine. A faction differs in fittings, metal and light, never in wood, rope or gold ornament.
- **Movie mode**: "I need a movie mode on terrain map stuff so the shaders don't destroy my phone". A page with a world in it
  opens on a phone as a recording (`lib/movie.js`), with no 3D running until its player asks for it.
- **Orders** (2026-12-23): "need to plan first, then click again to confirm move, can plan multi turn moves, if plan, and player clicks
  end turn move at end of turn, if planned, can click to cancle at any time, units can also sleep, guard, auto explroe".
  "I cant cancle move mode, usuallty right click should do this": Escape or Cancel always steps back out of what is in hand (`back` in `play.js`), and so does right click where it gives no order.
  "its right click to move not left click", "once i click to move plan some units deselect that unit so I can click on other stuff without changing my ordered move": left click only picks, right click plans, a planned unit is put down, and right click on the same hex again goes now. "on mobile there would be  a button to go into move mode": on a touch screen a tap only picks, and the Move key makes the next tap the order.
  "not seeing when in move mode the highlight to multi turn moves": "I should also see current turn range/valid move locations": a unit in hand always shows its
  next move in blue, moves left or not, planned or not (`nextMove` in `core.js`). Later turns show only as the arrow with its turn numbers ("dont ned the purple crap"), and
  the arrow follows the pointer onto unexplored ground.
  "need arrow following path when planning move": a planned way is one arrow along its path (`arrow` in `core.js`), on both maps.
- **Research** (2026-12-24): "what happened to the cool research tree with icons? Like civ5 I want to see things I unlock with each research, amount of time it takes, and
  bonuses that come with it". `lib/tree.js` is the one tree, for the game and its mockup. A tech with no district gives everyone a bonus (`gives` in `data/techs.json`), and a test proves each one works.
- **The map's edge**: "north and southpole kinda got jank". Past the last hexes the world sinks into mist, never a cut edge.
- **The camera** (2026-12-23): "no rotating camera, zoom pitchs camera up if out, down slight if zoom in". On a map it never turns, and zoom alone sets its tilt.
- **Survey answers** (2026-12-23) are in `docs/design/survey-answers.md`: a win condition for each faction beside being the last one left,
  10 to 12 units each, a colonist or worker may share a hex with a soldier, online play planned from the start, about 250 turns.
- **Water**: "use proper water shader, reflection, refraction light glinting, sun sheen". Real views of the bed and the shore,
  never a painted sheet. "pattern on water, it shouldnt look like theres a pattern": waves come from turned, drifting noise, never straight wave trains.
- **New game** (2026-12-23): "wheres the portraits?", "faction should not dictate planet": every leader is seen on the start screen, any faction lands on
  any planet, and the picture behind is the planet picked. A key says what it does in one or two words ("automate", "Research"), and "ensure text fits".
- **Looking back** (2026-12-23): "toggle on strategic view ... its a 2d grid with icons on it", "a turn log so I can rewind in time", "undo or redo actions".
  "anything that involves randomness, or hidden info should not be allowed undo, but rewind is always fine".
  "every action for each players turn would need to be logged, otherwise a replay means nothing": a new kind of action goes through `act` and `apply` in
  `game.js`, and a test replays every turn from its actions. A replay opens in 3D ("it should be dfault show 3d"), with a key for the flat map and one for the solar system. Every playtest offered to watch has the player in space ("clear out recordings with no space component").
- **Borders** (2026-12-23): "can yuo also setup this kidn of border?", of Civ V's: one smooth, rounded line round a people's land with its color fading inward,
  never a frame on each hex. `borders` in `core.js` draws it on both maps.
- **Running it** (2026-12-24): "frame limit to 60 fps, hot reload, proper routing". `pace` in `core.js` holds a page at 60 pictures a second, 30 on a phone. Every
  screen of the game has an address (`place` and `visit` in `play.js`), so Back, a refresh and a link work: a new screen gets one. `lib/hot.js` takes new
  files between turns and keeps the game. "I need a banner telling me to update versions if I'm out of date": a built site shows one with Update and Later, and the menu shows its version. "fly io support": `tools/serve.mjs` serves it, on Fly.io and at home (`docs/deploy.md`). "I said to deploy on every commit": every commit goes live on Fly.io and on Pages alike, since two versions on one server "would cause a desync".
- **The menu** (2026-12-24): "we need proper game menu with: Continue, New Game, Multiplayer, Load, Options", "vertical menu": one column at every size. `lib/menu.js`. The game opens on it. Leaving a game keeps it
  under Load. A screen that does nothing yet says so.
- **Bigger, wilder, and off the planet** (2026-12-24): "more like civ 5: bigger maps, barbarians, city states", "with like up 8-12 players", "with a dash of high frontier: build and
  launch space ship parts in to low orbit, assemble a ship, and launch it to mine/exploit solar system. build a map with rails". A second research tree asks for ground held in space, and
  "hero" people come to wonders and space colonies and boost what is near. `wild.js`, `space.js`, `folk.js`, `starmap.js`. The rail map takes its shape from the owner's reference, never its art or text. "space should be a 3d map, showing space craft and such", "planets should be 3d": `lib/sky3d.js` is that place, with the flat drawing behind a key. A ship is a stack of cards, "reactor, radiator, thruster, refinery, exploration module, and crew (special crews also have mass and comopnent like abilities)",
  and space has "hazard spaces, radiation, lagrange points (nodes where you can park stations/space colonies there)".
  "Every asteroid, planet, moon will have a map where you can lay a foundation for a city. Any other npc can go there and contest": hexes of another body carry its mark (`on`) in the one game, so a rule for the ground works on every ground.
  "We know nothing about actual terrain until we get a good scan. Scan quality or prospecting is based on quality of equipment", "different scan things have different requirements", "size of the site
  determines how likely it is to find water or resources", "size also determines landing difficulty", "which not all ships can do depending on thrust" (`prospect`, `landing` in `data/space.json`).
  Turning is free at a Lagrange point, "homan transfer which is either 2 burns or wait until next turn". A site reads "4S", size then kind, with drops for the least a scanner needs. The space camera
  looks nearly straight down ("it makes it unreadable"), the stack has View ship, and the turn is ended from the space map too. Ships are joined up, in their people's color, and badges from afar.
  "why would you zoom when rotating stuff": turning a thing never changes its size. "why is there only 1 player in space": every people flies. "need lots of" asteroids in the belt, and comets past the giants.
  A Probe, a Survey laser and a Buggy explore and are weapons, and a ship needs one aboard to use its refinery or settle.
- **Fourteen factions, a longer tree** (2026-12-24): "make a a dozen playthroughs, add another 7 factions and then playtest those, double length of tech tree". The game stays about 250 turns.
  The new leaders are `masked`, faces covered, until each is sculpted (Teodora Quill and Marek Ondura are): show a leader through `UI.face`. A change to the rules is judged by whole games, through the page (`tools/playtest/whole.mjs`) and by the computer alone (`balance.mjs`).
- **Liquids**: "different colored waters for different liquid types". Each class names its liquid and gives it its own
  colors in `data/world_classes.json`.

Reference screenshots the owner sends are for looking at. Never commit or publish them. Take the shape of how another game
works, never its text, names, art or numbers.

## 2. The gate: mockups, then the game

| Stage | Means | What may follow |
|---|---|---|
| **Drafted** | The page exists and is published | Revisions |
| **Look and play approved** | The owner approves the design | The page is finished and its OpenSpec change completed |
| **Approved for the game** | The owner approves building it | Game code, once **every** mockup is at this stage |

- An approval counts only from the tracker's database or the owner's own words. Record it in `docs/design/approvals.md`.
- No `src/`, no game code and no game dependency exists before the gate opens. Mockup code is thrown away or ported on
  purpose, never quietly promoted.
- `docs/mockups/lib/review.js` is the one list of mockups, roadmap and assets. `mockup-work.md` is written from it.
- The game stays in step with its mockups once it exists: a change to one goes to the other in the same branch.

## 3. Asset review

Nothing reaches the game unseen.
1. Everything made for a mockup lives under `docs/mockups/`. It is a draft.
2. Each asset, or family of assets, has a row in the register (`review.js`, the tracker's Assets tab): picture, what made
   it, license.
3. Before it goes to the owner Claude looks at it large, from several sides, in the light of the game, at desktop and phone
   size, and checks its budget and license.
4. The owner approves it or asks for a redo in the tracker.
5. Only then is it copied to `assets/`, with its source and license in `assets/SOURCES.md`. A changed asset goes round again.

Footage follows the same path, with its source page and rights recorded per clip.

## 4. Spec-driven work

`openspec/specs/` is what is true today and proven by a test. `openspec/changes/<name>/` is what is designed and not
built. Write the plan first. `openspec validate --all` passes before a push. One change per capability.

## 5. Asking the owner

- Questions go in the survey (`docs/mockups/survey.html`), never as a list in chat: options, a recommendation first, a
  picture where there is something to see. A blank answer is "recommendation accepted", never the owner's words.
- Every published page is committed as HTML, links to the tracker, and has a row in `docs/artifacts/README.md`.
- Every reply ends with links to the pages published or changed since the owner's last message.
- One pull request at a time. No scheduled check-ins on it.

## 6. Mockup pages

- Plain HTML and three.js 0.147, sharing `docs/mockups/lib/`. The rules in `lib/core.js` are the one implementation of
  each rule, tested in `tests/`, and what a panel shows is what they compute.
- One 3D view on a page at a time. Nothing spins on its own, but for the sky of the space map ("planets and stuff should be rotating", 2026-12-24): worlds turn, the belt orbits, the star burns and blows its wind. The camera moves only when the player moves it.
- Controls never cover the view: panels fold, and start folded on a phone. Touch targets are 44 px.
- Explanations go behind the "i" key, never on the screen.
- Shoot every changed page at 1920x1080, 844x390 and 390x844, and look at the pictures before showing the owner.

## 7. Look

- **Truly alien, by class.** Each class keeps its own palette, light, liquid and growth.
- **No obvious primitives.** A shape is one form fitted to what it sits on. Every model has a surface texture. A plant or
  creature part is a closed volume, never a flat sheet. No z-fighting.
- **The UI is the ship's own hardware**, modeled and rendered in Blender. A stretched piece shows no seam.
- **A faction is an idea people chose on the voyage**, never a nation, a look or a body. Its culture is the owner's to set.
- Scatter comes from the seeded generator in `core.js` or an integer hash, never `fract(sin(x))`.
- Never use the typeface Pixelify Sans.

## 8. Writing

- No em or en dashes anywhere. Use a colon, commas, a period, or a plain hyphen for a range.
- Text the player reads is short, plain and in American spelling. No riddles and no over-describing.
- Say what is measured and what is invented. A planet's size and star are measured, its ground is ours.
- Numbers carry units, in the key when they are data (`mass_t`, `power_kw`).

## 9. Code

- One implementation of every rule. Search before writing a second.
- Tuning lives in `data/`, never inline. `tools/build_data.mjs` inlines it for the pages: run it after every data change, and `tools/build_packs.py` after a unit picture or a skin changes.
- The same seed and the same orders give the same game. Fork the generator per subsystem.
- A bug fix brings its test.

## 10. Before a push

`tools/check.sh` runs the tests, the data check, OpenSpec, the dash check and the list check. Then look at the shots of
every changed page. Say plainly what was not checked. A cloud session renders in software, so it can judge how things look
and never how fast they run.

## 11. Skills

Copied from the owner's repositories; sources and revisions are in `.claude/skills/PROVENANCE.md`, with what differs here.
**Where a skill and this file disagree, this file wins.** This repository is public: copy nothing into it from a private one.

| For | Skills |
|---|---|
| Planning | `openspec-*`, `/opsx:*`, `html-survey`, `mockup-tracker` |
| Mockups and UI | `threejs-mockups`, `game-ui-frontend`, `ui-ux-pro-max`, `thumbnails`, `blender-ui-panels`, `panel-textures` |
| Units, vehicles, ships | `blender-hard-surface`, `combined-lowpoly-vehicle`, `lowpoly-car-surface-shell`, `ship-detailing`, `procedural-geometry` |
| People and creatures | `blender-humanoid-characters` (its pipeline only, never its bodies) |
| Surfaces and worlds | `material-maker`, `material-maker-headless`, `light-baking`, `painted-bake`, `planet-shaders` |
| Code | `clean-code`, `deterministic-simulation`, `testing-practices`, `perf-measure` |
| Sound and film | `music-authoring`, `sound-effects`, `obs-record` |
