## ADDED Requirements

### Requirement: Each faction has its own units

Every unit SHALL belong to exactly one faction and SHALL have a model no other unit uses.

#### Scenario: The same tech in two factions

- **WHEN** two factions finish the same tech
- **THEN** each opens its own unit, with its own look and rule

### Requirement: The planet changes a unit

A unit's moves, reach and attack SHALL be worked out from the planet it stands on.

#### Scenario: A heavier planet

- **WHEN** a ground unit is taken to a planet over 1.4 g
- **THEN** it loses a move and keeps at least one

#### Scenario: No air

- **WHEN** a flying unit is taken to a world without air
- **THEN** it cannot be fielded there
