## ADDED Requirements

### Requirement: A goal is a path

Choosing any tech as the goal SHALL queue everything it needs in an order that can be researched.

#### Scenario: A far goal

- **WHEN** a tech from the last era is chosen
- **THEN** the queue holds every tech before it and none twice

### Requirement: Every tech opens something

Each tech SHALL open a district or give a bonus to everyone who learns it, beside any unit of the player's faction. The game SHALL give every bonus a tech promises, from the moment it is learned.

#### Scenario: A bonus

- **WHEN** a faction learns Swarm Logic
- **THEN** each of its units has one more move, and nothing of theirs gets worse

### Requirement: The tree shows what a tech is worth

The game and its mockup SHALL draw the same tree: a column an era, a lane a branch, and on each tech its emblem, the turns it takes at the science made now, and a picture or a figure for each unit, district and bonus it opens. A path to the goal SHALL be numbered in order. No line SHALL run behind a tech it does not join.

#### Scenario: Reading a tech

- **WHEN** a tech is tapped, or a mouse is over it
- **THEN** a card names each thing it opens, says what it does, and gives the turns for it alone and with all it needs first
