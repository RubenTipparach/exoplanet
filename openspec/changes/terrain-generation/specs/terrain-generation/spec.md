## ADDED Requirements

### Requirement: The same seed makes the same map

A map SHALL be fully decided by its class, size and seed.

#### Scenario: Sharing a seed

- **WHEN** two players enter the same planet, size and seed
- **THEN** every hex, river and site is the same

### Requirement: Shores are curves

The waterline SHALL be drawn as a smooth curve, with a beach and a shelf that deepens away from land.

#### Scenario: Looking at a coast

- **WHEN** a coast is seen from any zoom
- **THEN** no hex edge shows in the waterline

### Requirement: Each liquid has its own look

Each class SHALL name its liquid and give it shore, shelf and deep colors of its own.

#### Scenario: Two classes side by side

- **WHEN** a methane lake and an oasis are compared
- **THEN** their liquids differ in name and color
