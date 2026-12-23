## ADDED Requirements

### Requirement: Placement matters

A district SHALL earn from the hexes and districts it touches, and SHALL show each part of the sum.

#### Scenario: A lab beside a ruin

- **WHEN** the player points a lab at a hex beside a ruin
- **THEN** the preview counts 3 more science

### Requirement: The land keeps count

Each city SHALL gather strain from its districts, and gardens SHALL lower it.

#### Scenario: A dirty city

- **WHEN** a city of works runs for many turns without gardens
- **THEN** its strain passes 90 and it loses its dirtiest district

### Requirement: Buildings grow by themselves

Buildings and streets SHALL be decided by the city, its faction and its map alone.

#### Scenario: Opening a saved city

- **WHEN** the same city is loaded twice
- **THEN** the same buildings stand in the same places
