## Context

Mockup M11. Page: `docs/mockups/play.html`. Rules: `lib/game.js`. Tuning: `data/game.json`.

## Decisions

- **One game, two readers.** `lib/game.js` holds the whole game and never draws. The page plays what it reports. The tests run whole
  games between computer factions with the same file.
- **Computer factions follow the player's rules.** They see only what their units see, pay the same costs and wait for the same techs.
  A war ends sooner once two cities have changed hands. The three levels change what their cities make and how soon they fight, and the page says so.
- **Cities are held by units**, as in Alpha Centauri. A city with nobody in it is taken by whoever walks in. Standing in a city gives
  cover and heals.
- **A city builds one thing at a time** from what its industry saves up. Energy can finish it early, or buy research. A city can be left to choose for itself.
- **People work.** Each person adds a little industry, science and energy, so a new city is never idle.
- **Sealed Hulls lets land units cross liquid**, so island worlds are playable. They cross on a float. After that, computer factions scout again.
- **Endings** (owner, F2): the last people standing, for everyone, and one ending for each faction alone. Each begins with a tech and asks for
  something that faction is about: peace held, land left wild, a tether built, a watch kept, ruins read, ports, people. Whoever is near theirs is
  announced to all they have met, so it can be stopped. On turn 250 the best score wins, so that a game ends.
- **One key goes to whatever waits** (owner, G9): research, then an idle city, then a unit with no orders, then End turn. Each unit can pass.
- **Builders and Envoys are left out**, since roads, walls and trade routes are not drawn. A unit's special rule is shown only when
  the game plays it.
- **The camera** never turns. Its tilt follows the zoom: from above when far, a little lower when close.
- **Saved after every turn** in the player's own browser. The map is grown again from its seed.
- **Undo is a stack of saved texts** within one turn (owner, 2026-12-23). `lasting` in `game.js` compares what a people see before and after an order.
  Ground that was known but out of sight counts as new, since seeing it again says who is or is not there.
- **The log is one short record a turn** beside the save: the units and cities that changed, what was known and seen, news, five numbers. It
  lives in IndexedDB, since a big map's log passes what localStorage holds. It looks back and does not play on from there.
- **The flat map** (`lib/flat.js`) is a 2D canvas over the 3D one with the same camera, taps and labels. The log is drawn with it too.

## Not in it yet

Leaders in person, sound, events and hazards, treaties beyond war and peace, the council, Acts, a research branch for each faction, roads and trade routes.

## Risks

- A long game has many models on screen. It could not be timed here: a cloud session draws in software.
- Balance is tuned on games between computer factions, not on people playing.

## After the second playtests

- Every ending gives notice: it lasts some turns, or, for the tether, its building is announced.
- A planet whose largest island is under `start.island_hexes` lands everyone with Sealed Hulls, so nobody is shut in.
- A player's explorers go to ruins they know of, and round cities at peace.
- A people far stronger than its enemy does not ask for peace until the war is long or it has taken enough.
