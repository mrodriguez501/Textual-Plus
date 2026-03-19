# Terminal Robustness Plan

## Goal

Turn the terminal from a prototype PTY view into a resilient component that can fail gracefully without destabilizing the rest of the TUI.

## Why This Matters

The terminal is currently the weakest subsystem. It combines PTY lifecycle, ANSI parsing, rendering, scrolling, and app shortcuts inside one path. If this component is unstable, the entire app feels unstable.

## Scope

- Terminal rendering reliability.
- PTY lifecycle management.
- Terminal state model.
- Fallback behavior when terminal rendering or shell startup fails.

## Implementation Plan

1. Separate terminal concerns into session management, screen model, renderer, and widget adapter layers.
2. Define explicit terminal states: starting, active, exited, crashed, degraded.
3. Replace or harden the renderer so it always emits style-safe output for the active Textual version.
4. Add a degraded mode that still shows recent output and exit status if live rendering fails.
5. Improve key translation, paste handling, resize handling, and scroll-follow behavior.
6. Add shell startup validation and visible error messages when the shell cannot launch.
7. Add focused tests for terminal startup, output ingestion, scrollback, tab switching, resize, exit, and degraded mode.

## Concrete Changes

- Introduce `terminal/session.py`, `terminal/model.py`, `terminal/renderer.py`, and `terminal/widget.py` style boundaries.
- Stop routing PTY failures directly into the UI tree.
- Preserve terminal availability per tab even if one tab crashes.
- Add per-terminal status and restart support.

## Deliverables

- Stable terminal rendering.
- Clear terminal lifecycle and failure states.
- A degraded-but-usable terminal pane instead of a hard crash.
- Broader integration coverage.

## Risks

- Rich ANSI and Textual rendering APIs may require a deeper redesign than a small fix.
- Terminal correctness can vary by shell and environment.

## Definition Of Done

- A broken terminal tab does not freeze the editor or file tree.
- Terminal failures are visible, logged, and recoverable.
