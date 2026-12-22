# Progress

- S1 done. S2 done except the Wikimedia run (DECISIONS D8, docs/data-sources.md): needs the owner's contact.
- Local database: soccer-trivia container, port 5434, loaded with real data.
- Next: S3 core modes on branch `soccer/s3-modes`. Port from the NFL project: engine/{rounds,scoring,clock,tuning,surprise},
  api/{game,detective,grid,connections}, matching frontend pages and tests; soccer generators in `backend/app/soccer/`.
  Names need an alias/normalize step (port nfl/names.py).
- Photo URLs contain player names: S3 must serve the round's photo through an opaque per-round route that only
  fetches upload.wikimedia.org; show author and license during the round, the Commons link after the reveal.
