"""Render showcase screenshots headlessly (also a visual smoke test).

    python tools/screenshots.py

Writes screenshots/snake.png, screenshots/tictactoe.png, screenshots/breakout.png,
screenshots/blockdrop.png and screenshots/2048.png. The scenes are real, only
the state is curated so the boards do not look empty.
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
from games.blockdrop import logic as blockdrop  # noqa: E402
from games.blockdrop.scene import build_scene as build_blockdrop  # noqa: E402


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


def blockdrop_shot(fonts: Fonts) -> pygame.Surface:
    surface = pygame.Surface((720, 720))
    scene = build_blockdrop(surface, fonts, HighScores())

    board = [blockdrop.EMPTY] * (blockdrop.COLS * blockdrop.ROWS)

    def put(row: int, column: int, kind: int) -> None:
        board[row * blockdrop.COLS + column] = kind + 1

    for column in range(8):
        put(19, column, (4, 4, 2, 2, 6, 0, 0, 0)[column])
    for column, kind in enumerate((3, 3, 5, 1, 1, 0, 0)):
        put(18, column, kind)
    for column, kind in enumerate((4, 4, 2)):
        put(17, column, kind)
    put(18, 7, 5)
    put(17, 7, 1)
    put(16, 0, 6)

    scene.state = blockdrop.State(
        board=tuple(board),
        kind=2,
        rotation=0,
        x=3,
        y=10,
        bag=(6, 0, 1, 3, 5, 4, 2),
        next_kind=6,
        score=2480,
        lines=14,
        level=2,
    )
    scene.best = 5120
    scene.time = 0.4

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
    pygame.image.save(blockdrop_shot(fonts), OUT / "blockdrop.png")
    pygame.image.save(game2048_shot(fonts), OUT / "2048.png")
    pygame.display.quit()
    print(f"wrote {OUT / 'tictactoe.png'}")
    print(f"wrote {OUT / 'snake.png'}")
    print(f"wrote {OUT / 'breakout.png'}")
    print(f"wrote {OUT / 'blockdrop.png'}")
    print(f"wrote {OUT / '2048.png'}")


if __name__ == "__main__":
    main()
