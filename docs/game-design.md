# Game design

All tuning numbers live in one module, `backend/app/engine/tuning.py`; this file mirrors it.

Progression (S5):
- XP 100 x difficulty (easy 1, medium 1.5, hard 2) x streak (+0.1 per correct round, at most x2);
  Grid 60 per square; Dream Team 4 per percent of the best lineup; 10 for a finished round with no
  correct answer (100 a day). At most 5,000 XP per mode per day. Giving up pays nothing.
- An answer under 1 second pays nothing. A round can be claimed once, within 24 hours.
- 50 levels, level L to L+1 takes 60 + 40 x (L - 1). Titles from level 1, 5, 10, 18, 28, 40: Rookie,
  Academy Prospect, Starter, Captain, World Class, Hall of Famer.
- Day streak: every 7 days played earns a freeze (at most 3); a missed day spends one.
- Quests: three daily (150 XP each) and one weekly (600 XP). Achievement rarity shows from 20 players.
- Avatar parts unlock at levels 2-10, then every third level; five come from achievements.
- Coins and packs arrive in S6: coins 20% of XP with a daily cap of 1,500, packs Starter 0,
  Standard 100, Premium 300, Legend 500.

Other numbers:
- Endless: 3 lives, +0.25 points multiplier per correct answer (at most x5), medium from step 3,
  hard from step 7.
- Grid: 9 guesses, at least 3 players per square. Career Detective: 100 points, -15 per extra clue,
  -10 per wrong guess, floor 10, 5 wrong guesses.
- Connections wrong options hold for at most 1, 2 or 3 of the four players (easy, medium, hard).
- Milestones: 5 to 40 goals in steps of 5.
- Dream Team: 8 to 12 wedges, 2 re-spins. A player's score is 1 per appearance, plus 1 per 90
  minutes for GK and defenders, or 3 per goal and 2 per assist for the rest.

Soccer specifics:
- Fame tiers: Easy top 300, Medium next 900, Hard the rest.
- Positions: GK, CB, FB, DM, CM, AM, W, ST. Squad slots: GK, DEF, DEF, MID, MID, FWD, FWD, FLEX (outfield).
- Wheel: clubs, countries, leagues, last-name letters, decades, positions, name themes, jersey ranges; spin at most 2.5 s.
