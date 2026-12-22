// Input plumbing: keyboard, canvas taps and on-screen buttons all end up as the
// same string actions ("left", "pause", …) inside Python's InputQueue.
//
// Directional inputs repeat while held, which is what makes the Breakout paddle
// glide and Block Drop pieces slide. Releasing them sends "halt" so the paddle
// stops immediately; turn-based games simply ignore both the repeats and the
// halt. Up is deliberately not repeated: it rotates Block Drop pieces once per
// key press.

import { pointerDown } from "./loader.js";

const KEY_ACTIONS = {
  arrowleft: "left",
  arrowright: "right",
  arrowup: "up",
  arrowdown: "down",
  a: "left",
  d: "right",
  w: "up",
  s: "down",
  " ": "action",
  enter: "action",
  p: "pause",
  r: "restart",
  escape: "escape",
};

const HOLD_ACTIONS = new Set(["left", "right", "down"]);
const REPEAT_MS = 60;

let send = null;
let listening = false;
let repeatTimer = null;
const heldKeys = new Map();   // keyboard key -> action
const heldPointers = new Set(); // actions held by on-screen buttons

function heldActions() {
  return new Set([...heldKeys.values(), ...heldPointers]);
}

function startRepeat() {
  if (repeatTimer !== null) return;
  repeatTimer = window.setInterval(() => {
    if (!send) return;
    for (const action of heldActions()) send(action);
  }, REPEAT_MS);
}

function stopRepeatIfIdle() {
  if (heldKeys.size || heldPointers.size) return;
  if (repeatTimer !== null) {
    window.clearInterval(repeatTimer);
    repeatTimer = null;
  }
}

function haltIfIdle() {
  if (heldKeys.size || heldPointers.size) return;
  if (send) send("halt");
  stopRepeatIfIdle();
}

function onKeyDown(event) {
  if (!send) return;
  const key = event.key.toLowerCase();
  const action = KEY_ACTIONS[key];
  if (!action) return;
  event.preventDefault();
  if (event.repeat) return; // our own timer drives held repeats

  send(action);
  if (HOLD_ACTIONS.has(action)) {
    heldKeys.set(key, action);
    startRepeat();
  }
}

function onKeyUp(event) {
  const key = event.key.toLowerCase();
  if (!heldKeys.has(key)) return;
  heldKeys.delete(key);
  haltIfIdle();
}

function clearHeld() {
  const wasHeld = heldKeys.size > 0 || heldPointers.size > 0;
  heldKeys.clear();
  heldPointers.clear();
  if (wasHeld && send) send("halt");
  stopRepeatIfIdle();
}

/**
 * Enable every input source while a game page is open.
 * @param {(action: string) => void} handler
 */
export function enableControls(handler) {
  send = handler;
  if (listening) return;
  listening = true;
  window.addEventListener("keydown", onKeyDown);
  window.addEventListener("keyup", onKeyUp);
  window.addEventListener("pointerup", releasePointers);
  window.addEventListener("pointercancel", releasePointers);
  window.addEventListener("blur", clearHeld);
}

/** Detach keyboard handling when the page goes away (listeners would pile up otherwise). */
export function disableControls() {
  clearHeld();
  send = null;
  if (!listening) return;
  listening = false;
  window.removeEventListener("keydown", onKeyDown);
  window.removeEventListener("keyup", onKeyUp);
  window.removeEventListener("pointerup", releasePointers);
  window.removeEventListener("pointercancel", releasePointers);
  window.removeEventListener("blur", clearHeld);
}

/** Convert a pointer position on the scaled canvas into 720x720 game coordinates. */
function canvasPoint(canvas, event) {
  const rect = canvas.getBoundingClientRect();
  const x = ((event.clientX - rect.left) / rect.width) * canvas.width;
  const y = ((event.clientY - rect.top) / rect.height) * canvas.height;
  return { x, y };
}

// --- canvas taps: tic-tac-toe and Breakout use these -------------------------

const canvas = document.getElementById("canvas");
if (canvas) {
  canvas.addEventListener("pointerdown", (event) => {
    if (!send) return;
    event.preventDefault();
    canvas.focus({ preventScroll: true });
    const { x, y } = canvasPoint(canvas, event);
    pointerDown(x, y);
  });
}

// --- on-screen buttons: same actions as the keyboard -------------------------

function releasePointers() {
  if (!heldPointers.size) return;
  heldPointers.clear();
  haltIfIdle();
}

for (const button of document.querySelectorAll("[data-action]")) {
  button.addEventListener("pointerdown", (event) => {
    if (!send) return;
    event.preventDefault();
    const action = button.dataset.action;
    send(action);
    if (HOLD_ACTIONS.has(action)) {
      heldPointers.add(action);
      startRepeat();
    }
  });
}
