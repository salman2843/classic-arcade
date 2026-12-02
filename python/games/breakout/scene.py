"""Breakout's pygame scene: steering, ball rendering and the score HUD."""

from __future__ import annotations

import math
import random

import pygame

from arcade import theme
from arcade.actions import Action
from arcade.scene import BaseScene

from . import logic
from .constants import (
    BALL_RADIUS,
    COLS,
    HEIGHT,
    PADDLE_H,
    PADDLE_W,
    PADDLE_Y,
    WIDTH,
)

BEST_KEY = "breakout.best"
STEER_WINDOW = 0.18  # seconds a single tap keeps the paddle moving

ROW_COLORS = (
    theme.CORAL,
    theme.YELLOW,
    theme.MINT,
    theme.CYAN,
    (167, 139, 250),
    (244, 114, 182),
)


def build_scene(screen: pygame.Surface, fonts: theme.Fonts, scores) -> "BreakoutScene":
    return BreakoutScene(screen, fonts, scores)


class BreakoutScene(BaseScene):
    slug = "breakout"
    title = "Breakout"

    def __init__(self, screen: pygame.Surface, fonts: theme.Fonts, scores) -> None:
        super().__init__(screen, fonts, scores)
        self.rng = random.Random()
        self._steer = 0
        self._steer_until = 0.0
        self.reset()

    # --- setup -------------------------------------------------------------

    def reset(self) -> None:
        super().reset()
        self.state = logic.new_state()
        self.best = int(self.scores.get(BEST_KEY, 0))
        self.new_best = False
        self._steer = 0
        self._steer_until = 0.0

    # --- input -------------------------------------------------------------

    def on_action(self, action: Action) -> None:
        if action is Action.LEFT:
            self._start_steer(-1)
        elif action is Action.RIGHT:
            self._start_steer(1)
        elif action is Action.HALT:
            self._steer = 0
        elif action is Action.ACTION:
            self.state = logic.launch(self.state, self.rng)

    def _start_steer(self, direction: int) -> None:
        self._steer = direction
        self._steer_until = self.time + STEER_WINDOW

    def on_pointer(self, x: int, y: int) -> None:
        """Tap where the paddle should go; the first tap also serves the ball."""
        self.state = logic.set_paddle(self.state, x)
        if not self.state.launched:
            self.state = logic.launch(self.state, self.rng)

    # --- simulation --------------------------------------------------------

    def tick(self, dt: float) -> None:
        dt = min(max(dt, 0.0), 0.05)
        if self._steer and self.time < self._steer_until:
            direction = logic.LEFT if self._steer < 0 else logic.RIGHT
            self.state = logic.move_paddle(self.state, direction, dt)
        self.state = logic.step(self.state, dt, self.rng)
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

        theme.text(surface, self.fonts, f"SCORE {self.state.score}", "small", theme.MUTED, topleft=(28, 34))
        theme.text(surface, self.fonts, f"LEVEL {self.state.level}", "small", theme.MUTED, center=(WIDTH // 2, 43))
        theme.text(surface, self.fonts, f"LIVES {self.state.lives}", "small", theme.MUTED, topright=(WIDTH - 28, 34))

        for index, alive in enumerate(self.state.bricks):
            if not alive:
                continue
            row, _ = divmod(index, COLS)
            rect = pygame.Rect(*logic.brick_rect(index))
            color = ROW_COLORS[row % len(ROW_COLORS)]
            pygame.draw.rect(surface, color, rect, border_radius=5)
            pygame.draw.rect(
                surface,
                theme.lerp_color(color, (255, 255, 255), 0.35),
                rect,
                width=1,
                border_radius=5,
            )

        paddle = pygame.Rect(
            round(self.state.paddle_x - PADDLE_W / 2),
            PADDLE_Y,
            PADDLE_W,
            PADDLE_H,
        )
        pygame.draw.rect(surface, theme.MINT, paddle, border_radius=8)
        pygame.draw.rect(surface, (190, 255, 228), paddle.inflate(-8, -10), border_radius=4)

        self._draw_ball(surface)

        if not self.state.launched and not self.state.over:
            alpha = 130 + int(110 * (0.5 + 0.5 * math.sin(self.time * 4.0)))
            theme.text(
                surface,
                self.fonts,
                "TAP OR PRESS SPACE TO LAUNCH",
                "small",
                theme.MUTED,
                center=(WIDTH // 2, PADDLE_Y - 74),
                alpha=alpha,
            )

        if self.state.over:
            self._draw_game_over(surface)

    def _draw_ball(self, surface: pygame.Surface) -> None:
        x, y = (round(value) for value in self.state.ball)
        glow = pygame.Surface((BALL_RADIUS * 6, BALL_RADIUS * 6), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*theme.CYAN, 60), (BALL_RADIUS * 3, BALL_RADIUS * 3), BALL_RADIUS * 3)
        surface.blit(glow, (x - BALL_RADIUS * 3, y - BALL_RADIUS * 3))
        pygame.draw.circle(surface, theme.WHITE, (x, y), BALL_RADIUS)
        pygame.draw.circle(surface, theme.CYAN, (x, y), BALL_RADIUS - 3)

    def _draw_game_over(self, surface: pygame.Surface) -> None:
        theme.overlay(surface, 192)
        cx, cy = WIDTH // 2, HEIGHT // 2

        theme.text(surface, self.fonts, "GAME OVER", "h1", theme.CORAL, center=(cx, cy - 92))
        theme.text(surface, self.fonts, f"SCORE {self.state.score}", "h2", theme.TEXT, center=(cx, cy - 22))
        theme.text(surface, self.fonts, f"BEST {self.best}", "body", theme.MUTED, center=(cx, cy + 22))
        if self.new_best:
            theme.text(surface, self.fonts, "NEW BEST", "small", theme.YELLOW, center=(cx, cy + 58))

        retry = pygame.Rect(0, 0, 224, 58)
        retry.center = (cx, cy + 122)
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
