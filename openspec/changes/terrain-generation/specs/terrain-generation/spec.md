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

### Requirement: A phone starts with a recording

A page with a world in it SHALL open on a phone as a looping recording, with no 3D running, and SHALL start the live world only when its player asks.

#### Scenario: Opening Terrain on a phone

- **WHEN** the page opens on a phone
- **THEN** a still of the world shows, Play plays its recording, and Live 3D grows the world

#### Scenario: Live on a phone

- **WHEN** the live world runs on a phone and is not touched for 5 seconds
- **THEN** it stops drawing and keeps its last picture until it is touched
