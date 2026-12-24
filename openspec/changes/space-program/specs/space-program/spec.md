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
