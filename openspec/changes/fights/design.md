## Context

Mockup M13. Page: `docs/mockups/fight.html`. Drawing: `lib/fight3d.js`. Rules: `lib/core.js`. Weapons and timing: `data/combat.json`.

## Decisions

- **Two taps**, as for a move: the first shows the forecast, the second attacks. An enemy out of reach is walked up to first, by the same order.
- **The rule decides, the picture follows.** `EXO.clash` settles both losses before anything is drawn. `EXO.shares` splits each loss over the
  volleys that are seen to land, so the health bars end exactly where the rule says. Skipping gives the same result as watching.
- **The last blow comes last.** The side that wins fires the final volley. A unit that destroys its target keeps at least 1 health.
- **Every armed unit has a weapon of its own making**, in one table. Eleven ways of striking cover all of them, and color, size and rhythm
  come from the table.
- **People fall one by one.** A squad has as many figures standing as its health allows. There is no blood.
- **Machines soot, smoke and burn.** Living Understory machines burst into spores and splinters instead of fire.
- **Air decides what a blast looks like.** With almost no air nothing burns and smoke does not rise: dust flies out and drops.
- **The camera stays where the player left it.** Close up is a key the player presses. It goes in for each fight and comes back after.
- **Drawing is seeded** from the map and the fight's number, so Again plays the same fight.

## Open questions

| Id | Question | Built this way for now |
|---|---|---|
| G11 | How a fight is watched | On the map, with a Close up key |
