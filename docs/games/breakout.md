# Breakout

Clear a wall of bricks with a ball and a paddle. Lose the ball and you lose a
life; clear the wall and the next level is faster. The ball is integrated in
sub-steps so a slow frame cannot tunnel through anything.

![Breakout part-way through a level](../../screenshots/breakout.png)

- Page: `/breakout/` (`breakout/index.html`).
- Controls: **left/right arrows or A/D** move, **Space** launches,
  **P** pauses, **R** restarts, **Esc** returns to all games. On touch screens
  the buttons under the board do the same; tapping the canvas also places the
  paddle and launches.
- High score persists in `localStorage` under `classic-games.v1` →
  `breakout.best`.

Source: `python/games/breakout/` (`constants.py`, `logic.py`, `scene.py`).

## State

`State` is a frozen dataclass in logical 720×720 pixels:

| Field | Type | Meaning |
|---|---|---|
| `ball` | `tuple[float, float]` | Ball centre. |
| `velocity` | `tuple[float, float]` | Pixels per second. |
| `paddle_x` | `float` | Paddle centre. |
| `bricks` | `tuple[bool, ...]` | 54 cells, row-major; `True` is alive. |
| `score`, `lives`, `level` | `int` | Run status. |
| `launched` | `bool` | False while the ball rests on the paddle. |
| `over` | `bool` | True after the last life is lost. |
| `ticks` | `int` | Number of `step` calls that simulated anything. |

## Main functions — rules (`logic.py`)

| Function | What it does | Why it is shaped this way |
|---|---|---|
| `new_state()` | Full wall, three lives, ball on the paddle. | A single default constructor keeps tests short. |
| `launch(state, rng)` | Gives the resting ball an upward velocity. | The random lean is optional; tests pass `Random(seed)`. |
| `move_paddle(state, direction, dt)` | Moves and clamps the paddle. | Pure, so the scene never touches collision geometry. |
| `set_paddle(state, x)` | Jumps the paddle to a tapped x. | Shared with canvas taps. |
| `step(state, dt, rng)` | Advances the ball, bounces, scores, loses lives, levels up. | All the game rules live in one testable function. |
| `brick_rect(index)` | Top-left and size of a brick. | One source of truth for drawing and collision. |

### Sub-stepping

`step` divides `dt` so the ball never travels more than about
`BALL_RADIUS × 0.8` pixels per collision check (at most `MAX_SUBSTEPS = 8`).
Without that, a 10 fps frame would let the ball jump over a whole brick row.

### Collision order

1. **Walls** — clamp x to `[R, 720 - R]` and y to `[R, 720]`, flipping the
   matching velocity component.
2. **Paddle** — only while `vy > 0` and the ball overlaps the paddle band. The
   horizontal hit offset (`-1 … 1`) becomes an angle of up to 60° from vertical,
   and each hit adds `BALL_SPEED_STEP` up to `BALL_MAX_SPEED`.
3. **Bricks** — circle-vs-rect overlap. The reflection axis comes from the
   previous position when it was outside the brick; otherwise the smaller overlap
   wins. At most one brick per sub-step, and the ball is moved to the brick
   surface before bouncing.
4. **Floor** — below `HEIGHT` costs a life and reattaches the ball; the last life
   sets `over`.
5. **Clear** — when every brick is gone, `level` rises, the wall refills, and
   `LEVEL_BONUS × level` is added.

Scoring is `BRICK_POINTS × level + (rows below the hit brick)`, so lower rows are
worth slightly more.

## Scene (`scene.py`)

| Function | Responsibility |
|---|---|
| `build_scene(screen, fonts, scores)` | Factory used by `App.switch()`. |
| `BreakoutScene.reset()` | New state, reload the stored best score. |
| `BreakoutScene.on_action(action)` | Steer, launch, or handle `HALT` from a key release. |
| `BreakoutScene.on_pointer(x, y)` | Place the paddle at a tap and serve the ball. |
| `BreakoutScene.tick(dt)` | Moves the paddle while the steering window is open, then `logic.step`. |
| `BreakoutScene.render(surface)` | HUD, bricks, paddle, ball, launch hint, game-over card with a retry button. |

### Held input

`src/controls.js` repeats directional actions every 60 ms while a key or touch
button is held, and sends `halt` when it is released. The scene turns each action
into a 0.18 s steering window (`STEER_WINDOW`), so a single tap nudges the paddle
and holding it glides. `Action.HALT` closes the window immediately, so there is
no drift after letting go. Snake ignores both the repeats and the halt.

## Tuning and extensions

| Constant | File | Effect |
|---|---|---|
| `PADDLE_W`, `PADDLE_SPEED` | `constants.py` | Paddle size and glide speed. |
| `BALL_SPEED`, `BALL_MAX_SPEED`, `BALL_SPEED_STEP` | `constants.py` | Serve speed and how quickly rallies speed up. |
| `COLS`, `ROWS`, brick geometry | `constants.py` | Wall shape. |
| `START_LIVES`, `BRICK_POINTS`, `LEVEL_BONUS` | `constants.py` | Difficulty and scoring. |

Ideas that fit the split:

- **Multi-hit bricks** — store `int` hit points instead of `bool`, and decrement
  in the same place that currently clears the cell.
- **Power-ups** — falling tokens are another pure entity in `State`; the scene
  already has a per-frame `tick`.
- **Paddle drag** — add a `pointermove` hook to `src/controls.js` and a
  `pointer_move` export in `boot.py`; the Python side is just `set_paddle`.
