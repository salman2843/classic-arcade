"""Geometry, timing and scoring constants for Block Drop."""

COLS = 10
ROWS = 20
CELL = 32

BOARD_X = 170
BOARD_Y = 40

BASE_GRAVITY = 0.8      # seconds per row at level 1
GRAVITY_DECAY = 0.82    # multiply the interval for each level
MIN_GRAVITY = 0.08      # fastest the board is allowed to fall

LINES_PER_LEVEL = 10
LINE_SCORES = (0, 100, 300, 500, 800)  # indexed by lines cleared at once
SOFT_DROP_POINTS = 1                   # per row moved down manually
HARD_DROP_POINTS = 2                   # per row slammed down
