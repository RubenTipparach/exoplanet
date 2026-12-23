## Why

"Online from the start", and "we should setup a fly io match maker service" (owner, survey G5, 2026-12-23).

## What Changes

- A small service on Fly.io where players open a room, share its code and start together
- It passes orders between players and keeps the list of them. Each player's browser runs the game itself
- Computer factions fill the empty seats, and take over from anyone who leaves

## Capabilities

### New Capabilities

- `online-play`: rooms, seats and the exchange of orders.

### Modified Capabilities

None.

## Impact

A new service and its Fly.io app, which needs the owner's account. Not built yet. `lib/game.js` already gives the same game from the same setup and orders, which is what this rests on.
