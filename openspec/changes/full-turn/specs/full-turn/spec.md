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

### Requirement: An order can be undone unless luck or hidden things came into it

The player SHALL be able to undo and redo the orders of the turn, one at a time. An order that fought, read a ruin, brought any hex into
sight, made a rival answer or ended the turn SHALL NOT be undone, nor any order before it.

#### Scenario: A city founded by mistake

- **WHEN** a city is founded where everything round it was already in sight, and the player presses Undo
- **THEN** the colony unit stands there again, and Redo founds the city again

#### Scenario: A scout sees new ground

- **WHEN** a unit walks and one hex comes into sight, even one known from before
- **THEN** Undo has nothing to take back and says why

### Requirement: The log looks back over the whole game

The game SHALL keep a record of every turn, saved beside the game. The log SHALL show the map, the numbers and the news of any turn as the
player knew them then, and everything once the game is over. Looking back SHALL NOT change the game.

#### Scenario: Looking back in the middle of a game

- **WHEN** the player slides to an earlier turn
- **THEN** the map shows that turn, only as far as they knew it then, and Return brings back the game untouched

### Requirement: The map can be played flat

One key SHALL switch the map between the 3D world and flat hexes with icons for ground, sites, districts, cities, borders and units. Every
order SHALL work in both, and the 3D world SHALL NOT be drawn while the flat one shows.

#### Scenario: A fight on the flat map

- **WHEN** a unit attacks while the map is flat
- **THEN** the fight is settled at once and its cost is shown on the units

### Requirement: Districts need people

A city SHALL work only as many districts as it has people. A Habitat and a Garden need nobody. An idle district SHALL give nothing, cost nothing and lend nothing to its neighbors. The city SHALL fill what it lacks first: food, then power.

#### Scenario: More districts than people

- **WHEN** a city of two people has four Works
- **THEN** two of them stand idle, and the city panel says so

### Requirement: Surrounding a city wears its cover down

Each enemy soldier beside a city, past the first, SHALL take a share of the cover the city gives, never below nothing.

#### Scenario: Six round a capital

- **WHEN** six enemy soldiers stand round a capital
- **THEN** its guard has half of the city's cover, and the odds say so

### Requirement: Cities can float

A people with Sealed Hulls SHALL be able to found cities and build districts on shallow water. The Tidewrights can on any water from the start. Nobody can on lava.

#### Scenario: An ocean planet

- **WHEN** a colony unit of a people with Sealed Hulls stands on shallow water far enough from other cities
- **THEN** it can found a city there

### Requirement: Everyone starts with a free Works

The first city of every faction SHALL start with a Works on its best hex. Later cities SHALL NOT.

#### Scenario: The second city

- **WHEN** a faction founds its second city, Halden included
- **THEN** it has a landing core and nothing else

### Requirement: Land has one smooth border

The land of each faction SHALL be drawn with one smooth, rounded line and its color fading inward, the same on the 3D and the flat map. The line SHALL NOT show land the player does not know.

#### Scenario: Two cities side by side

- **WHEN** the lands of two cities of one faction touch
- **THEN** one line runs round both, with none between them

### Requirement: Playtests can be watched from the start screen

The start screen SHALL offer the recorded playtests, each with its leader, planet, length and result. A playtest SHALL open in the log at its first turn, on the 3D map, play forward, and show what the playtester did and why. Watching SHALL NOT change the player's own save.

#### Scenario: Watching with a game saved

- **WHEN** a player with a saved game watches a playtest and returns
- **THEN** the start screen still offers to continue their own game at the same turn

### Requirement: The log holds every action of every player

The log SHALL record every action of every player in the order it was done: moves, fights, builds, districts won and lost, founding, research, spending, standing orders, war and peace. The actions of a turn, done to the game as it stood the turn before, SHALL give the game as it stood at that turn's end. Rivals' orders SHALL stay hidden until the game is over.

#### Scenario: Space in a recording

- **WHEN** the player presses Space while watching a recording or the log
- **THEN** the map of the system shows every ship, claim and works as they were on that turn, with keys to step a turn back or on, and no order can be given

#### Scenario: Replaying a turn

