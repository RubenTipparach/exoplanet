## ADDED Requirements

### Requirement: Reach is shown before moving

Selecting a unit SHALL show every hex it can reach this turn.

#### Scenario: A wheeled unit by water

- **WHEN** a rover is selected beside a sea
- **THEN** no liquid hex is marked

### Requirement: Long orders say when

Pointing at a far hex SHALL show the path and the turn each stop is reached.

#### Scenario: A hex three turns away

- **WHEN** the player points at it
- **THEN** the path is numbered 1 to 3

### Requirement: A fight is previewed by the rule that resolves it

The expected damage SHALL come from the same function that applies it.

#### Scenario: Previewing an attack

- **WHEN** an enemy is tapped once
- **THEN** both sides' likely losses are shown and nothing has happened yet
