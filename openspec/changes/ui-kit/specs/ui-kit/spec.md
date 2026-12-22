## ADDED Requirements

### Requirement: Pieces stretch without a seam

A panel, plate or key SHALL show no line where it stretches.

#### Scenario: A wide panel

- **WHEN** a panel is stretched to 900 px
- **THEN** only its middle grows and its corners are unchanged

### Requirement: It works by touch

Every control SHALL be at least 44 px and reachable without hovering.

#### Scenario: On a phone

- **WHEN** a page is opened at 390 px wide
- **THEN** its panels start folded and the view is clear
