# Soccer Trivia Engine

A soccer trivia game built from open player data: eight game modes on three difficulties, cards from packs, a sticker album and a squad builder.

![Home](https://github.com/mayarrekmani/soccer-trivia-engine/releases/download/v1.0.0/home.png)

| Career Detective | Album | Squad |
|---|---|---|
| ![Career Detective](https://github.com/mayarrekmani/soccer-trivia-engine/releases/download/v1.0.0/detective.png) | ![Album](https://github.com/mayarrekmani/soccer-trivia-engine/releases/download/v1.0.0/album.png) | ![Squad](https://github.com/mayarrekmani/soccer-trivia-engine/releases/download/v1.0.0/squad.png) |

Screenshots show the made-up test players.

## What is in it

- **Modes:** Who's That Player, Career Detective, Grid, Connections, Dream Team spin draft, Endless, Daily Challenge, Milestones.
- **Coverage:** the top five leagues of England, Spain, Germany, Italy and France from 2012/13, with nationality, caps and goals.
- **Cards:** coins are earned by playing, packs publish their odds, and nothing can be bought with money.
- **Accounts:** optional, username and password only; no email is stored.

Who's That Player needs licensed player photos, which are loaded in a separate step: [docs/DEPLOY-STEPS.md](docs/DEPLOY-STEPS.md), section F.

## Run it

Needs Docker, Node and Python 3.14.

```
npm run setup    # Python venv, packages, browser, database
npm run ingest   # download the open dataset and load it
npm run dev      # API on :8000, web on :3000
npm run check    # full gate: lint, types, tests, build, end-to-end
```

## Read more

[Requirements](SPEC.md), [decisions](DECISIONS.md), [game design](docs/game-design.md), [data sources](docs/data-sources.md), [deploying](docs/DEPLOY-STEPS.md). Code is under the [MIT license](LICENSE); data and photos keep their own licenses.

Unofficial fan project. Not affiliated with FIFA, UEFA, any league, club, national team, player or EA SPORTS.
