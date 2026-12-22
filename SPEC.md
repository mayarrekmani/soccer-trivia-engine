# Spec

Every ticked requirement has a test that names its ID.

## S1 Bootstrap
- [x] R400 The API reports health and data facts; the home page shows the game name and the data date. Tests: `test_meta.py`, `smoke.spec.ts`.
- [x] R401 The footer says "Unofficial fan project. Not affiliated with FIFA, UEFA, any league, club, national team, player or EA SPORTS." No NFL wording in the UI. Tests: `smoke.spec.ts`.
- [x] R402 No accessibility violations and no sideways scroll at 360 px and desktop. Tests: `smoke.spec.ts`.
- [x] R403 Requests are limited per visitor; a forwarded address counts only with the proxy secret. Tests: `test_limits.py`.

## S2 Data
- [x] R410 `python -m ingest` builds players, clubs, transfers, national teams and per-season per-club totals from the open dataset; no per-match rows are stored; row counts are printed.
- [x] R411 Identity is the dataset's player_id; duplicates and impossible values are rejected; unknown clubs are handled.
- [x] R412 Positions are normalized to GK, CB, FB, DM, CM, AM, W, ST in one function.
- [x] R413 Only competitions present in the data are offered (top five leagues, MLS if present, men's national teams).
- [ ] R414 Fame blends peak value, caps, career length and Wikipedia pageviews; about 300 Easy, 900 Medium, rest Hard; top 50 per tier in docs/fame-tiers.md.
- [ ] R415 Photos are metadata only: upload.wikimedia.org URL, author, free license, Commons page; non-free licenses are refused. (Code and tests done; no live data yet, D8.)
- [x] R416 The schema is built by Alembic migrations; the database stays well under 300 MB.
- [x] R417 A hand-made fixture of about 200 players lets every test run without the dataset.

## S3 Core modes
- [x] R420 Who's That Player: photo shown with author and license; only players with a free photo. (Real photos await D8.)
- [x] R421 Career Detective: clues revealed one at a time.
- [x] R422 Grid: club x club, club x nationality, club x league; every cell has an answer.
- [x] R423 Connections: what links four players.
- [x] R424 Easy, Medium, Hard limit which players are shown, never which answers are accepted.
- [x] R425 No answer, answer id or answer photo URL is sent before it is earned; give-up pays no streak and no cards.

## S4 Draft and solo modes
- [x] R430 The server picks the wheel result and never one that is impossible (500 spins per pack).
- [x] R431 Dream Team: 8 slots GK, DEF, DEF, MID, MID, FWD, FWD, FLEX.
- [x] R432 Wheel: SVG, keyboard, reduced motion, readable at 360 px, at most 2.5 s.
- [x] R433 Endless with three lives. R434 Daily Challenge. R435 Milestones (season goal thresholds).

## S5 Progression
- [x] R440 XP, levels, streaks, quests, achievements are computed on the server.
- [x] R441 Favorite club ("None" allowed) and jersey number 00 or 0-99, validated on the server, persisted.
- [x] R442 Hub, reward screens, sound and haptics, Hall of Fame, accounts and leaderboards.

## S6 Cards
- [x] R450 Cards come only from packs; a free Starter pack waits unopened.
- [x] R451 Coins are server-side with a ledger and a shown daily cap.
- [x] R452 Pack opening is atomic and idempotent, tested through the real frontend proxy.
- [x] R453 Own versioned position-aware rating; no third-party rating data; about 300 curated cards with a report.
- [x] R454 Every Easy-tier player has a card; no Hard-tier player is Legend or Iconic.
- [x] R455 Duplicates become training points; upgrades are capped; card bonus XP is server-only and capped.

## S7 Album and squad
- [x] R460 Card front and back, flip by click or F. R461 Sticker album with numbered slots and page rewards.
- [x] R462 Squad builder and a squad image drawn in code. All art original.

## S8 and S9
- [ ] R470 Local QA run has no open CRITICAL, HIGH or MEDIUM findings; each fix has a regression test.
- [ ] R480 A fresh clone passes setup and the whole gate; deploy steps complete; v1.0.0 released.
