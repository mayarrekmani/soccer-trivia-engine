# Decisions

| # | Decision | Alternative | Reason |
|---|---|---|---|
| D1 | S1 ports only the sport-neutral shell from the NFL project; each mode and engine module is ported with its tests in its milestone | Copy everything, then strip | No NFL wording or dead code ever enters the public history |
| D2 | Database on host port 5434, name `soccer` | 5433 | The NFL project's database runs on 5433 and must not be touched |
| D3 | Coverage: top five European leagues, MLS and men's national teams, only where the data has them; nothing is invented or scraped | Add sources | Owner's accepted default |
| D4 | Positions GK, CB, FB, DM, CM, AM, W, ST; squad of 8 slots; no image blur; Statistical and NFL Roulette not ported | | Owner's accepted defaults |
| D5 | README screenshots are attached to the GitHub release and linked, never committed | docs/screenshots in git | The repository holds no image files |
| D6 | Commits use the GitHub noreply address | Personal address | Git history is public |
| D7 | S2 coverage check: the dataset lists MLS but has no MLS appearances, so MLS is dropped. Season totals cover league matches of England, Spain, Germany, Italy and France from 2012/13. National teams are represented by nationality, caps and goals | Invent or scrape MLS | Never invent data |
| D8 | Blocked for the owner: Wikimedia's robot policy refuses requests without contact details, and the only contact available identifies the owner. Nothing was sent. `photos` and `fame` read `WIKIMEDIA_CONTACT`; until the owner runs them there are no real photos and fame uses peak value, caps and career length only | Send the owner's details without asking, or a made-up contact | Personal data is sent only with the owner's say-so |
| D9 | Players and Wikidata are matched by the Transfermarkt player id (property P2446), never by name | Name search | No wrong-person photos or views |
| D10 | A re-import updates players and clubs in place and never deletes them | Truncate and reload | Cards and history will point at them |
| D11 | Round photos are fetched by the API and served from an opaque per-round route with metadata stripped, because Wikimedia file names contain the player's name. The API host needs `WIKIMEDIA_CONTACT` | Send the upload.wikimedia.org URL | No answer before the reveal |
| D12 | Grid keeps no streak; it scores per square | Add one | Same as the source project |
| D13 | Known limit: a finished round counts toward the personal XP streak only when the page claims it, so closing the tab after a loss keeps the streak. Scores and leaderboards are unaffected | Settle every open session per player (anonymous sessions are not linked to players) | Cosmetic, same as the source project |
| D14 | DONE-SOCCER is not created: the Definition of Done asks for every mode to be playable, and Who's That Player has no photos until the owner runs docs/DEPLOY-STEPS.md section F (D8). Everything else is done and v1.0.0 is released | Mark it done on fixture tests alone | It is not fully met on real data |
