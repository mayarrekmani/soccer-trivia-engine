# Progress

- S1 to S4 done and on main. The Wikimedia run (DECISIONS D8, docs/data-sources.md) needs the owner's contact;
  until then photo rounds are unavailable on real data.
- Local database: soccer-trivia container, port 5434, loaded with real data (`alembic upgrade head` first).
- Next: S5 on branch `soccer/s5-progression`: XP/levels/streaks, hub, reward screens, avatar + favorite club,
  quests, achievements, Hall of Fame, sound pack, accounts and leaderboards. Port from the NFL project
  (engine/{progress,quests,avatar,tuning}, accounts/, api/{progress,quests,avatar,accounts}, matching frontend).
  Frontend needs the NFL `app/api/[...path]/route.ts` proxy for signed-in requests.
- Known: a new anonymous session can replay the daily; reloading Endless starts a new run.
