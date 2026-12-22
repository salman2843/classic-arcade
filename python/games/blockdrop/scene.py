"""Block Drop's pygame scene: falling pieces, the board and the score panel."""

from __future__ import annotations

import random

import pygame

from arcade import theme
from arcade.actions import Action
from arcade.scene import BaseScene

from . import logic
from .constants import (
    BOARD_X,
    BOARD_Y,
    CELL,
    COLS,
    LINES_PER_LEVEL,
    ROWS,
)

BEST_KEY = "blockdrop.best"

PIECE_COLORS = (
    theme.CYAN,
    theme.YELLOW,
    (167, 139, 250),
    theme.MINT,
    theme.CORAL,
    (96, 165, 250),
    (251, 146, 60),
)

SIDE_X = 530
SIDE_W = 160


def build_scene(screen: pygame.Surface, fonts: theme.Fonts, scores) -> "BlockDropScene":
    return BlockDropScene(screen, fonts, scores)


class BlockDropScene(BaseScene):
    slug = "blockdrop"
    title = "Block Drop"

    def __init__(self, screen: pygame.Surface, fonts: theme.Fonts, scores) -> None:
        super().__init__(screen, fonts, scores)
        self.rng = random.Random()
        self.reset()

    # --- setup -------------------------------------------------------------

    def reset(self) -> None:
        super().reset()
        self.state = logic.new_state(self.rng)
        self.best = int(self.scores.get(BEST_KEY, 0))
        self.new_best = False
        self._drop_timer = 0.0

    # --- input -------------------------------------------------------------

    def on_action(self, action: Action) -> None:
        if action is Action.LEFT:
            self._apply(logic.try_move(self.state, -1, 0))
        elif action is Action.RIGHT:
            self._apply(logic.try_move(self.state, 1, 0))
        elif action is Action.UP:
            self._apply(logic.rotate(self.state))
        elif action is Action.DOWN:
            self._apply(logic.soft_drop(self.state, self.rng))
        elif action is Action.ACTION:
            self._apply(logic.hard_drop(self.state, self.rng))

    def _apply(self, state: logic.State) -> None:
        self.state = state
        self._drop_timer = logic.gravity_interval(state.level)
        if state.over and not self.finished:
            self._end_round()

    # --- simulation --------------------------------------------------------

    def tick(self, dt: float) -> None:
        if self.finished or self.state.over:
            return

        self._drop_timer -= dt
        steps = 0
        while self._drop_timer <= 0 and not self.state.over and steps < 4:
            self.state = logic.gravity(self.state, self.rng)
            self._drop_timer += logic.gravity_interval(self.state.level)
            steps += 1

        if self.state.over and not self.finished:
            self._end_round()

    def _end_round(self) -> None:
        if self.state.score > self.best:
            self.best = self.state.score
            self.scores.set(BEST_KEY, self.best)
            self.new_best = True
        self.finish()

    # --- rendering ---------------------------------------------------------

    def render(self, surface: pygame.Surface) -> None:
        surface.fill(theme.BG)
        self._draw_board(surface)
        self._draw_side(surface)
        if self.state.over:
            self._draw_game_over(surface)

    def _draw_board(self, surface: pygame.Surface) -> None:
        frame = pygame.Rect(BOARD_X - 10, BOARD_Y - 10, COLS * CELL + 20, ROWS * CELL + 20)
        theme.panel(surface, frame, color=theme.BOARD, radius=14)

        for column in range(1, COLS):
            x = BOARD_X + column * CELL
            pygame.draw.line(
                surface, theme.GRID, (x, BOARD_Y), (x, BOARD_Y + ROWS * CELL)
            )
        for row in range(1, ROWS):
            y = BOARD_Y + row * CELL
            pygame.draw.line(
                surface, theme.GRID, (BOARD_X, y), (BOARD_X + COLS * CELL, y)
            )

        for index, value in enumerate(self.state.board):
            if not value:
                continue
            row, column = divmod(index, COLS)
            self._draw_cell(surface, column, row, PIECE_COLORS[value - 1])

        if self.state.over or self.state.kind < 0:
            return

        ghost_row = logic.ghost_y(self.state)
        ghost_color = theme.lerp_color(PIECE_COLORS[self.state.kind], theme.BG, 0.62)
        for column, row in logic.shape_cells(self.state.kind, self.state.rotation):
            rect = self._rect(self.state.x + column, ghost_row + row)
            pygame.draw.rect(surface, ghost_color, rect, width=2, border_radius=5)

        color = PIECE_COLORS[self.state.kind]
        for column, row in logic.shape_cells(self.state.kind, self.state.rotation):
            self._draw_cell(surface, self.state.x + column, self.state.y + row, color)

    def _draw_cell(
        self,
        surface: pygame.Surface,
        column: int,
        row: int,
        color: tuple[int, int, int],
    ) -> None:
        if not 0 <= column < COLS or not 0 <= row < ROWS:
            return
        rect = self._rect(column, row).inflate(-3, -3)
        pygame.draw.rect(surface, color, rect, border_radius=5)
        pygame.draw.rect(
            surface,
            theme.lerp_color(color, (255, 255, 255), 0.35),
            rect,
            width=1,
            border_radius=5,
        )

    def _rect(self, column: int, row: int) -> pygame.Rect:
        return pygame.Rect(
            BOARD_X + column * CELL,
            BOARD_Y + row * CELL,
            CELL,
            CELL,
        )

    def _draw_side(self, surface: pygame.Surface) -> None:
        panel = pygame.Rect(SIDE_X, BOARD_Y, SIDE_W, ROWS * CELL)
        theme.panel(surface, panel, color=theme.BOARD, radius=14)

        theme.text(
            surface,
            self.fonts,
            "BLOCK DROP",
            "small",
            theme.TEXT,
            center=(panel.centerx, BOARD_Y + 34),
        )

        theme.text(
            surface,
            self.fonts,
            "SCORE",
            "tiny",
            theme.MUTED,
            center=(panel.centerx, BOARD_Y + 84),
        )
        theme.text(
            surface,
            self.fonts,
            self.state.score,
            "h2",
            theme.TEXT,
            center=(panel.centerx, BOARD_Y + 118),
        )

        theme.text(
            surface,
            self.fonts,
            "LINES",
            "tiny",
            theme.MUTED,
            center=(panel.centerx, BOARD_Y + 168),
        )
        theme.text(
            surface,
            self.fonts,
            self.state.lines,
            "body",
            theme.TEXT,
            center=(panel.centerx, BOARD_Y + 196),
        )

        theme.text(
            surface,
            self.fonts,
            "LEVEL",
            "tiny",
            theme.MUTED,
            center=(panel.centerx, BOARD_Y + 236),
        )
        theme.text(
            surface,
            self.fonts,
            self.state.level,
            "body",
            theme.TEXT,
            center=(panel.centerx, BOARD_Y + 264),
        )

        theme.text(
            surface,
            self.fonts,
            "NEXT",
            "tiny",
            theme.MUTED,
            center=(panel.centerx, BOARD_Y + 314),
        )
        self._draw_next(surface, pygame.Rect(panel.centerx - 52, BOARD_Y + 338, 104, 104))

        theme.text(
            surface,
            self.fonts,
            "BEST",
            "tiny",
            theme.MUTED,
            center=(panel.centerx, BOARD_Y + 500),
        )
        theme.text(
            surface,
            self.fonts,
            self.best,
            "body",
            theme.TEXT,
            center=(panel.centerx, BOARD_Y + 528),
        )

        theme.text(
            surface,
            self.fonts,
            f"LEVEL UP EVERY {LINES_PER_LEVEL} LINES",
            "tiny",
            theme.MUTED,
            center=(panel.centerx, BOARD_Y + 596),
        )

    def _draw_next(self, surface: pygame.Surface, box: pygame.Rect) -> None:
        theme.panel(surface, box, color=theme.BG, radius=10)
        if self.state.next_kind < 0:
            return

        cells = logic.shape_cells(self.state.next_kind, 0)
        min_x = min(column for column, _ in cells)
        max_x = max(column for column, _ in cells)
        min_y = min(row for _, row in cells)
        max_y = max(row for _, row in cells)
        cell = 20
        width = (max_x - min_x + 1) * cell
        height = (max_y - min_y + 1) * cell
        origin_x = box.centerx - width // 2 - min_x * cell
        origin_y = box.centery - height // 2 - min_y * cell
        color = PIECE_COLORS[self.state.next_kind]

        for column, row in cells:
            rect = pygame.Rect(origin_x + column * cell, origin_y + row * cell, cell, cell)
            rect = rect.inflate(-2, -2)
            pygame.draw.rect(surface, color, rect, border_radius=4)

    def _draw_game_over(self, surface: pygame.Surface) -> None:
        theme.overlay(surface, 192)
        cx, cy = self.width // 2, self.height // 2

        theme.text(surface, self.fonts, "GAME OVER", "h1", theme.CORAL, center=(cx, cy - 96))
        theme.text(surface, self.fonts, f"SCORE {self.state.score}", "h2", theme.TEXT, center=(cx, cy - 26))
        theme.text(surface, self.fonts, f"BEST {self.best}", "body", theme.MUTED, center=(cx, cy + 18))
        if self.new_best:
            theme.text(surface, self.fonts, "NEW BEST", "small", theme.YELLOW, center=(cx, cy + 54))

        retry = pygame.Rect(0, 0, 224, 58)
        retry.center = (cx, cy + 120)
        theme.panel(surface, retry, color=theme.MINT_DARK, border=theme.MINT, radius=14, width=2)
        theme.text(surface, self.fonts, "RETRY", "h2", theme.WHITE, center=retry.center)

        theme.text(
            surface,
            self.fonts,
            "click the button or press R",
            "tiny",
            theme.MUTED,
            center=(cx, retry.bottom + 24),
        )
