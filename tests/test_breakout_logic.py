"""Breakout rules: paddle, walls, bricks, lives, levels and scoring."""

from dataclasses import replace
from math import hypot
from random import Random

import pytest

from games.breakout import logic
from games.breakout.constants import (
    BALL_RADIUS,
    BRICK_POINTS,
    COLS,
    LEVEL_BONUS,
    PADDLE_H,
    PADDLE_W,
    PADDLE_Y,
    ROWS,
    START_LIVES,
    WIDTH,
)


def launched(**changes) -> logic.State:
    base = replace(logic.new_state(), launched=True)
    return replace(base, **changes)


def test_new_state_is_a_full_wall_with_three_lives():
    state = logic.new_state()

    assert state.lives == START_LIVES
    assert state.level == 1
    assert state.score == 0
    assert not state.launched
    assert not state.over
    assert all(state.bricks)
    assert len(state.bricks) == COLS * ROWS
    assert state.ball[1] == PADDLE_Y - BALL_RADIUS - 2


def test_launch_sends_the_ball_upward():
    state = logic.launch(logic.new_state(), Random(4))

    assert state.launched
    assert state.velocity[1] < 0
    assert hypot(*state.velocity) == pytest.approx(logic.ball_speed(1))


def test_launch_is_ignored_while_the_ball_is_live():
    state = launched(velocity=(10.0, -200.0))

    assert logic.launch(state, Random(1)) is state


def test_move_paddle_is_clamped_inside_the_walls():
    state = logic.move_paddle(logic.new_state(), logic.LEFT, 5.0)

    assert state.paddle_x == PADDLE_W / 2
    assert state.ball[0] == state.paddle_x

    state = logic.move_paddle(state, logic.RIGHT, 5.0)
    assert state.paddle_x == WIDTH - PADDLE_W / 2


def test_attached_ball_follows_a_repositioned_paddle():
    state = logic.set_paddle(logic.new_state(), 120)

    assert state.paddle_x == 120
    assert state.ball[0] == 120


def test_ball_bounces_off_the_side_walls():
    left = launched(ball=(BALL_RADIUS + 1, 400), velocity=(-300.0, 0.0))
    after_left = logic.step(left, 1 / 60)
    assert after_left.velocity[0] > 0

    right = launched(ball=(WIDTH - BALL_RADIUS - 1, 400), velocity=(300.0, 0.0))
    after_right = logic.step(right, 1 / 60)
    assert after_right.velocity[0] < 0


def test_ball_bounces_off_the_ceiling():
    state = launched(ball=(400, BALL_RADIUS + 1), velocity=(0.0, -300.0))

    after = logic.step(state, 1 / 60)

    assert after.velocity[1] > 0


def test_paddle_sends_the_ball_back_up():
    state = launched(
        ball=(WIDTH / 2, PADDLE_Y - BALL_RADIUS - 1),
        velocity=(0.0, 300.0),
        paddle_x=WIDTH / 2,
    )

    after = logic.step(state, 1 / 60)

    assert after.velocity[1] < 0
    assert after.ball[1] == PADDLE_Y - BALL_RADIUS


def test_hitting_the_paddle_off_centre_steers_the_ball():
    state = launched(
        ball=(WIDTH / 2 + 46, PADDLE_Y - BALL_RADIUS - 1),
        velocity=(0.0, 300.0),
        paddle_x=WIDTH / 2,
    )

    after = logic.step(state, 1 / 60)

    assert after.velocity[1] < 0
    assert after.velocity[0] > 0


def test_a_brick_is_destroyed_and_scores_by_row():
    bricks = tuple(index in (0, 1) for index in range(COLS * ROWS))
    left, top, _, height = logic.brick_rect(0)
    state = launched(
        ball=(left + 30, top + height + BALL_RADIUS - 1),
        velocity=(0.0, -300.0),
        bricks=bricks,
    )

    after = logic.step(state, 1 / 60)

    assert not after.bricks[0]
    assert after.bricks[1]
    assert after.score == BRICK_POINTS + (ROWS - 1)


def test_losing_the_ball_costs_a_life_and_reattaches():
    state = launched(ball=(WIDTH / 2, 760), velocity=(0.0, 300.0), lives=2)

    after = logic.step(state, 1 / 60)

    assert after.lives == 1
    assert not after.launched
    assert not after.over
    assert after.ball == (state.paddle_x, PADDLE_Y - BALL_RADIUS - 2)


def test_losing_the_last_life_ends_the_round():
    state = launched(ball=(WIDTH / 2, 760), velocity=(0.0, 300.0), lives=1)

    after = logic.step(state, 1 / 60)

    assert after.lives == 0
    assert after.over
    assert not after.launched


def test_clearing_the_wall_advances_a_level_and_refills_it():
    bricks = tuple(index == 0 for index in range(COLS * ROWS))
    left, top, _, height = logic.brick_rect(0)
    state = launched(
        ball=(left + 30, top + height + BALL_RADIUS - 1),
        velocity=(0.0, -300.0),
        bricks=bricks,
    )

    after = logic.step(state, 1 / 60)

    assert after.level == 2
    assert all(after.bricks)
    assert after.score == BRICK_POINTS + (ROWS - 1) + LEVEL_BONUS * 2
    assert not after.launched
    assert not after.over


def test_an_unlaunched_ball_is_not_simulated():
    state = logic.new_state()

    assert logic.step(state, 1 / 60) is state


def test_state_ticks_advance_once_per_step():
    state = launched(ball=(400, 400), velocity=(100.0, 100.0))

    after = logic.step(state, 1 / 60)

    assert after.ticks == state.ticks + 1

def test_a_ball_already_past_the_paddle_is_not_saved():
    state = launched(
        ball=(WIDTH / 2, PADDLE_Y + PADDLE_H + 2),
        velocity=(0.0, 300.0),
        paddle_x=WIDTH / 2,
    )

    after = logic.step(state, 0.05)

    assert after.velocity[1] > 0
    assert after.lives == state.lives
