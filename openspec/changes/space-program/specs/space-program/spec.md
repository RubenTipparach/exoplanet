## ADDED Requirements

### Requirement: A trip costs what the ship weighs

The fuel for a trip SHALL come from the number of burns, the dry mass and the exhaust speed.

#### Scenario: A heavier ship

- **WHEN** the same trip is planned with more mass aboard
- **THEN** it takes more fuel

### Requirement: Parts start on the ground or at a works

A plain part SHALL be built in a city with a Launch yard and lifted for energy, and an exotic part SHALL be made only at a works on its own kind of ground.

#### Scenario: No Launch yard

- **WHEN** a player without one tries to lift a part
- **THEN** nothing is spent and the reason is shown

### Requirement: A claim comes before a works

A site SHALL be surveyed and claimed before a works is unpacked on it, and SHALL belong to one people.

#### Scenario: Unclaimed ground

- **WHEN** a ship with a works kit stands on a site nobody holds
- **THEN** it is asked to claim it first

### Requirement: Three tools explore and fight

A ship SHALL explore with a Probe, a Survey laser or a Buggy, and SHALL be able to use each against a people it is at war with, at the odds shown first.

#### Scenario: Each its own way

- **WHEN** a ship attacks
- **THEN** a Probe is spent, a laser fires once a turn and draws fire from a laser on its target, and a Buggy boards or lands

#### Scenario: Peace

- **WHEN** the target's people are not at war with the ship's
- **THEN** no tool can be used on them

### Requirement: A refinery needs an exploration module

A ship SHALL make fuel, build a works or found a city only with a Probe, a Survey laser or a Buggy aboard.

#### Scenario: Refinery alone

- **WHEN** a ship with a Refinery and no exploration module stands on ground it claimed
- **THEN** it can build nothing, and the reason is shown

### Requirement: The system map is a 3D scene

The system map SHALL show the star, every world, the rails, each works, city and ship as models in one 3D scene, seen by a camera that never turns. A Flat key SHALL show the same map as a flat drawing.

#### Scenario: A ship flies

- **WHEN** a ship has moved since the map was last looked at
- **THEN** its model flies along the rails between the two places, with its engine lit

#### Scenario: The same place on both maps

- **WHEN** the player right clicks a site on the 3D map
- **THEN** the ship in hand is planned to that site, as it is on the flat map

### Requirement: A ship is a stack that must balance

A ship SHALL be shown as one card for each part and each person of note aboard, with its mass. A thruster that needs power SHALL burn only with a reactor that gives it, and heat no radiator takes away SHALL cost a burn a turn each.

#### Scenario: No reactor

- **WHEN** a thruster that needs power is aboard without enough of it
- **THEN** the ship cannot fly, and the card says what is missing

#### Scenario: A crew aboard

- **WHEN** a faction's crew is part of the stack
- **THEN** its mass counts, and its own bonus works on that ship

### Requirement: Debris is shown before it is crossed

A stop with debris SHALL knock a part off a passing ship at the chance shown with the plan, less with a shield, and a crossing SHALL not be undone.

#### Scenario: Thrifty

- **WHEN** there is a way round the debris and the ship flies thrifty
- **THEN** the plan goes round

### Requirement: Stations stand at Lagrange points

A ship with a Station frame SHALL open a station at a Lagrange point nobody holds. A station SHALL send things home each turn, more with people in it, and SHALL refuel and refit its people's ships.

#### Scenario: A point is taken

- **WHEN** a ship with a Station frame comes to a point where a station stands
- **THEN** it cannot open another, and the reason is shown

### Requirement: Scanning
Nothing but the size and the likely kind of a site SHALL be known before a scan, and the chance shown SHALL be the chance used.

#### Scenario: A better scan of a site
- **WHEN** a site is scanned again with a tool of higher quality
- **THEN** it finds at least what the first scan found, and the same tool cannot scan it twice

#### Scenario: Size and equipment
- **WHEN** two sites or two tools are compared
- **THEN** the larger site and the better tool have the higher chance to find something to mine and to find water

#### Scenario: A tool that cannot work
- **WHEN** a laser lacks power or faces air, or a Buggy meets a body too small to drive on
- **THEN** the key is off and says why

### Requirement: Landing by size
Landing on a site and leaving it SHALL each take the burns of its size in one turn.

#### Scenario: A weak thruster
- **WHEN** a ship has fewer burns a turn than a site needs
- **THEN** it cannot be sent there, and the reason names both numbers

#### Scenario: Coming down through air
- **WHEN** a ship enters a site from an air stop
- **THEN** the landing takes no burn, and leaving still does

### Requirement: Changing line costs burns or a turn

A ship SHALL go straight on at a transfer point for free. To change line there it SHALL spend two more burns or wait for its next turn. At a Lagrange point, and at the start of a turn, any way SHALL be free.

#### Scenario: Thrifty

- **WHEN** a thrifty ship must change line at a transfer point
- **THEN** it stops there, and goes on next turn with no extra burn

#### Scenario: Lagrange point

- **WHEN** a ship passes a Lagrange point
- **THEN** it leaves by any line at no cost

### Requirement: A site shows its code and its water drops

A site's badge SHALL show its size and kind, and the drops over it SHALL show which scanners can work there, before any scan.

#### Scenario: Too dry

- **WHEN** a scanner needs more drops than the site shows
- **THEN** it cannot scan there, and the reason gives both numbers

### Requirement: A ship can be seen whole

The stack SHALL have a key that shows the ship in 3D with every part named.

#### Scenario: Finding a part

- **WHEN** the player presses a part's name
- **THEN** its arrow is lit and the page says what the part does

### Requirement: The turn is played from the space map

The space map SHALL show the turn, its news and the key that moves the game on.

#### Scenario: End turn

- **WHEN** the player presses End turn on the space map
- **THEN** the others move, the new turn comes, and the map stays open

#### Scenario: Replay

- **WHEN** the space map is open in a replay
- **THEN** it can be played, stopped, and moved to any turn

### Requirement: The sky moves by itself

On the 3D system map the worlds SHALL turn, the belt SHALL orbit, and the star SHALL burn and give off a wind, while every stop keeps its place.

#### Scenario: Less motion

- **WHEN** the player's device asks for reduced motion
- **THEN** the sky stands still

### Requirement: A ship reads at every distance

On the system map a ship SHALL be a badge in its people's color from afar and its model from close by.

#### Scenario: Zooming out

- **WHEN** the player zooms out past the set closeness
- **THEN** every ship is drawn as a badge that can be picked like the model

### Requirement: Turning a ship keeps its size

In View ship, dragging SHALL turn the ship and SHALL NOT bring it nearer or farther.

#### Scenario: Drag

- **WHEN** the player drags across the ship
- **THEN** it turns, and only the wheel or a pinch changes how large it is

### Requirement: Every people goes to space
A computer people SHALL seek the Launch yard early and SHALL go on building and flying ships while at war, unless the city that builds them is threatened. It SHALL bring an empty ship home and fit it out again rather than scrap it.

#### Scenario: Rivals fly
- **WHEN** a game on a small map reaches turn 100
- **THEN** every computer people still holding more than one city has had a ship in space

### Requirement: The belt and the comets
Every system SHALL have at least 28 asteroids in its belt and at least 8 comets on its outermost ring, each joined to the rails.

#### Scenario: A system is made
- **WHEN** the system of any planet is made
- **THEN** its belt and its comets reach those numbers, and places from older games keep theirs
