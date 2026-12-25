# Survey answers

Read from the survey page's database on 2026-12-23. Words in quotes are the owner's. "Accepted" means the owner pressed the recommended option. G1, G2 and G3 were left blank: recommendation accepted, not the owner's words.

| | Question | Answer | What follows |
|---|---|---|---|
| G4 | Sharing a hex | One unit to a hex. "workers or colonist can share with military" | In the game: a colony unit may share with one soldier or scout |
| U1 | Units for each faction | Ten to twelve | Plan `unit-rosters`: two to four more for each |
| G5 | Who you play first | Online from the start. "we should setup a fly io match maker service" | Plan `online-play` |
| G6 | Does the planet answer | Yes, each class in its own way (accepted) | M10, Events and hazards |
| G7 | Length | About 250 turns (accepted) | `last_turn` in `data/game.json` |
| G8 | Guard | Holds its ground with cover (accepted) | In the game |
| G9 | End turn with units waiting | Go to each waiting unit first. "each unit will ahve a button to pass, civ v likes to zoom you around to see all units. Slept units are auto passed, sleep works the same as guard. but sleep is more general for all units" | In the game: Pass, and one round key that goes to whatever waits |
| G10, N3 | A new age for the Line unit | "Stronger each age" (2026-12-24, in the chat). Before that: new gear, same numbers | In the game: 1.4 times in Settlement, twice in Mastery (`line_strength` in `data/units.json`) |
| G11 | Watching a fight | "On map, Close up key" | In the game |
| L1 | Alpha Centauri palette | Only the temperate class (accepted) | As drawn |
| L2 | Hardware by faction | Seven sets (accepted) | As drawn |
| L3 | New leaders | Keep this style (accepted) | The leaders' own branch |
| L5 | Places on the game screen | As drawn (accepted) | In the game |
| F1 | Names and beliefs | A base to edit (accepted) | As drawn |
| F2 | How far factions differ | Their own research and win condition. "shared win condition for everyone is to elminate other factions, but each faction has its own unique win conditrion also" | In the game: `endings` in `data/game.json`. Own research is still to design |
| F3 | Who writes the culture | Claude drafts, the owner corrects (accepted) | To write |
| T1 | Language | TypeScript, rules apart from graphics (accepted) | For the finished game |
| T2 | Where it runs | Desktop browsers first, phones as well (accepted) | As drawn |
| C1 | Footage | Public domain only (accepted) | M9 |
| C2 | Where cutscenes play | "each era would be cool too" | M9 |
| P1 | Holding cities back | "Build all three" (2026-12-23): a city works only as many districts as it has people | In the game: `hands_per_district` |
| P3 | Taking a capital | "Build all three": several attackers round a city lower its cover | In the game: `siege_cover_lost` |
| P4 | Cities on ocean planets | "Build all three": on shallow water too, with Sealed Hulls | In the game |
| P5 | Halden's fast start | "Free Works for everyone" (2026-12-23), for the first city only | In the game: `start.free_district` |
| B1 | Who the other five players are | In the owner's words, not on the page (2026-12-24): "add another 7 factions" | In the game: fourteen factions, `seven-more` |
| B2 | Can ships fight in space | In the owner's words, not on the page (2026-12-24): "Space ships have 3 different types of exploration equipment that can be used as weapons, probe/missiles, lasers, and buggys (troops)" | In the game: `arms` in `data/space.json` |

An answer here is a design choice. It is not an approval of a mockup: see `approvals.md`.
