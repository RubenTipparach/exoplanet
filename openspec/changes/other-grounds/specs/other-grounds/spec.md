## ADDED Requirements

### Requirement: Every body has a map

Every body with solid ground SHALL have a hex map with room for more than one city.

#### Scenario: All planets

- **WHEN** the system of any of the 87 planets is grown
- **THEN** every rock, moon and planet in it has a map with at least two places to found on

### Requirement: Anyone may settle a body

A ship with a crew module and an exploration module SHALL lay a city on any free hex of a body, whoever holds the claim.

#### Scenario: A second people

- **WHEN** a ship lands on a body another people have claimed
- **THEN** it can lay a city 4 or more hexes from theirs

### Requirement: Ground is taken by driving in

An armed unit SHALL take the claim, works and store of a people it is at war with by entering the hex of the works.

#### Scenario: A works is taken

- **WHEN** a Buggy enters the hex of an enemy works
- **THEN** the works and claim are its people's
