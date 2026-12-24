## Context

The mockups M4 to M8 and M11. A draft for the owner to change: names, beliefs and culture are the owner's to set.

## Decisions

- **Each people is an idea from the voyage**, from a place or a job on the ship. The Loft lived in the weightless spine. The Wakened are the last out of cold sleep. The Remade changed their bodies. Free Carriers moved the ship's goods. The Outbound want the next ship. The Attendants are the machines that ran it. The Sixth Deck was sealed in during a fire.
- **Told apart by what they are made of**: fabric and gas; berths and frost; ivory shell over rose plate; cargo boxes; tank skin and gantry orange; plain white cabinets with one eye; cut and welded doors.
- **One rule each that nobody else has**, written in `rules` in `data/factions.json`, so a rule is data and the game reads it in one place.
- **Faces covered.** Sculpting a leader is its own long piece of work, done to the owner's notes on faces. `tools/blender/build_masks.py` draws each in their own gear with the face hidden, and nothing pretends to be finished.
- **The tree is longer, the game is not.** 14 eras cost more science each, so a game still ends by about turn 250. Every new tech gives a bonus or opens something, and a test proves each one works.
- **New gear, the same numbers.** The owner chose this (survey G10). The playtests show first soldiers still being built at turn 170, so the survey asks again now that the tree is longer.

## Open questions

| Id | Question | Built this way for now |
|---|---|---|
| N1 | Are the seven new peoples right | As drawn |
| N2 | Should their leaders be sculpted next | Faces covered |
| N3 | Should a new age make Line soldiers stronger | No |
