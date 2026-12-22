# Game design

All tuning numbers live in one module, `backend/app/engine/tuning.py`, ported in S5; this file mirrors it.
Starting values are the NFL project's: XP 100 x difficulty (easy 1, medium 1.5, hard 2) x streak (at most x2),
coins 20% of XP with a daily cap of 1,500, packs Starter 0, Standard 100, Premium 300, Legend 500.

Soccer specifics:
- Fame tiers: Easy top 300, Medium next 900, Hard the rest.
- Positions: GK, CB, FB, DM, CM, AM, W, ST. Squad slots: GK, DEF, DEF, MID, MID, FWD, FWD, FLEX (outfield).
- Wheel: clubs, countries, leagues, last-name letters, decades, positions, name themes, jersey ranges; spin at most 2.5 s.

The draft's player score and every other S4 number live in the code (`backend/app/soccer/`) until S5 moves them
into the tuning module.
