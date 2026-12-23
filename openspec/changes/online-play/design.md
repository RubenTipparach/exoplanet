## Context

A plan. Nothing is built and no Fly.io app exists.

## Decisions

- **The service relays, it does not play.** It holds rooms and an ordered list of orders. Every browser plays the same list through `lib/game.js`, so all of them reach the same state.
- **A check each turn.** Every browser sends a short sum of its state. When they differ, the room stops and says so.
- **Rejoining** replays the list from the start.
- **No accounts.** A room has a code. A seat has a secret kept in the browser that took it.

## What the game needs first

- Orders as data (`{ turn, player, order }`), where the page now calls the rules directly
- More than one person in a game: `human` in the setup becomes a list

## Risks

- Every browser knows the whole state, so a changed page could look through the fog. Good for friends, not for ranked play.

## Open

Turns one after another, or everyone at once: survey O1.
