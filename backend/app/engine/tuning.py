"""Tuning numbers. docs/game-design.md explains them; change both together."""

# difficulty: the fame tiers a round may draw from; hard has no limit
POOL_TIERS = {"easy": ("easy",), "medium": ("easy", "medium")}
TARGET_MIN_GAMES = 10  # fewer league games than this is too little to be asked about
EASY_CHOICES = 4  # Who's That Player on easy: one right name among this many
EASY_MIN_SECONDS = 60  # a timed easy photo round gets at least this long

ENDLESS_LIVES = 3
ENDLESS_STEP, ENDLESS_MAX = 0.25, 5.0  # points multiplier per correct answer in a row
# (first step, difficulty); steps count from 0
ENDLESS_RAMP = ((0, "easy"), (3, "medium"), (7, "hard"))
