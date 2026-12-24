## ADDED Requirements

### Requirement: A trip costs what the ship weighs

The fuel for a trip SHALL come from the number of burns, the dry mass and the exhaust speed.

#### Scenario: A heavier ship

- **WHEN** the same trip is planned with more mass aboard
- **THEN** it takes more fuel

### Requirement: Parts start on the ground or at a works

A plain part SHALL be built in a city with a Launch yard and lifted for energy, and an exotic part SHALL be made only at a works on its own kind of ground.

#### Scenario: No Launch yard

- **WHEN** a player without one tries to lift a part
- **THEN** nothing is spent and the reason is shown

### Requirement: A claim comes before a works

A site SHALL be surveyed and claimed before a works is unpacked on it, and SHALL belong to one people.

#### Scenario: Unclaimed ground

- **WHEN** a ship with a works kit stands on a site nobody holds
- **THEN** it is asked to claim it first

### Requirement: Three tools explore and fight

A ship SHALL explore with a Probe, a Survey laser or a Buggy, and SHALL be able to use each against a people it is at war with, at the odds shown first.

#### Scenario: Each its own way

- **WHEN** a ship attacks
- **THEN** a Probe is spent, a laser fires once a turn and draws fire from a laser on its target, and a Buggy boards or lands

#### Scenario: Peace

- **WHEN** the target's people are not at war with the ship's
- **THEN** no tool can be used on them

### Requirement: A refinery needs an exploration module

A ship SHALL make fuel, build a works or found a city only with a Probe, a Survey laser or a Buggy aboard.

#### Scenario: Refinery alone

- **WHEN** a ship with a Refinery and no exploration module stands on ground it claimed
- **THEN** it can build nothing, and the reason is shown

### Requirement: The system map is a 3D scene

The system map SHALL show the star, every world, the rails, each works, city and ship as models in one 3D scene, seen by a camera that never turns. A Flat key SHALL show the same map as a flat drawing.

#### Scenario: A ship flies

- **WHEN** a ship has moved since the map was last looked at
- **THEN** its model flies along the rails between the two places, with its engine lit

#### Scenario: The same place on both maps

- **WHEN** the player right clicks a site on the 3D map
- **THEN** the ship in hand is planned to that site, as it is on the flat map

### Requirement: A ship is a stack that must balance

A ship SHALL be shown as one card for each part and each person of note aboard, with its mass. A thruster that needs power SHALL burn only with a reactor that gives it, and heat no radiator takes away SHALL cost a burn a turn each.

#### Scenario: No reactor

- **WHEN** a thruster that needs power is aboard without enough of it
- **THEN** the ship cannot fly, and the card says what is missing

#### Scenario: A crew aboard

- **WHEN** a faction's crew is part of the stack
- **THEN** its mass counts, and its own bonus works on that ship

### Requirement: Debris is shown before it is crossed

A stop with debris SHALL knock a part off a passing ship at the chance shown with the plan, less with a shield, and a crossing SHALL not be undone.

#### Scenario: Thrifty

- **WHEN** there is a way round the debris and the ship flies thrifty
- **THEN** the plan goes round

### Requirement: Stations stand at Lagrange points

A ship with a Station frame SHALL open a station at a Lagrange point nobody holds. A station SHALL send things home each turn, more with people in it, and SHALL refuel and refit its people's ships.

#### Scenario: A point is taken

- **WHEN** a ship with a Station frame comes to a point where a station stands
- **THEN** it cannot open another, and the reason is shown
