"""Block Drop rules: tetrominoes, rotation, gravity, line clears and scoring.

Everything here is pure Python and works on a frozen 10x20 board, so the whole
game can be tested without pygame or a browser.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from random import Random

from .constants import (
    BASE_GRAVITY,
    COLS,
    GRAVITY_DECAY,
    HARD_DROP_POINTS,
    LINE_SCORES,
    LINES_PER_LEVEL,
    MIN_GRAVITY,
    ROWS,
    SOFT_DROP_POINTS,
)

EMPTY = 0
SPAWN_X = 3
SPAWN_Y = 0

# One 4x4 matrix per tetromino. Rotations are generated clockwise.
_BASE_MATRICES = (
    (  # I
        (0, 0, 0, 0),
        (1, 1, 1, 1),
        (0, 0, 0, 0),
        (0, 0, 0, 0),
    ),
    (  # O
        (0, 1, 1, 0),
        (0, 1, 1, 0),
        (0, 0, 0, 0),
        (0, 0, 0, 0),
    ),
    (  # T
        (0, 1, 0, 0),
        (1, 1, 1, 0),
        (0, 0, 0, 0),
        (0, 0, 0, 0),
    ),
    (  # S
        (0, 1, 1, 0),
        (1, 1, 0, 0),
        (0, 0, 0, 0),
        (0, 0, 0, 0),
    ),
    (  # Z
        (1, 1, 0, 0),
        (0, 1, 1, 0),
        (0, 0, 0, 0),
        (0, 0, 0, 0),
    ),
    (  # J
        (1, 0, 0, 0),
        (1, 1, 1, 0),
        (0, 0, 0, 0),
        (0, 0, 0, 0),
    ),
    (  # L
        (0, 0, 1, 0),
        (1, 1, 1, 0),
        (0, 0, 0, 0),
        (0, 0, 0, 0),
    ),
)


def _rotate(matrix: tuple[tuple[int, ...], ...]) -> tuple[tuple[int, ...], ...]:
    """Rotate a square matrix 90° clockwise."""
    size = len(matrix)
    return tuple(tuple(matrix[size - 1 - column][row] for column in range(size)) for row in range(size))


def _cells(matrix: tuple[tuple[int, ...], ...]) -> tuple[tuple[int, int], ...]:
    return tuple(
        (column, row)
        for row, values in enumerate(matrix)
        for column, value in enumerate(values)
        if value
    )


def _build_shapes() -> tuple[tuple[tuple[tuple[int, int], ...], ...], ...]:
    shapes = []
    for kind, base in enumerate(_BASE_MATRICES):
        rotations = [base]
        for _ in range(3):
            rotations.append(_rotate(rotations[-1]))
        if kind == 1:  # O never changes shape.
            rotations = [base] * 4
        shapes.append(tuple(_cells(rotation) for rotation in rotations))
    return tuple(shapes)


SHAPES = _build_shapes()


@dataclass(frozen=True)
class State:
    board: tuple[int, ...] = (EMPTY,) * (COLS * ROWS)
    kind: int = -1
    rotation: int = 0
    x: int = SPAWN_X
    y: int = SPAWN_Y
    bag: tuple[int, ...] = ()
    next_kind: int = -1
    score: int = 0
    lines: int = 0
    level: int = 1
    over: bool = False
    ticks: int = 0


def new_state(rng: Random | None = None) -> State:
    """A fresh board with the first piece already falling."""
    rng = rng or Random()
    return _spawn(State(), rng)


def shape_cells(kind: int, rotation: int = 0) -> tuple[tuple[int, int], ...]:
    """The four occupied cells of a piece, relative to its top-left corner."""
    return SHAPES[kind][rotation % 4]


def piece_cells(state: State) -> tuple[tuple[int, int], ...]:
    """Absolute board coordinates of the falling piece."""
    return tuple((state.x + dx, state.y + dy) for dx, dy in shape_cells(state.kind, state.rotation))


def collides(
    board: tuple[int, ...],
    kind: int,
    rotation: int,
    x: int,
    y: int,
) -> bool:
    """True when the piece would overlap a wall, the floor or a settled cell."""
    if kind < 0:
        return True
    for dx, dy in shape_cells(kind, rotation):
        column, row = x + dx, y + dy
        if column < 0 or column >= COLS or row >= ROWS:
            return True
        if row >= 0 and board[row * COLS + column] != EMPTY:
            return True
    return False


def try_move(state: State, dx: int, dy: int) -> State:
    """Move the piece one step if the destination is free."""
    if state.over:
        return state
    if collides(state.board, state.kind, state.rotation, state.x + dx, state.y + dy):
        return state
    return replace(state, x=state.x + dx, y=state.y + dy, ticks=state.ticks + 1)


def rotate(state: State) -> State:
    """Rotate clockwise, with small wall kicks so it works against an edge."""
    if state.over:
        return state
    rotation = (state.rotation + 1) % 4
    for dx, dy in ((0, 0), (-1, 0), (1, 0), (-2, 0), (2, 0), (0, -1)):
        if state.y + dy < 0:
            continue
        if not collides(state.board, state.kind, rotation, state.x + dx, state.y + dy):
            return replace(
                state,
                rotation=rotation,
                x=state.x + dx,
                y=state.y + dy,
                ticks=state.ticks + 1,
            )
    return state


def gravity(state: State, rng: Random | None = None) -> State:
    """One automatic step down, locking and spawning when it cannot fall."""
    if state.over:
        return state
    if not collides(state.board, state.kind, state.rotation, state.x, state.y + 1):
        return replace(state, y=state.y + 1, ticks=state.ticks + 1)
    return lock(state, rng)


def soft_drop(state: State, rng: Random | None = None) -> State:
    """A player-driven step down, worth one point per row."""
    if state.over:
        return state
    if not collides(state.board, state.kind, state.rotation, state.x, state.y + 1):
        return replace(
            state,
            y=state.y + 1,
            score=state.score + SOFT_DROP_POINTS,
            ticks=state.ticks + 1,
        )
    return lock(state, rng)


def hard_drop(state: State, rng: Random | None = None) -> State:
    """Slam the piece to the floor, worth two points per row."""
    if state.over:
        return state
    distance = 0
    while not collides(
        state.board, state.kind, state.rotation, state.x, state.y + distance + 1
    ):
        distance += 1
    if distance:
        state = replace(state, y=state.y + distance, score=state.score + HARD_DROP_POINTS * distance)
    return lock(state, rng)


def ghost_y(state: State) -> int:
    """Row where the current piece would land if dropped straight down."""
    distance = 0
    while not collides(
        state.board, state.kind, state.rotation, state.x, state.y + distance + 1
    ):
        distance += 1
    return state.y + distance


def clear_lines(board: tuple[int, ...]) -> tuple[tuple[int, ...], int]:
    """Remove full rows, dropping everything above them, and count them."""
    kept = []
    for row in range(ROWS):
        cells = board[row * COLS : (row + 1) * COLS]
        if any(cell == EMPTY for cell in cells):
            kept.append(cells)
    cleared = ROWS - len(kept)
    if not cleared:
        return board, 0
    empty_rows = tuple(EMPTY for _ in range(cleared * COLS))
    return empty_rows + tuple(cell for cells in kept for cell in cells), cleared


def lock(state: State, rng: Random | None = None) -> State:
    """Fix the piece to the board, score cleared lines and spawn the next one."""
    if state.over:
        return state
    rng = rng or Random()
    board = list(state.board)
    for column, row in piece_cells(state):
        if 0 <= row < ROWS and 0 <= column < COLS:
            board[row * COLS + column] = state.kind + 1

    board, cleared = clear_lines(tuple(board))
    lines = state.lines + cleared
    score = state.score + LINE_SCORES[cleared] * state.level
    level = 1 + lines // LINES_PER_LEVEL

    state = replace(
        state,
        board=board,
        lines=lines,
        score=score,
        level=level,
        ticks=state.ticks + 1,
    )
    return _spawn(state, rng)


def gravity_interval(level: int) -> float:
    """Seconds between automatic steps at a level."""
    return max(MIN_GRAVITY, BASE_GRAVITY * (GRAVITY_DECAY ** (level - 1)))


# --- bag and spawning --------------------------------------------------------


def _shuffled_bag(rng: Random) -> tuple[int, ...]:
    pieces = list(range(len(SHAPES)))
    rng.shuffle(pieces)
    return tuple(pieces)


def _spawn(state: State, rng: Random) -> State:
    """Take the next piece from the 7-bag and put it at the top."""
    bag = state.bag or _shuffled_bag(rng)
    kind = bag[0]
    rest = bag[1:] or _shuffled_bag(rng)

    state = replace(
        state,
        kind=kind,
        rotation=0,
        x=SPAWN_X,
        y=SPAWN_Y,
        bag=rest,
        next_kind=rest[0],
    )
    if collides(state.board, state.kind, state.rotation, state.x, state.y):
        state = replace(state, over=True)
    return state
