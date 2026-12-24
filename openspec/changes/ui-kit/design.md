## Context

Mockup M8. Page: `docs/mockups/ui-kit.html`. Pieces: `docs/mockups/ui/`, made by `tools/blender/build_ui_kit.py`.

## Decisions

- **Dark machined hardware** (owner, 2026-12-22: "also take inspiration from that pre-rendered ui", of Alpha Centauri's council screen). We take how it is built: thick cast metal, stepped edges, bolts, a dark screen set deep, text that glows. Its art, text, names and numbers are not used.
- **One family, seven makers.** Every skin is worn cast metal round a screen. A faction shows in its corner, its fittings, the tint of its metal and the color of its light: Charter a disc with a lit ring, Understory glass growth pods, Halden hex bolts, Watch a red lamp, Archive core sockets, Tidewrights pipe clamps, Quorum a lit seam. The ship's plain kit serves screens that belong to nobody.
- **The console** (`deck`): one slab across the bottom of the game screen that the unit panel, the faction's keys and the map dial are set into. Not on a phone, where the map needs the room.
- **The council**: every leader at once, each with name, emblem, votes and how they voted, a motion in the middle and the count. The count is one rule, `EXO.council`, tested. Votes and motions are drafts.
- **Emblems**: one flat mark a faction, drawn from its idea, readable at 16 px, in the shared icon set.
- **The game screen**: the map keeps the middle. Yields on top, research under your leader, the unit bottom left, the map dial and End turn bottom right, leaders you have met on the right.
- **Frames stretch** by nine slices. Detail stays in the fixed corners, so no line shows. The round pieces are used whole.
- **Icons**: one picture for one subject everywhere, solid, readable at 16 px.
- **Type**: B612, drawn for aircraft cockpits, and Saira Extra Condensed for titles.
- **Touch targets** are at least 44 px. Panels fold on a phone.

## Open questions

| Id | Question | Built this way for now |
|---|---|---|
| L2 | A skin for each faction | Fourteen skins |
| L5 | Where things sit on the game screen | As drawn |
