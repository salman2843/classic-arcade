"""Breakout rules: paddle, ball, bricks and scoring, without pygame.

The state is a frozen dataclass in logical 720x720 pixels. ``step`` integrates the
ball in small sub-steps, so a slow frame cannot tunnel it through a brick or the
paddle. Everything here can be tested with plain CPython.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from math import ceil, cos, hypot, radians, sin, sqrt
from random import Random

from .constants import (
    BALL_MAX_SPEED,
    BALL_RADIUS,
    BALL_SPEED,
    BALL_SPEED_STEP,
    BRICK_GAP,
    BRICK_H,
    BRICK_LEFT,
    BRICK_POINTS,
    BRICK_TOP,
    BRICK_W,
    COLS,
    HEIGHT,
    LEVEL_BONUS,
    MAX_SUBSTEPS,
    PADDLE_H,
    PADDLE_SPEED,
    PADDLE_W,
    PADDLE_Y,
    ROWS,
    START_LIVES,
    WIDTH,
)

LEFT = "left"
RIGHT = "right"

Point = tuple[float, float]
Velocity = tuple[float, float]


@dataclass(frozen=True)
class State:
    ball: Point = (WIDTH / 2, PADDLE_Y - BALL_RADIUS - 2)
    velocity: Velocity = (0.0, 0.0)
    paddle_x: float = WIDTH / 2
    bricks: tuple[bool, ...] = (True,) * (COLS * ROWS)
    score: int = 0
    lives: int = START_LIVES
    level: int = 1
    launched: bool = False
    over: bool = False
    ticks: int = 0


def new_state() -> State:
    """A fresh board: full wall, three lives, ball waiting on the paddle."""
    return State()


def ball_speed(level: int) -> float:
    """Base speed grows with the level, with a hard ceiling."""
    return min(BALL_MAX_SPEED, BALL_SPEED + (level - 1) * 28.0)


def brick_rect(index: int) -> tuple[int, int, int, int]:
    """Top-left x/y plus width/height for one brick index (row-major)."""
    row, column = divmod(index, COLS)
    x = BRICK_LEFT + column * (BRICK_W + BRICK_GAP)
    y = BRICK_TOP + row * (BRICK_H + BRICK_GAP)
    return x, y, BRICK_W, BRICK_H


def set_paddle(state: State, x: float) -> State:
    """Move the paddle centre to x, clamped inside the walls."""
    x = max(PADDLE_W / 2, min(WIDTH - PADDLE_W / 2, float(x)))
    ball = state.ball if state.launched else (x, PADDLE_Y - BALL_RADIUS - 2)
    return replace(state, paddle_x=x, ball=ball)


def move_paddle(state: State, direction: str, dt: float) -> State:
    """Move the paddle for one frame of held input."""
    if direction not in (LEFT, RIGHT) or dt <= 0:
        return state
    step = PADDLE_SPEED * dt * (1 if direction == RIGHT else -1)
    return set_paddle(state, state.paddle_x + step)


def launch(state: State, rng: Random | None = None) -> State:
    """Release the ball from the paddle at a shallow upward angle."""
    if state.launched or state.over:
        return state
    speed = ball_speed(state.level)
    lean = rng.uniform(-0.45, 0.45) if rng is not None else 0.25
    vx = speed * lean
    vy = -sqrt(max(1.0, speed * speed - vx * vx))
    return replace(state, velocity=(vx, vy), launched=True)


def step(state: State, dt: float, rng: Random | None = None) -> State:
    """Advance the ball, resolving walls, the paddle, bricks and lost lives."""
    if state.over or not state.launched or dt <= 0:
        return state

    dt = min(dt, 0.05)
    speed = hypot(*state.velocity) or ball_speed(state.level)
    steps = max(1, min(MAX_SUBSTEPS, ceil(speed * dt / (BALL_RADIUS * 0.8))))
    slice_dt = dt / steps

    x, y = state.ball
    vx, vy = state.velocity
    paddle_x = state.paddle_x
    bricks = list(state.bricks)
    score = state.score
    lives = state.lives
    level = state.level

    for _ in range(steps):
        prev_x, prev_y = x, y
        x += vx * slice_dt
        y += vy * slice_dt

        if x < BALL_RADIUS:
            x = BALL_RADIUS
            vx = abs(vx)
        elif x > WIDTH - BALL_RADIUS:
            x = WIDTH - BALL_RADIUS
            vx = -abs(vx)

        if y < BALL_RADIUS:
            y = BALL_RADIUS
            vy = abs(vy)

        if _hits_paddle(x, y, vy, paddle_x):
            offset = max(-1.0, min(1.0, (x - paddle_x) / (PADDLE_W / 2)))
            new_speed = min(BALL_MAX_SPEED, hypot(vx, vy) + BALL_SPEED_STEP)
            angle = offset * radians(60)
            vx = new_speed * sin(angle)
            vy = -new_speed * cos(angle)
            y = PADDLE_Y - BALL_RADIUS

        hit = _brick_hit(bricks, x, y, prev_x, prev_y)
        if hit is not None:
            index, axis = hit
            bricks[index] = False
            row = index // COLS
            score += BRICK_POINTS * level + (ROWS - 1 - row)
            top = brick_rect(index)
            if axis == "x":
                if prev_x <= top[0] + BRICK_W / 2:
                    x = top[0] - BALL_RADIUS
                    vx = -abs(vx)
                else:
                    x = top[0] + BRICK_W + BALL_RADIUS
                    vx = abs(vx)
            else:
                if prev_y <= top[1] + BRICK_H / 2:
                    y = top[1] - BALL_RADIUS
                    vy = -abs(vy)
                else:
                    y = top[1] + BRICK_H + BALL_RADIUS
                    vy = abs(vy)

        if y - BALL_RADIUS > HEIGHT:
            lives -= 1
            if lives <= 0:
                return replace(
                    state,
                    ball=(x, y),
                    velocity=(vx, vy),
                    bricks=tuple(bricks),
                    score=score,
                    lives=0,
                    level=level,
                    launched=False,
                    over=True,
                    ticks=state.ticks + 1,
                )
            return replace(
                state,
                ball=(paddle_x, PADDLE_Y - BALL_RADIUS - 2),
                velocity=(0.0, 0.0),
                bricks=tuple(bricks),
                score=score,
                lives=lives,
                level=level,
                launched=False,
                ticks=state.ticks + 1,
            )

    if not any(bricks):
        level += 1
        return replace(
            state,
            ball=(paddle_x, PADDLE_Y - BALL_RADIUS - 2),
            velocity=(0.0, 0.0),
            bricks=(True,) * (COLS * ROWS),
            score=score + LEVEL_BONUS * level,
            lives=lives,
            level=level,
            launched=False,
            ticks=state.ticks + 1,
        )

    return replace(
        state,
        ball=(x, y),
        velocity=(vx, vy),
        bricks=tuple(bricks),
        score=score,
        lives=lives,
        level=level,
        ticks=state.ticks + 1,
    )


# --- collision helpers -------------------------------------------------------


def _hits_paddle(x: float, y: float, vy: float, paddle_x: float) -> bool:
    if vy <= 0:
        return False
    if y + BALL_RADIUS < PADDLE_Y or y > PADDLE_Y + PADDLE_H:
        return False
    return paddle_x - PADDLE_W / 2 - BALL_RADIUS <= x <= paddle_x + PADDLE_W / 2 + BALL_RADIUS


def _brick_hit(
    bricks: list[bool],
    x: float,
    y: float,
    prev_x: float,
    prev_y: float,
) -> tuple[int, str] | None:
    """First brick the ball overlaps, plus the axis to reflect on."""
    for index, alive in enumerate(bricks):
        if not alive:
            continue
        left, top, width, height = brick_rect(index)
        if not _circle_touches_rect(x, y, left, top, width, height):
            continue

        overlap_x = min(x + BALL_RADIUS, left + width) - max(x - BALL_RADIUS, left)
        overlap_y = min(y + BALL_RADIUS, top + height) - max(y - BALL_RADIUS, top)
        if prev_y + BALL_RADIUS <= top or prev_y - BALL_RADIUS >= top + height:
            return index, "y"
        if prev_x + BALL_RADIUS <= left or prev_x - BALL_RADIUS >= left + width:
            return index, "x"
        return index, "x" if overlap_x < overlap_y else "y"
    return None


def _circle_touches_rect(
    x: float,
    y: float,
    left: float,
    top: float,
    width: float,
    height: float,
) -> bool:
    nearest_x = min(max(x, left), left + width)
    nearest_y = min(max(y, top), top + height)
    return (x - nearest_x) ** 2 + (y - nearest_y) ** 2 <= BALL_RADIUS**2
