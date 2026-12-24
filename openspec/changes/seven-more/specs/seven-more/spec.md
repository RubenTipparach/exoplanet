## ADDED Requirements

### Requirement: Fourteen peoples, none twice

The game SHALL offer fourteen factions. A game of up to twelve players SHALL hold no faction twice.

#### Scenario: Twelve players

- **WHEN** twelve players start on the largest map
- **THEN** each plays a different faction

### Requirement: A doctrine is played, not only written

Each later faction SHALL have a gift and a cost that change what its cities or units do, and its panel SHALL say both.

#### Scenario: The Sixth Deck at a city wall

- **WHEN** a Sixth Deck unit attacks a city
- **THEN** the city's cover counts for half

### Requirement: An ending of their own

Each later faction SHALL have an ending that needs one late tech and a state held for some turns, and everyone who has met them SHALL be told when it begins.

#### Scenario: The Outbound leave

- **WHEN** the Outbound hold three works or cities off the planet for ten turns, with their tech learned
- **THEN** they win

### Requirement: A leader not sculpted yet is shown as such

A leader marked `masked` SHALL be shown with their face covered, with their name under the picture, wherever a leader is shown.

#### Scenario: New Game

- **WHEN** New Game opens
- **THEN** all fourteen leaders are seen with their names

### Requirement: Wars do not pile up

A computer faction SHALL seldom declare war on a people already at war with another, unless that people is close to its ending.

#### Scenario: One war at a time

- **WHEN** a people is at war with one neighbor
- **THEN** another neighbor is four times less likely to declare war on it
