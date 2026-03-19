# Observability And Error Handling Plan

## Goal

Add structured logging, centralized error handling, and user-visible recovery paths so failures are diagnosable and isolated.

## Why This Matters

The repository currently has almost no error-handling strategy and no logging story. For a component-oriented TUI, this is a major gap. If the tree, editor, or terminal fails, the app needs to log what happened, keep the rest of the UI responsive, and show the user what can still be done.

## Scope

- Logging.
- Exception capture.
- Fault isolation.
- User-visible error reporting.

## Implementation Plan

1. Introduce a logging service with structured records and component tags.
2. Define log destinations for development and normal app use.
3. Add centralized exception capture for app actions, background threads, watcher callbacks, and terminal callbacks.
4. Add per-component fault boundaries so the tree, editor, and terminal can fail independently.
5. Add a lightweight in-app error surface for recent warnings and failures.
6. Standardize recoverable vs fatal errors.
7. Add tests for exception capture and degraded-component behavior.

## Logging Design

- Use Python `logging` as the base.
- Add a dedicated app logger namespace, for example `textual_plus`.
- Include component name, action name, workspace, and path context when available.
- Write logs to a rotating file under a user-scoped app data directory.
- Optionally mirror logs to stderr in development mode.

## Error-Handling Design

- App-level action wrapper catches and logs exceptions.
- Background worker wrapper catches and logs thread exceptions.
- Component boundary records failure state and displays a non-blocking error panel or status.
- Fatal errors trigger a controlled shutdown path with final log flush.

## Concrete Changes

- Add `services/logging.py` or similar.
- Add `services/errors.py` or similar for exception normalization and reporting.
- Route status-bar updates and log writes through consistent helpers.
- Add a small in-app "recent errors" or diagnostics view.

## Deliverables

- Persistent logs.
- Centralized exception reporting.
- Visible degraded states instead of silent failure.
- Better supportability for future development.

## Risks

- Overly chatty logging can obscure useful information unless levels and structure are defined carefully.

## Definition Of Done

- Exceptions from one component are logged and surfaced without freezing the rest of the UI.
- A user or developer can inspect logs to diagnose failures after the fact.
