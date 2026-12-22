# Block Drop

Stack falling tetrominoes, clear full rows and keep the board alive. Clearing
lines raises the level, which makes gravity faster. The game ends when a new
piece cannot fit at the top.

![Block Drop mid-game](../../screenshots/blockdrop.png)

- Page: `/block-drop/` (`block-drop/index.html`).
- Controls: **left/right arrows or A/D** move, **up/W** rotates, **down/S**
  soft-drops, **Space** hard-drops, **P** pauses, **R** restarts, **Esc** returns
  to all games. On touch screens the buttons under the board mirror those
  actions; holding left, right or down repeats.
- High score persists in `localStorage` under `classic-games.v1` →
  `blockdrop.best`.

Source: `python/games/blockdrop/` (`constants.py`, `logic.py`, `scene.py`).

## State

`State` is a frozen dataclass. The board is a row-major tuple of 200 integers:
`0` is empty and `1..7` is a settled cell from that piece kind.

| Field | Type | Meaning |
|---|---|---|
| `board` | `tuple[int, ...]` | 10 × 20 settled cells. |
| `kind` | `int` | Current piece kind, or `-1` when none. |
| `rotation` | `int` | `0..3`, clockwise. |
| `x`, `y` | `int` | Top-left of the piece's 4 × 4 box. |
| `bag` | `tuple[int, ...]` | Remaining pieces in the shuffled 7-bag. |
| `next_kind` | `int` | Piece shown in the NEXT preview. |
| `score`, `lines`, `level` | `int` | Run status. |
| `over` | `bool` | True when a spawn collides. |
| `ticks` | `int` | Successful moves, gravity steps and locks. |

## Main functions — rules (`logic.py`)

| Function | What it does | Why it is shaped this way |
|---|---|---|
| `new_state(rng)` | Empty board plus the first piece. | One default constructor; tests pass a seeded `Random`. |
| `shape_cells(kind, rotation)` | Four relative cells. | Shared by collision checks, drawing and the preview. |
| `try_move(state, dx, dy)` | Move one step if free. | The scene never touches collision geometry. |
| `rotate(state)` | Clockwise turn with wall kicks. | Tries small horizontal and upward offsets before giving up. |
| `gravity(state, rng)` | Automatic step, locking when blocked. | The only timed movement. |
| `soft_drop` / `hard_drop` | Player-driven down moves. | Soft scores 1/row, hard scores 2/row. |
| `clear_lines(board)` | Remove full rows and drop what is above. | Pure, easy to test with hand-built boards. |
| `lock(state, rng)` | Fix the piece, score, level up, spawn next. | One place where the board and score change after landing. |
| `ghost_y(state)` | Landing row for the current piece. | Used for the outline preview. |
| `gravity_interval(level)` | Seconds between automatic steps. | `max(0.08, 0.8 × 0.82^(level-1))`. |

### Pieces and rotation

Seven 4 × 4 matrices define the tetrominoes. Each `State` stores a kind and a
rotation index; `SHAPES` is built once at import by rotating those matrices
clockwise. The O piece keeps the same cells in every rotation.

### Locking, clearing and scoring

`lock` writes the piece into the board, calls `clear_lines`, then:

- adds `LINE_SCORES[cleared] × level` (`100`, `300`, `500`, `800`);
- increases `lines` and sets `level = 1 + lines // 10`;
- draws the next piece from a shuffled 7-bag. The bag is refilled and reshuffled
  when it runs out, so every seven pieces contain each shape once.

### Game over

After spawning, if the new piece overlaps the settled board, `over` becomes
`True`. The scene records the best score once and shows the game-over card.

## Scene (`scene.py`)

| Function | Responsibility |
|---|---|
| `build_scene(screen, fonts, scores)` | Factory used by `App.switch()`. |
| `BlockDropScene.reset()` | New board, reload `blockdrop.best`, clear the gravity timer. |
| `BlockDropScene.on_action(action)` | Move, rotate, soft-drop or hard-drop, then check for game over. |
| `BlockDropScene.tick(dt)` | Advances gravity at `gravity_interval(level)`. |
| `BlockDropScene.render(surface)` | Board, grid, settled cells, ghost piece, active piece, side panel and game-over card. |
| `_draw_game_over(surface)` | Overlay with score, best, NEW BEST and a RETRY button. |

`tick` caps a single frame at four gravity steps, so returning to a background
tab cannot lock a stack of pieces at once.

### Held input

`src/controls.js` repeats left, right and down every 60 ms while a key or touch
button is held and sends `halt` when the last one is released. Up is deliberately
not repeated: it rotates once per press. The scene ignores `halt`.

The game-over card is drawn on the canvas. Clicking the RETRY button (or pressing
R, or pressing Space) starts a fresh round; canvas taps respect the same 0.55 s
grace period as the other games.

## Tuning and extensions

| Constant | File | Effect |
|---|---|---|
| `COLS`, `ROWS`, `CELL` | `constants.py` | Board size and scale. |
| `BOARD_X`, `BOARD_Y` | `constants.py` | Canvas placement. |
| `BASE_GRAVITY`, `GRAVITY_DECAY`, `MIN_GRAVITY` | `constants.py` | Fall speed and level ramp. |
| `LINES_PER_LEVEL` | `constants.py` | Lines needed for the next level. |
| `LINE_SCORES` | `constants.py` | Points for clearing 1–4 lines. |
| `SOFT_DROP_POINTS`, `HARD_DROP_POINTS` | `constants.py` | Points per dropped row. |

Ideas that fit the split:

- **Hold queue** — store one spare kind in `State` and swap it on a new action.
- **Line-clear animation** — add `last_cleared` rows to `State` and flash them in
  the scene for a few frames.
- **Back-to-back and combo bonuses** — the lock step already knows how many
  lines and which level, so scoring changes stay in one function.
