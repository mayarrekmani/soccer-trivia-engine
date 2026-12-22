"""Tuning numbers. docs/game-design.md explains them; change both together."""

from typing import Any

from app.engine.scoring import MULTIPLIER as DIFFICULTY

__all__ = ["DIFFICULTY"]

XP_CORRECT = 100  # times difficulty, times the streak multiplier
XP_GRID_CELL = 60
XP_PER_PERCENT = 4  # Dream Team: percentage of the best lineup
XP_TRIED = 10  # finished without a correct answer, after a real attempt
STREAK_STEP, STREAK_MAX = 0.1, 2.0

MIN_SECONDS = 1.0  # a faster correct answer is not a person reading
TRIED_DAILY_CAP = 100
MODE_DAILY_CAP = 5_000
CLAIM_HOURS = 24

MAX_LEVEL = 50
LEVEL_BASE, LEVEL_STEP = 60, 40  # level L to L+1: LEVEL_BASE + LEVEL_STEP * (L - 1)
TITLES = (
    (1, "Rookie"),
    (5, "Academy Prospect"),
    (10, "Starter"),
    (18, "Captain"),
    (28, "World Class"),
    (40, "Hall of Famer"),
)

FREEZE_EVERY, FREEZE_MAX = 7, 3  # days played

# levels that each give one avatar part
UNLOCK_LEVELS = (*range(2, 11), *range(13, MAX_LEVEL, 3))

QUEST_XP, WEEKLY_XP = 150, 600
RARITY_PLAYERS = 20  # fewer players than this and a percentage means nothing

# difficulty: the fame tiers a round may draw from; hard has no limit
POOL_TIERS = {"easy": ("easy",), "medium": ("easy", "medium")}
TARGET_MIN_GAMES = 10  # fewer league games than this is too little to be asked about
EASY_CHOICES = 4  # Who's That Player on easy: one right name among this many
EASY_MIN_SECONDS = 60  # a timed easy photo round gets at least this long

ENDLESS_LIVES = 3
ENDLESS_STEP, ENDLESS_MAX = 0.25, 5.0  # points multiplier per correct answer in a row
# (first step, difficulty); steps count from 0
ENDLESS_RAMP = ((0, "easy"), (3, "medium"), (7, "hard"))

# Grid
MIN_CELL, GRID_GUESSES = 3, 9

# Career Detective: points before the difficulty multiplier
CLUE_BASE, CLUE_COST, WRONG_COST, CLUE_FLOOR, MAX_WRONG = 100, 15, 10, 10, 5

# Connections: players a wrong option may hold for
CONNECTION_NEAR = {"easy": 1, "medium": 2, "hard": 3}

# milestones: goal lines; well-known players who must fit; most players who may fit
MILESTONE_STEPS = (5, 10, 15, 20, 25, 30, 35, 40)
MILESTONE_FAMOUS_MIN = {"easy": 3, "medium": 2}
MILESTONE_MOST = {"medium": 100, "hard": 30}

# Dream Team
MIN_WEDGES, MAX_WEDGES, MIXED_EACH = 8, 12, 3
RESPINS = 2
FAMOUS_SLOT = 3  # easy: well-known players each empty slot should have
GRADES = ((97, "A+"), (90, "A"), (80, "B"), (65, "C"), (50, "D"), (0, "F"))
COMMON_LETTER = 0.04  # easy: only letters at least this share of players have
# a player's score: per appearance 1; goalkeepers and defenders also 1 per 90 minutes
GOAL_VALUE, ASSIST_VALUE = 3, 2

# cards (R453, R454): docs/game-design.md
RATING_VERSION = "v1"
RATING_BASE, RATING_SPAN = 55, 44  # overall = base + span x weighted mean
RATING_WEIGHTS = (0.40, 0.35, 0.25)  # season or career percentile, career volume, fame squared
RATING_CURVE = 2.5  # spreads the stars apart: the mean of an Easy player sits close to 1
CAREER_FULL = 0.98  # a career stat at this quantile of the position counts as all of it
RARITIES = ("Common", "Uncommon", "Rare", "Elite", "Iconic")
RARITY_FLOORS = (0, 81, 87, 92, 96)  # rating needed for each of RARITIES
HARD_TIER_CAP = 84  # a Hard-tier player is never a Legend or an Iconic card
LEGEND_MIN = 90  # an inactive player whose career rates at least this is a Legend
CARD_MIN_GAMES = 10  # a season counts toward the percentile pool from this many games
ACTIVE_SEASONS = 2  # a season among the newest this many gets a Base card
CATALOGUE_DOUBLE = 12  # the most famous active players also get a Peak Season card
SPECIAL_GOALS, SPECIAL_ASSISTS = 30, 18  # a league season this good gets a Special card

# starter pack, as (rarity, copies); positions are spread
STARTER = (("Common", 3), ("Uncommon", 1), ("Rare", 1))

# card-use bonus (R455): XP for naming a player you own a card of, by the best rarity owned
CARD_BONUS = dict(zip(RARITIES, (5, 10, 15, 20, 30), strict=True))
CARD_BONUS_ROUND_CAP, CARD_BONUS_DAILY_CAP = 60, 300

# coins and packs (R450-R452): coins are a share of the XP the server paid, capped per day
COIN_RATE = 0.2
COIN_DAILY_CAP = 1_500
# name -> price, cards, the rarity the first card is at least, odds per rarity (RARITIES order,
# percent), and the series the cards come from (None = all). Starter is not for sale.
PACKS: dict[str, dict[str, Any]] = {
    "standard": {"title": "Standard", "price": 100, "size": 3, "min": "Uncommon",
                 "odds": (60, 28, 9, 2.5, 0.5), "series": None},
    "premium": {"title": "Premium", "price": 300, "size": 5, "min": "Rare",
                "odds": (35, 35, 22, 6.5, 1.5), "series": None},
    "legend": {"title": "Legend Series", "price": 500, "size": 3, "min": "Elite",
               "odds": (0, 0, 60, 32, 8), "series": "Legend"},
}  # fmt: skip

# duplicates and upgrades (R455)
TRAINING_POINTS = (10, 20, 40, 80, 160)  # one converted duplicate, by RARITIES order
UPGRADE_POINTS = (40, 80, 160)  # to level 1, 2, 3
UPGRADE_COINS = (50, 100, 200)
MAX_RATING = 99
GOAL_LEVELS, GOAL_LEVEL_COINS = 5, 100  # every 5 levels across all cards
ALBUM_PAGE, ALBUM_SLOT_COINS = 12, 5  # slots per album page; a finished page pays per slot
GOAL_UNIQUE, GOAL_UNIQUE_PACK = 25, "standard"  # every 25 different cards
