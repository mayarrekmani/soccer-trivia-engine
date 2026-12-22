"""Tuning numbers. docs/game-design.md explains them; change both together."""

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
