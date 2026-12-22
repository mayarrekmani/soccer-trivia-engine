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
- Coins: 20% of the XP the server paid for a round, at most 1,500 a day.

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

Cards (S6):
- Cards come only from packs. Rarity follows the rating: Common below 81, Uncommon 81, Rare 87, Elite 92, Iconic 96.

| Pack | Price | Cards | First card | Odds per card (C / U / R / E / I, %) |
|---|---|---|---|---|
| Starter (once, free) | 0 | 5 | | fixed: 3 Common, 1 Uncommon, 1 Rare |
| Standard | 100 | 3 | Uncommon+ | 60 / 28 / 9 / 2.5 / 0.5 |
| Premium | 300 | 5 | Rare+ | 35 / 35 / 22 / 6.5 / 1.5 |
| Legend Series (Legend cards) | 500 | 3 | Elite+ | 0 / 0 / 60 / 32 / 8 |

- Duplicates convert by choice into training points (10, 20, 40, 80, 160 by rarity). Upgrades 1-3 cost
  40/80/160 points and 50/100/200 coins, +1 shown rating each, never above 99. Every 5 levels pays
  100 coins, every 25 different cards an unopened Standard pack, a full album page 5 coins per slot.
- Card bonus: naming a player you own pays 5/10/15/20/30 XP by rarity, at most 60 a round and 300 a day.
- Rating v1: up to six stored stats per position as percentiles. Overall = 55 + round(44 x m^2.5), where
  m = 0.40 x season (or career) mean percentile + 0.35 x career volume + 0.25 x fame squared. The data has
  no saves, tackles or clean sheets, so goalkeepers and defenders rest on games, minutes, caps and value.
- Series: Base (active: a season in the newest two), Peak Season, Legend (no top-five season lately,
  career 90+), Special (30+ league goals or 18+ assists in a season). Every Easy-tier player has a card.
  A Hard-tier player is capped at 84. A rebuild (`python -m catalogue`) keeps card IDs.
