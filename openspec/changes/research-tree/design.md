## Context

Mockup M6. Page: `docs/mockups/research.html`. Data: `data/techs.json`. Rules: `lib/core.js`.

## Decisions

- **Branches**: Life, Matter, Energy, Mind and Deep Past. Most late techs need two.
- **Cost**: `tech_cost_by_era` in `data/game.json`, from 25 science in the first era to 9000 in the last, set by whole games the computer played.
- **A goal** queues everything it needs, cheapest era first.
- **Every tech opens something**: a part, a district or an ending.
- **Endings**: one late tech is the key to each faction's own ending.
- **Deep Past** will need a ruin and a Dig in the game. The mockup leaves it open.

## Open questions

| Id | Question | Built this way for now |
|---|---|---|
| G7 | Length of a game | About 250 turns, 15 to 20 to an era |
| G1 | What "archology" means | Deep Past is a branch of its own |
