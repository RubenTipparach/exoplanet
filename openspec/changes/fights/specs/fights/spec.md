## ADDED Requirements

### Requirement: The forecast and the result come from one rule

The losses shown before an attack SHALL come from the function that settles it.

#### Scenario: Looking before striking

- **WHEN** the player taps an enemy once
- **THEN** both sides' likely losses are shown and no health has changed

#### Scenario: Striking from out of reach

- **WHEN** the attacker stands farther away than the defender's reach
- **THEN** the forecast says there is no answer, and the attacker loses nothing

### Requirement: What is seen adds up to what the rule decided

The damage of the volleys drawn SHALL sum to the loss the rule gave each side.

#### Scenario: Skipping a fight

- **WHEN** the player skips a fight that is being shown
- **THEN** both units end with the same health as if it had been watched

#### Scenario: A squad is hurt

- **WHEN** a squad loses health
- **THEN** the figures left standing match the share of health it has left

### Requirement: The view belongs to the player

A fight SHALL NOT move the camera unless the player has turned Close up on.

#### Scenario: Close up is off

- **WHEN** a fight starts with Close up off
- **THEN** the camera stays where it is
