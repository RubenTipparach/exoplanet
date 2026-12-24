## ADDED Requirements

### Requirement: Reach is shown before moving

Selecting a unit SHALL show every hex it can reach this turn.

#### Scenario: A wheeled unit by water

- **WHEN** a rover is selected beside a sea
- **THEN** no liquid hex is marked

### Requirement: Long orders say when

Pointing at a far hex SHALL show the path and the turn each stop is reached.

#### Scenario: A hex three turns away

- **WHEN** the player points at it
- **THEN** the path is numbered 1 to 3

### Requirement: A move is planned before it is made

The first order click on a hex, right click with a mouse or a tap after the Move key on a touch screen, SHALL only draw the plan and put the unit down with its order kept. The unit SHALL move when the same hex is clicked again, or at End turn.

#### Scenario: Confirming

- **WHEN** a hex is right clicked, then right clicked again
- **THEN** the unit stays where it is after the first click and moves after the second

#### Scenario: Ending the turn with a plan

- **WHEN** a unit has a plan three turns long and the player ends the turn
- **THEN** the unit walks one turn's worth before the enemy moves, and keeps the rest of the plan

### Requirement: An order can be canceled at any time

A plan, a walk under way, sleep, guard and exploring SHALL each end with one click.

#### Scenario: Canceling a walk

- **WHEN** a walking unit is canceled
- **THEN** it stops at the next free hex with its unspent moves

### Requirement: Units can be left to themselves

A unit SHALL be able to sleep, stand guard or explore, and SHALL then be passed over by Next unit.

#### Scenario: A sleeper sees an enemy

- **WHEN** a new enemy comes in sight of a sleeping unit
- **THEN** the unit wakes and asks for orders

#### Scenario: Standing guard

- **WHEN** a unit on guard is attacked
- **THEN** its guard cover counts in the same damage rule the preview uses

#### Scenario: Nothing left to explore

- **WHEN** an exploring unit can reach no new ground
- **THEN** it stops exploring and asks for orders

### Requirement: A fight is previewed by the rule that resolves it

The expected damage SHALL come from the same function that applies it.

#### Scenario: Previewing an attack

- **WHEN** an enemy is tapped once
- **THEN** both sides' likely losses are shown and nothing has happened yet
