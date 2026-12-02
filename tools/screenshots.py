"""Render showcase screenshots headlessly (also a visual smoke test).

    python tools/screenshots.py

Writes screenshots/snake.png, screenshots/tictactoe.png, screenshots/breakout.png
and screenshots/2048.png. The scenes are real, only the state is curated so the
boards do not look empty.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
OUT = ROOT / "screenshots"

import pygame  # noqa: E402

from arcade.storage import HighScores  # noqa: E402
from arcade.theme import Fonts  # noqa: E402
from games.snake import logic as snake_logic  # noqa: E402
from games.snake.scene import build_scene as build_snake  # noqa: E402
from games.tictactoe import logic as ttt  # noqa: E402
from games.tictactoe.scene import build_scene as build_ttt  # noqa: E402
from games.twenty48 import logic as game2048  # noqa: E402
from games.twenty48.scene import build_scene as build_2048  # noqa: E402
from games.breakout import logic as breakout  # noqa: E402
from games.breakout.constants import COLS as BREAKOUT_COLS, ROWS as BREAKOUT_ROWS  # noqa: E402
from games.breakout.scene import build_scene as build_breakout  # noqa: E402


def tictactoe_shot(fonts: Fonts) -> pygame.Surface:
    surface = pygame.Surface((720, 720))
    scene = build_ttt(surface, fonts, HighScores())

    # A completed diagonal win for X, with believable counters.
    scene.board = (
        ttt.X, ttt.O, ttt.X,
        ttt.O, ttt.X, ttt.O,
        ttt.O, ttt.X, ttt.X,
    )
    scene.result = ttt.X
    scene.win_line = (0, 4, 8)
    scene.wins, scene.losses, scene.draws = 4, 1, 2
    scene.finished = True
    scene._finished_at = scene.time
    scene.time = 0.42  # part-way through the pulsing hint

    scene.draw(surface)
    return surface


def breakout_shot(fonts: Fonts) -> pygame.Surface:
    surface = pygame.Surface((720, 720))
    scene = build_breakout(surface, fonts, HighScores())

    bricks = [True] * (BREAKOUT_COLS * BREAKOUT_ROWS)
    for index in (0, 1, 2, 9, 10, 11, 18, 20, 27, 36, 44, 45):
        bricks[index] = False

    scene.state = breakout.State(
        ball=(452.0, 336.0),
        velocity=(215.0, -255.0),
        paddle_x=430.0,
        bricks=tuple(bricks),
        score=1840,
        lives=2,
        level=3,
        launched=True,
        ticks=58,
    )
    scene.best = 4120
    scene.time = 0.35

    scene.draw(surface)
    return surface


def game2048_shot(fonts: Fonts) -> pygame.Surface:
    surface = pygame.Surface((720, 720))
    scene = build_2048(surface, fonts, HighScores())

    scene.state = game2048.State(
        board=(
            2, 4, 8, 16,
            32, 64, 128, 256,
            512, 1024, 4, 8,
            16, 32, 64, 128,
        ),
        score=12840,
        ticks=42,
    )
    scene.best = 20480
    scene.time = 0.3

    scene.draw(surface)
    return surface


def snake_shot(fonts: Fonts) -> pygame.Surface:
    surface = pygame.Surface((720, 720))
    scene = build_snake(surface, fonts, HighScores())

    scene.state = snake_logic.SnakeState(
        body=(
            (0, 11), (21, 11), (20, 11), (19, 11), (18, 11), (17, 11),
            (16, 11), (16, 12), (16, 13), (17, 13), (18, 13), (19, 13),
        ),
        direction=snake_logic.RIGHT,
        food=(5, 7),
        score=90,
    )
    # Halfway through the tick that crossed the right seam: the head is drawn
    # leaving on the right and arriving on the left at the same time.
    scene._prev_body = scene.state.body[1:] + (scene.state.body[-1],)
    scene.timer.reset()
    scene.timer._accumulator = snake_logic.interval_for(scene.state.score) * 0.45
    scene.best = 120
    scene.time = 0.3

    scene.draw(surface)
    return surface


def main() -> None:
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_mode((720, 720))
    fonts = Fonts()

    OUT.mkdir(exist_ok=True)
    pygame.image.save(tictactoe_shot(fonts), OUT / "tictactoe.png")
    pygame.image.save(snake_shot(fonts), OUT / "snake.png")
    pygame.image.save(breakout_shot(fonts), OUT / "breakout.png")
    pygame.image.save(game2048_shot(fonts), OUT / "2048.png")
    pygame.display.quit()
    print(f"wrote {OUT / 'tictactoe.png'}")
    print(f"wrote {OUT / 'snake.png'}")
    print(f"wrote {OUT / 'breakout.png'}")
    print(f"wrote {OUT / '2048.png'}")


if __name__ == "__main__":
    main()
