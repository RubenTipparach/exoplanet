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

### Requirement: A leaver does not end the game

A computer faction SHALL play for a player who has left until they return.

#### Scenario: Coming back

- **WHEN** a player returns with the same browser
- **THEN** they get their seat back on the next turn
