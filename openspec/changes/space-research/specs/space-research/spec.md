## ADDED Requirements

### Requirement: Ground unlocks a tech

A space tech SHALL be learned only with its field data and while its people hold the ground it asks for.

#### Scenario: Data without ground

- **WHEN** a people have the data but not the claim
- **THEN** the tech waits, and the page names the ground it needs

### Requirement: Every tech opens something

Each tech SHALL open a part or give a bonus.

#### Scenario: Reading the tree

- **WHEN** a tech is picked
- **THEN** its parts and bonuses are shown with their numbers
