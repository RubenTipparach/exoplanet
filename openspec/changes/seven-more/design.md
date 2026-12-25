## Context

The mockups M4 to M8 and M11. A draft for the owner to change: names, beliefs and culture are the owner's to set.

## Decisions

- **Each people is an idea from the voyage**, from a place or a job on the ship. The Loft lived in the weightless spine. The Wakened are the last out of cold sleep. The Remade changed their bodies. Free Carriers moved the ship's goods. The Outbound want the next ship. The Attendants are the machines that ran it. The Sixth Deck was sealed in during a fire.
- **Told apart by what they are made of**: fabric and gas; berths and frost; ivory shell over rose plate; cargo boxes; tank skin and gantry orange; plain white cabinets with one eye; cut and welded doors.
- **One rule each that nobody else has**, written in `rules` in `data/factions.json`, so a rule is data and the game reads it in one place.
- **Faces covered.** Sculpting a leader is its own long piece of work, done to the owner's notes on faces. `tools/blender/build_masks.py` draws each in their own gear with the face hidden, and nothing pretends to be finished.
- **The tree is longer, the game is not.** 14 eras cost more science each, so a game still ends by about turn 250. Every new tech gives a bonus or opens something, and a test proves each one works.
- **Stronger each age.** The owner first chose new gear with the same numbers (survey G10). The playtests showed first soldiers still being built at turn 170, so it was asked again, and the owner chose "Stronger each age" (2026-12-24): 1.4 times in Settlement, twice in Mastery.

## Open questions

| Id | Question | Built this way for now |
|---|---|---|
| N1 | Are the seven new peoples right | As drawn |
| N2 | Should their leaders be sculpted next | Faces covered |

## What the playthroughs showed (2026-12-24)

Whole games through the page, the computer playtester on Even unless said.

| Before: twelve games, seven factions | Result |
|---|---|
| Charter, Watch, Archive, Understory (Calm) | Last city fell at turns 187, 183, 80 and 121 |
| Understory, Halden twice, Quorum, Archive, Watch (Fierce) | A rival's ending at turns 154, 114, 143, 179, 147 and 128 |
| Tidewrights | Won on score at turn 250 |
| Charter, medium map | Stopped by the 30 minute limit at turn 78, with 6 cities |

| After: the new seven | Result |
|---|---|
| Teodora, Marek | Last city fell at turns 129 and 160 |
| Bastian, Halima | The Remade's ending at turns 149 and 144 |
| Liriope | The Carriers' ending at turn 162 |
| Domenico, Eleven | The Sixth Deck's ending at turns 134 and 144 |

Found and fixed:
- Late turns took 20 to 100 seconds in the playtester's browser: every machine was built again when the ground changed, and a view sent to the
  edge of the map never came to rest.
- A city on a full island offered soldiers it had nowhere to put, so the round key asked for ever (Teodora, turn 78).
- Rivals all declared war on whoever was already losing.
- Endings came too early for a 250 turn game: late techs cost more, the Remade need 36 open Habitats, not 24, and the Carriers 7000 energy, not
  4000. The seven games above were played before those last two numbers.

With stronger soldiers, the computer played 24 small games alone: they ended between turns 102 and 250, half by turn 165, and twelve of the fourteen peoples won at least once.

The recordings on the start screen are later games. In those the playtester runs a space program of its own.
