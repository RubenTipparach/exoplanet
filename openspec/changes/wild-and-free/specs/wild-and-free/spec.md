## ADDED Requirements

### Requirement: A game holds up to twelve peoples

A map SHALL offer 2 to 12 players by its size, and no two of them SHALL share a name, a leader or a color.

#### Scenario: Twelve on the largest map

- **WHEN** twelve players start on the largest map
- **THEN** each has its own name, leader, color and landing site

### Requirement: Raiders come from camps

Raiders SHALL come only from camps, SHALL be at war with everyone and SHALL hold no city.

#### Scenario: Burning a camp

- **WHEN** a faction's soldier stands in a camp
- **THEN** the camp is gone and the faction is paid

### Requirement: A free city rewards friendship

A free city SHALL send its gift to a people whose standing is high enough, twice to its ally, and nothing to an enemy.

#### Scenario: At war

- **WHEN** a friend declares war on it
- **THEN** the gifts stop
