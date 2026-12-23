## ADDED Requirements

### Requirement: A game runs from landing to an ending

A game SHALL start each faction with a colony unit and SHALL end when one faction is left, when a faction reaches the ending that is its own, or by score on the last turn.

#### Scenario: Left to computer factions

- **WHEN** every faction is played by the computer
- **THEN** the game reaches an ending by the last turn, with cities founded, techs learned and no unit standing where it cannot

### Requirement: Computer factions play by the same rules

A computer faction SHALL act only through the same orders the player has, on ground and units it has seen.

#### Scenario: An unseen enemy

- **WHEN** an enemy stands where a computer faction sees nothing
- **THEN** no order of that faction is chosen because of it

### Requirement: The same seed and orders give the same game

A game SHALL be decided by its setup and the orders given.

#### Scenario: Played twice

- **WHEN** the same setup is run twice
- **THEN** both games end the same way on the same turn

#### Scenario: Saved and opened

- **WHEN** a game is saved, opened and played on
- **THEN** it ends as it would have without saving

### Requirement: An ending that must last starts again when it breaks

An ending that has to hold for a number of turns SHALL count only turns in a row.

#### Scenario: War breaks the Standing Vote

- **WHEN** someone declares war on the Charter while its count runs
- **THEN** the count goes back to nothing

### Requirement: The turn does not end over a waiting unit

The round key SHALL go to research, an idle city or a unit with no orders before it ends the turn. A unit that sleeps, guards, explores, has a plan or has passed is not waiting.

#### Scenario: Everyone has orders

- **WHEN** nothing waits
- **THEN** the key reads End turn

### Requirement: A city with nobody in it can be taken

An armed unit that enters an enemy city with no unit in it SHALL take it.

#### Scenario: The last city

- **WHEN** a faction loses its last city and has no colony unit
- **THEN** it is out of the game

### Requirement: The camera never turns

On every map the view SHALL keep facing one way, and its tilt SHALL come from the zoom alone: steeper when far, lower when close.

#### Scenario: Zooming out

- **WHEN** the player zooms out
- **THEN** the view looks further down on the map

### Requirement: The faction and the planet are picked apart

Every faction SHALL be able to land on every planet, and picking one SHALL NOT change the other or its picture.

#### Scenario: The people of the sea on a dry planet

- **WHEN** the Tidewrights land where there is hardly any sea
- **THEN** their colony and scout come on wheels, and their ending asks for fewer ports

### Requirement: Leaders are seen

The start screen, the emblem, met factions, peace offers and the ending SHALL show the leader's portrait with the name under it.

#### Scenario: Meeting a faction

- **WHEN** a faction is met
- **THEN** its leader's portrait and name stand at the edge of the screen
