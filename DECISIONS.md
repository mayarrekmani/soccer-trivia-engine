# Decisions

| # | Decision | Alternative | Reason |
|---|---|---|---|
| D1 | S1 ports only the sport-neutral shell from the NFL project; each mode and engine module is ported with its tests in its milestone | Copy everything, then strip | No NFL wording or dead code ever enters the public history |
| D2 | Database on host port 5434, name `soccer` | 5433 | The NFL project's database runs on 5433 and must not be touched |
| D3 | Coverage: top five European leagues, MLS and men's national teams, only where the data has them; nothing is invented or scraped | Add sources | Owner's accepted default |
| D4 | Positions GK, CB, FB, DM, CM, AM, W, ST; squad of 8 slots; no image blur; Statistical and NFL Roulette not ported | | Owner's accepted defaults |
| D5 | README screenshots are attached to the GitHub release and linked, never committed | docs/screenshots in git | The repository holds no image files |
| D6 | Commits use the GitHub noreply address | Personal address | Git history is public |
