# Running and deploying the game

## On your own computer

    node tools/serve.mjs

Open http://localhost:8080/play.html. Save a file and the open page takes it within a second: a style changes in place, anything else reloads the page where you were, with your game as it stood. Changes in `data/` are built in for you.

## Fly.io

Once:

1. Install `flyctl` and run `fly auth login`.
2. The app is `exoplanet`, as `app` in `fly.toml` says. A copy of the game needs a name of its own there, made with `fly apps create`.
3. `fly deploy`. The game is then at https://exoplanet.fly.dev.

After that, `fly deploy` sends a new version. To have every commit do it for you (on `main` and the branch being worked on), run `fly tokens create deploy -a exoplanet` and save what it prints as a repository secret named `FLY_API_TOKEN` (GitHub, Settings, Secrets and variables, Actions).

The machine stops when nobody has the game open and starts at the next visit, so the first page after a quiet spell takes a moment longer. Pages that are open show a banner when a newer version is out: Update takes it and keeps the game. The menu shows which version you have.

## GitHub Pages

The same build that tests a push sends it there, from `main` and from the branch being worked on. It goes after Fly.io, so both sites always have the same version.

## Every commit

`.github/workflows/build.yml` is the one workflow. It tests the game and builds and starts the server image at every push, on any branch. Only `main` and the branch being worked on go live, so two branches never overwrite each other's game.

## Saves

A saved game is in the browser that played it, one for each site address. A game begun on GitHub Pages is not on Fly.io.
