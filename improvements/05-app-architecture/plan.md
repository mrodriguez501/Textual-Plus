# App Architecture Plan

## Goal

Refactor the application into isolated, cooperating components so the tree, editor, and terminal can work together without sharing fragile internal assumptions.

## Why This Matters

Right now the app, widgets, and services are tightly coupled. A robust TUI should treat the file tree, editor, and terminal as separate components with explicit contracts. If one component fails, the others should remain responsive.

## Target Architecture

- `TreeComponent`: owns workspace browsing, selection, and tree actions.
- `EditorComponent`: owns buffers, editing commands, and save/reload behavior.
- `TerminalComponent`: owns PTY sessions, tabs, rendering state, and terminal commands.
- `AppState`: owns shared high-level state and component coordination.
- `CommandBus` or action dispatcher: routes user actions and component requests.
- `Notification/Log service`: receives errors, warnings, and user-visible status updates.

## Scope

- Component boundaries.
- Shared state model.
- Action and event flow.
- Fault isolation.

## Implementation Plan

1. Define component interfaces and responsibilities before moving code.
2. Extract shared state from widgets into stateful models and services.
3. Introduce an app-level dispatcher for commands instead of direct widget-to-widget coupling.
4. Move tree, editor, and terminal logic behind isolated component facades.
5. Add per-component exception boundaries so component failures are captured, logged, and surfaced without crashing siblings.
6. Standardize component lifecycle management and recovery hooks.
7. Refactor incrementally with tests to avoid breaking the app during the move.

## Concrete Changes

- Reduce direct calls like app -> widget -> internal state mutation.
- Add typed events or commands such as `OpenPath`, `SaveBuffer`, `CreateTerminal`, `DeletePath`.
- Introduce a central store or coordinator for active workspace, active buffer, active terminal, and focus.
- Add a fault boundary around each major pane.

## Current Status

- Completed: explicit `TreeComponent`, `EditorComponent`, and `TerminalComponent` facades remain the ownership boundary for the three major panes.
- Completed: `AppState` continues to own shared cross-component state and health information.
- Completed: typed app commands and a central command bus now route app actions and widget-originated events through a dispatcher instead of ad hoc direct calls.
- Completed: notifications and diagnostics reporting are centralized behind a notification service rather than being spread across app methods.
- Completed: component startup and shutdown hooks are standardized in the controller lifecycle.
- Completed: regression tests cover command dispatch and notification behavior alongside the existing component fault-isolation tests.

## Deliverables

- A documented component architecture.
- Lower coupling between panes.
- Fault isolation between tree, editor, and terminal.
- Easier future feature work.

## Risks

- Refactoring too much at once could destabilize a small codebase.
- Textual widget lifecycle constraints must still be respected.

## Definition Of Done

- Tree, editor, and terminal can be reasoned about and tested as separate units.
- A failure in one component does not take down the others.
