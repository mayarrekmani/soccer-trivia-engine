# Plan

| Milestone | Scope | Requirements | Directories |
|---|---|---|---|
| S1 | Bootstrap, rename, docs, green gate, first push | R400-R403 | all |
| S2 | Ingest pipeline, Alembic schema, fame tiers, photo metadata, 200-player fixture | R410-R419 | `backend/ingest/`, `backend/fame/`, `backend/photos/`, `backend/migrations/`, `backend/app/db/` |
| S3 | Who's That Player, Career Detective, Grid, Connections, difficulty, no answer leaks | R420-R429 | `backend/app/soccer/`, `backend/app/api/`, `frontend/app/{who,detective,grid,connections}/` |
| S4 | Wheel, Dream Team spin (8 slots), Endless, Daily, Milestones | R430-R439 | `backend/app/soccer/`, `frontend/app/{dreamteam,endless,daily,milestones}/` |
| S5 | Progression, hub, avatar, favorite club, quests, achievements, Hall of Fame, sound, accounts, leaderboards | R440-R449 | `backend/app/engine/`, `backend/app/accounts/`, `frontend/components/` |
| S6 | Ultimate Team: cards from packs only, wallet, packs, upgrades, ratings | R450-R459 | `backend/catalogue/`, `backend/app/soccer/`, `frontend/app/{packs,ultimate}/` |
| S7 | Card design, sticker album, squad, share image | R460-R469 | `frontend/components/{card,album}/`, `frontend/app/{collection,squad}/` |
| S8 | QA and hardening | R470-R479 | all |
| S9 | README, clean clone, deploy steps, v1.0.0 | R480-R489 | docs, all |

Each mode is ported from the NFL project in its own milestone, with its tests.