- **WHEN** a player looks back and presses On or Play
- **THEN** the 3D map shows each player's turn in order, units walking and each fight in full, and one key changes between the 3D and the flat map

### Requirement: The player can always back out

Escape and the Cancel key, and right click with no unit in hand, SHALL step back out of what is in hand: placing a district, an attack, an open city, a planned way, then the unit itself. A unit put down SHALL show no way under the pointer. Escape SHALL leave a standing order alone.

#### Scenario: A unit with no moves and no plan

- **WHEN** a unit is in hand, its way follows the pointer, and the player presses Escape
- **THEN** the unit is put down and no way is drawn

### Requirement: Left click picks, right click orders

With a mouse, left click SHALL only pick or put down, and SHALL never give, change or drop an order. Right click SHALL order the unit in hand: the first plans a way or shows the odds, the second on the same hex carries it out. On a touch screen a tap SHALL only pick, until a Move key makes the next tap the order; a second tap on the hex just planned SHALL send the unit now. Once a way is planned its unit SHALL be put down with its order kept.

#### Scenario: Looking around after planning

- **WHEN** a way has been planned and the player clicks other hexes, units and cities
- **THEN** the plan stays as it was, and the unit walks it at End turn

#### Scenario: Going now

- **WHEN** a way has been planned and the player right clicks the same hex again
- **THEN** the unit sets off

### Requirement: A planned way is an arrow

A way being planned, planned already or leading to an attack SHALL be drawn as one arrow along its path on both maps, with a number where each turn ends. It SHALL stay faintly in sight behind growth and hills.

#### Scenario: Planning past this turn

- **WHEN** a unit is in hand and the pointer is on a hex three turns off
- **THEN** one arrow runs from the unit to that hex, marked 1, 2 and 3

### Requirement: Where a unit can go is always shown

With a unit in hand, the map SHALL always mark every hex its next move can take it to, with or without moves left and with or without a plan. Hexes further off SHALL NOT be marked: an arrow with turn numbers shows the way to them. The way to any hex under the pointer SHALL show, explored or not.

#### Scenario: No moves left

- **WHEN** a unit that has used its moves is picked
- **THEN** the hexes it reaches next turn are marked as strongly as this turn's would be

### Requirement: The map ends in mist

Past its last hexes the world SHALL sink into mist with no visible edge, and SHALL be no brighter than land not seen.

#### Scenario: Looking at a pole

- **WHEN** the camera is at the first or last row
- **THEN** ground, liquid and growth fade together and nothing floats past the ground

### Requirement: Every screen has an address

The game SHALL name the screen it shows in the page's address, and SHALL open on that screen when loaded there, with the player's saved game. Browser Back SHALL return to the screen before.

#### Scenario: A refresh in the middle of a game

- **WHEN** a player with a city open refreshes the page
- **THEN** their game opens on that city with the camera where it was

#### Scenario: A link to a turn of a playtest

- **WHEN** someone opens the address of a playtest at turn 82
- **THEN** the replay opens at turn 82

### Requirement: A new version keeps the game

On a deployed site an open page SHALL say when a newer version is out and take it when the player asks. While being worked on it SHALL take new files by itself. Either way it SHALL never do so during a turn, and SHALL come back to the same screen of the same game.

#### Scenario: Out of date

- **WHEN** a newer version is deployed while a game is open
- **THEN** a banner offers Update and Later, and Update returns to the same game on the new version

#### Scenario: Only a style changed

- **WHEN** a style sheet changes
- **THEN** the page wears it without reloading

### Requirement: The picture rate has a limit

The page SHALL draw no more than 60 pictures a second, and no more than 30 on a phone.

#### Scenario: A 144 Hz screen

- **WHEN** the screen refreshes 144 times a second
- **THEN** the world is drawn at most 60 times a second

### Requirement: The game opens on a menu

The game SHALL open on a menu of Continue, New Game, Multiplayer, Load and Options. Starting or loading a game SHALL first keep the one it takes the place of, and a screen that is not built SHALL say so.

#### Scenario: A new game over an old one

- **WHEN** a player lands a new game while another is unfinished
- **THEN** the old one is under Load at the turn it was left

#### Scenario: No game yet

- **WHEN** nothing has been played in this browser
- **THEN** Continue cannot be pressed
