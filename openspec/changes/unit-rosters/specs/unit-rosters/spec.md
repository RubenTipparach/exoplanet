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

### Requirement: A unit shows its age

Every unit SHALL be made in the age that holds the era of the tech that opens it, and every faction SHALL have units of all three ages.

#### Scenario: A unit from the first turn

- **WHEN** a unit needs no tech, or a tech of era 0 or 1
- **THEN** it is made in the Landing age

#### Scenario: A Line unit in a later age

- **WHEN** a faction enters a later age
- **THEN** its Line unit is drawn in the gear of that age, and its attack and defense are multiplied by that age's `line_strength`
