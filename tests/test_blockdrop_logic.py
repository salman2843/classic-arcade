"""Block Drop rules: movement, rotation, locks, line clears and scoring."""

from dataclasses import replace
from random import Random

import pytest

from games.blockdrop import logic
from games.blockdrop.constants import (
    COLS,
    HARD_DROP_POINTS,
    LINE_SCORES,
    MIN_GRAVITY,
    ROWS,
    SOFT_DROP_POINTS,
)


def bottom_row_gap(column: int = 5) -> tuple[int, ...]:
    board = [0] * (COLS * ROWS)
    for c in range(COLS):
        board[(ROWS - 1) * COLS + c] = 1
    board[(ROWS - 1) * COLS + column] = 0
    return tuple(board)


def test_new_state_has_a_piece_and_a_complete_bag():
    state = logic.new_state(Random(1))

    assert state.kind in range(7)
    assert len(logic.piece_cells(state)) == 4
    assert not state.over
    assert state.score == 0
    assert state.lines == 0
    assert state.level == 1
    assert len(set((state.kind, *state.bag))) == 7
    assert state.next_kind in state.bag


def test_pieces_stop_at_both_walls():
    state = logic.new_state(Random(2))

    for _ in range(12):
        state = logic.try_move(state, -1, 0)
    columns = [column for column, _ in logic.piece_cells(state)]
    assert min(columns) == 0
    assert state.x == logic.try_move(state, -1, 0).x

    for _ in range(20):
        state = logic.try_move(state, 1, 0)
    columns = [column for column, _ in logic.piece_cells(state)]
    assert max(columns) == COLS - 1
    assert state.x == logic.try_move(state, 1, 0).x


def test_rotation_changes_the_shape_without_leaving_the_board():
    state = replace(logic.new_state(Random(3)), kind=0, rotation=0, x=0, y=4)

    rotated = logic.rotate(state)

    assert rotated.rotation == 1
    assert logic.shape_cells(0, 1) != logic.shape_cells(0, 0)
    for column, row in logic.piece_cells(rotated):
        assert 0 <= column < COLS
        assert 0 <= row < ROWS


def test_gravity_falls_one_row_and_soft_drop_scores():
    state = logic.new_state(Random(4))
    y = state.y

    fallen = logic.gravity(state, Random(4))
    assert fallen.y == y + 1
    assert fallen.score == state.score

    dropped = logic.soft_drop(state, Random(4))
    assert dropped.y == y + 1
    assert dropped.score == state.score + SOFT_DROP_POINTS


def test_hard_drop_scores_two_per_row_and_locks_the_piece():
    state = logic.new_state(Random(5))
    distance = logic.ghost_y(state) - state.y

    after = logic.hard_drop(state, Random(5))

    assert after.score == HARD_DROP_POINTS * distance
    assert sum(cell != logic.EMPTY for cell in after.board) == 4
    assert after.kind in range(7)
    assert not after.over


def test_clear_lines_removes_a_full_row_and_drops_the_rows_above():
    board = [0] * (COLS * ROWS)
    for c in range(COLS):
        board[(ROWS - 1) * COLS + c] = 1
    for c in range(COLS - 1):
        board[(ROWS - 2) * COLS + c] = 2

    cleared_board, cleared = logic.clear_lines(tuple(board))

    assert cleared == 1
    assert cleared_board[:COLS] == (0,) * COLS
    assert cleared_board[(ROWS - 1) * COLS :] == (2,) * (COLS - 1) + (0,)


def test_locking_a_line_scores_and_refills_the_row():
    state = replace(
        logic.new_state(Random(6)),
        board=bottom_row_gap(5),
        kind=0,
        rotation=1,
        x=3,
        y=16,
    )

    after = logic.lock(state, Random(6))

    assert after.lines == 1
    assert after.score == LINE_SCORES[1]
    assert after.kind in range(7)
    assert not after.over


def test_level_rises_every_ten_lines():
    state = replace(
        logic.new_state(Random(7)),
        board=bottom_row_gap(5),
        kind=0,
        rotation=1,
        x=3,
        y=16,
        lines=9,
    )

    after = logic.lock(state, Random(7))

    assert after.lines == 10
    assert after.level == 2


def test_a_blocked_spawn_ends_the_round():
    board = tuple(1 if (row + column) % 2 == 0 else 0 for row in range(ROWS) for column in range(COLS))
    state = replace(
        logic.new_state(Random(8)),
        board=board,
        kind=0,
        rotation=0,
        x=3,
        y=18,
    )

    after = logic.lock(state, Random(8))

    assert after.over


def test_gravity_speeds_up_but_stops_at_the_floor():
    assert logic.gravity_interval(2) < logic.gravity_interval(1)
    assert logic.gravity_interval(99) == pytest.approx(MIN_GRAVITY)


def test_ghost_row_is_the_lowest_legal_position():
    state = logic.new_state(Random(9))
    ghost = logic.ghost_y(state)

    assert ghost >= state.y
    assert not logic.collides(state.board, state.kind, state.rotation, state.x, ghost)
    assert logic.collides(state.board, state.kind, state.rotation, state.x, ghost + 1)
