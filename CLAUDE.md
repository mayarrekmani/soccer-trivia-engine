# Soccer Trivia Engine

Read PROGRESS.md first, then PLAN.md. Requirements: SPEC.md. Choices: DECISIONS.md.
The sibling NFL project ("NFL folder", one level up) is the source to port from. It is READ-ONLY.

## Stack
Next.js + React + TypeScript (`frontend/`); Python 3.14 + FastAPI + SQLAlchemy 2 (`backend/`);
PostgreSQL 17 through docker-compose on port 5434; Pandas for ingestion; Pytest + Playwright.

## Commands (repo root)
`npm run setup`, `npm run dev` (API 8000, web 3000), `npm run check` (full gate),
`npm run lint|typecheck|test|build|e2e` (single parts).

## Conventions
- Tests name the requirement, e.g. `test_R400_health_and_meta`.
- `backend/app/engine/` is sport-neutral and never imports `backend/app/soccer/`.
- `backend/ingest/` is never imported by the API. Player and club links use IDs, never names.
- Nothing sent to the browser before the reveal may identify an answer (IDs, names, photo URLs).
- Database tests use throwaway databases named `trivia_test*` or `trivia_e2e*`.
- Shortcuts carry a comment: `shortcut: <limit>, <when to upgrade>`.

## Public repo
Never commit .env, secrets, database URLs, personal data or emails, local user paths, prompt or run files,
PDFs, logs, raw datasets, image files or QA output. Commit only with the GitHub noreply address.
Never force-push or rewrite history. No pull requests.

## Milestone loop
Branch `soccer/sN-name`, failing tests, implementation, `npm run check`, screenshots at 360 and 1280 px,
reviewer pass, secret scan, squash-merge locally into main, push, confirm CI is green, update PROGRESS.md.

## Rights
No EA, FIFA, club, league or agency ratings or images; no badges, kits or logos; photos are freely licensed
Wikimedia URLs shown with author and license.
