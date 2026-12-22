## ADDED Requirements

### Requirement: Units are made of parts

The player SHALL build a unit from researched parts, and the model SHALL show each part chosen.

#### Scenario: Swapping a tool

- **WHEN** a coil gun is swapped for a sonic horn
- **THEN** the horn stands on the model and the attack changes

### Requirement: The planet changes the numbers

A unit's numbers SHALL be worked out from the planet it stands on.

#### Scenario: A heavier planet

- **WHEN** a design is moved to a planet with more gravity
- **THEN** it has the same moves or fewer

#### Scenario: No air

- **WHEN** a rotorcraft is taken to a world without air
- **THEN** the workshop says it cannot fly
