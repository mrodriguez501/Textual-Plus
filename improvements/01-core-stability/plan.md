# Core Stability Plan

## Goal

Make the application reliable enough that the main shell, file tree, editor, and terminal can stay running during normal use without crashes, lockups, or silent failure.

## Why This Matters

The current repository behaves like a functional prototype, but the terminal renderer is unstable, lifecycle behavior is loosely managed, and dependency compatibility is not locked down. Stability work is the prerequisite for every other improvement.

## Scope

- Fix terminal rendering failures under the current Textual and Python stack.
- Define supported Python, OS, shell, and dependency versions.
- Harden startup, shutdown, resize, and background thread behavior.
- Ensure UI actions fail visibly and safely instead of crashing.

## Implementation Plan

1. Audit crash paths in terminal rendering, PTY startup, file access, clipboard access, and watcher startup.
2. Reproduce and fix the current terminal render failures until the existing tests pass consistently.
3. Introduce guard rails around all app actions so exceptions do not bubble into the event loop unhandled.
4. Make startup idempotent for terminal, watcher, and editor initialization.
5. Make shutdown deterministic for PTY sessions, worker threads, and filesystem observers.
6. Pin dependency ranges and document the supported runtime matrix.
7. Add smoke tests for startup, workspace open, terminal start, resize, and quit.

## Concrete Changes

- Add a safe action wrapper for app-level commands.
- Add component lifecycle hooks with explicit `start`, `stop`, `dispose`, and `recover` semantics.
- Normalize status reporting for recoverable errors.
- Add a compatibility section to the docs and test matrix.

## Deliverables

- Green baseline test suite.
- Stable startup and shutdown behavior.
- No known crash when opening the app and using the terminal pane.
- Clear supported-version policy in project metadata or docs.

## Risks

- Textual internals may have shifted enough that a terminal renderer rewrite is cheaper than patching the current one.
- PTY behavior may differ between macOS and Linux and must be tested on both.

## Definition Of Done

- Existing failures are fixed.
- Repeated launch and quit cycles do not leave hanging threads or broken PTY processes.
- A renderer or watcher failure no longer takes down the whole app.
