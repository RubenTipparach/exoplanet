## Context

Mockup M11, `docs/mockups/play.html`. A draft for the owner to play. Every number is a first guess in `data/`.

## Decisions

- **Raiders and free cities are players** in the same list, marked `wild`, so every rule of moving, fighting and seeing holds for them. They never win, never make offers and are left out of scores.
- **Raiders use machines they took**: the models of the factions' own early units. They have none of their own yet.
- **A raid robs, it does not conquer.** A city with nobody on guard loses energy. It is never lost to raiders.
- **Standing with a free city** runs 0 to 100 and fades. Gifts and doing what it asks raise it. A friend gets its gift each turn and the best friend, its ally, gets twice as much. War stops it.
- **Computer factions rarely attack free cities**, so that they last into the late game.
- **Second colonies are not new factions.** They share a doctrine, units and an ending, and have an emblem in place of a portrait. With fourteen factions (`seven-more`) a game of twelve no longer needs one.
- **The log lives in IndexedDB.** On a large map it outgrew localStorage.
