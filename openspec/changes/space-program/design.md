## Context

Mockup M11, `docs/mockups/play.html`. A draft for the owner to play. Every number is a first guess in `data/`.

## Decisions

- **The map is a graph.** Coasting between transfer points is free up to a number a turn. A burn costs fuel. The way that costs least fuel is found, or the one that takes fewest turns, as the player picks.
- **One system for each planet**, grown from its seed. The planet's orbit, size and star are measured. Every other body is invented, and the page says so.
- **Mass matters.** Fuel for a trip comes from the rocket equation with the ship's dry mass and its engine's exhaust speed, so a better engine or a lighter ship goes farther.
- **Orders work as on the ground**: right click plans, right click again goes now, End turn flies the rest, and a touch screen has a Move key.
- **Exotic parts are the ladder outward.** Ground of a kind makes one kind of part, and those parts reach the next ground.
- **A survey is a die the player cannot see**, seeded, so it blocks Undo. Flying and fitting can be undone.
- **Computer factions fly one ship at a time** to the nearest ground worth having, by the same rules.
- **What is drawn is ours**: the map's marks, colors and names were made here. Only the shape of the idea comes from the owner's reference.
- **The three tools are weapons.** A Probe reaches far, hits hard and is spent. A Survey laser is weaker and reaches less, but fires every turn, shoots down probes and answers a shot. It cannot see through air. A Buggy boards a ship or lands on a ground. The chance on the key is the chance used, and no fight can be undone.
- **Refinery and exploration module**: "Spaceships can carry refineries but need an exploration module in order to isru and build factories+colonies" (owner, 2026-12-24).
- **The system is a 3D place.** "space should be a 3d map, showing space craft and such" (owner, 2026-12-24). The star, worlds, belt and rails are one scene, ships are the models the shipyard shows, and a works, a city and the home dock stand where they are. Ships fly along the rails they took, whoever they belong to. The flat drawing stays behind a Flat key, as on the ground.
- **Marks stay readable.** Site badges, names and turn numbers are drawn over the scene at a fixed size, and a ship never shrinks below a size a thumb can hit, so sizes are not to scale.
- **The camera is the ground's**: it never turns, and zoom alone sets its tilt. The scene is drawn only when something moved, so a phone rests.
- **A ship is a stack of cards.** "stack: cards consisting of various compomentts like reactor, radiator, thruster, refinery, exploration module, and crew" (owner, 2026-12-24). Every part is one card with its picture, mass and what it does. A methane thruster burns alone. Later thrusters need power from a reactor, a reactor makes heat, and each heat no radiator takes away costs a burn a turn. A thruster without its power does not burn at all, and the card says so.
- **Crews are parts with mass.** "special crews also have mass and comopnent like abilities" (owner, 2026-12-24). Each faction has one crew of its own, built and launched as a crew cabin, and a pioneer posted to a ship is one more card. Both add to the same numbers as parts do. The fourteen crews in `data/space.json` are drafts, since a faction's culture is the owner's.
- **Debris is a risk the player chooses.** A few burns, and the ones by a giant, cross broken rock. The chance is shown before the order, a shield lowers it, Thrifty goes round it, and Fast goes through. The draw is seeded, so a crossing blocks Undo.
- **Radiation stays certain**: a number at the stop and a shield at least as strong, never a roll.
- **Lagrange points hold stations.** The home world, the dry world and the giant have two each, 60 degrees ahead and behind. A Station frame opens one, a Crew module puts people in it. A station sends things home, refuels ships for more energy, and lets a ship refit far from home. It can be shot down, and it cannot be boarded.
- **New stops go at the end of the list**, so the stops before them keep their numbers and an old save still opens.
