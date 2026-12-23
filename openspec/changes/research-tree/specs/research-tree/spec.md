## ADDED Requirements

### Requirement: A goal is a path

Choosing any tech as the goal SHALL queue everything it needs in an order that can be researched.

#### Scenario: A far goal

- **WHEN** a tech from the last era is chosen
- **THEN** the queue holds every tech before it and none twice

### Requirement: Every tech opens something

Each tech SHALL open at least one part, district or ending, or lead to one that does.

#### Scenario: Reading a tech

- **WHEN** a tech is tapped
- **THEN** what it opens is shown with its picture
