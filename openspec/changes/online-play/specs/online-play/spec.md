## ADDED Requirements

### Requirement: Friends can start a game with a code

A player SHALL be able to open a room and let others in with its code.

#### Scenario: Joining

- **WHEN** a player enters a room's code before the game starts
- **THEN** they take a free seat and choose a faction nobody has

### Requirement: Every player sees the same game

The same orders SHALL give every player the same game, and a difference SHALL stop it.

#### Scenario: A browser disagrees

- **WHEN** the sums of two players differ at the end of a turn
- **THEN** the game stops and names the turn

### Requirement: Everyone in a room plays the same version

A room SHALL belong to the version of the game that opened it. A copy with another version SHALL NOT join or give orders, and SHALL be offered the update. A room whose game has begun SHALL keep its version until it ends.

#### Scenario: An older copy joins

- **WHEN** a player with an older version enters a room's code
- **THEN** they are told to update, and take their seat after it

#### Scenario: A new version comes out during a game

- **WHEN** a newer version is deployed while a room is playing
- **THEN** the players of that room go on with the version they began with, also after a refresh

### Requirement: A leaver does not end the game

A computer faction SHALL play for a player who has left until they return.

#### Scenario: Coming back

- **WHEN** a player returns with the same browser
- **THEN** they get their seat back on the next turn
