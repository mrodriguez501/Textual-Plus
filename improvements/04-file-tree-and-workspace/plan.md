# File Tree And Workspace Plan

## Goal

Make workspace navigation and file operations complete, safe, and predictable.

## Why This Matters

The current file tree is useful for opening files, but destructive actions are too sharp and workspace operations are incomplete.

## Scope

- Safer tree actions.
- More complete file and folder management.
- Better watcher behavior.
- Workspace-quality improvements for medium and large repositories.

## Implementation Plan

1. Add confirmation dialogs for delete and any destructive tree action.
2. Implement create file, create folder, rename, and move flows.
3. Add ignore rules for noisy directories such as `.git`, `.venv`, caches, build outputs, and configurable excludes.
4. Improve watcher behavior so it coalesces events and avoids full reloads when possible.
5. Surface permissions and filesystem errors in the UI and logs.
6. Track active file and reveal-in-tree behavior more reliably.
7. Add tests for workspace actions and watcher refresh behavior.

## Concrete Changes

- Extend the tree context menu with non-destructive file operations.
- Add workspace service helpers for create, rename, move, delete, and validation.
- Add a workspace settings layer for ignore patterns.
- Reduce unnecessary full tree reloads.

## Deliverables

- Safer delete behavior.
- Full basic tree operations.
- Better large-workspace usability.
- More reliable tree refresh.

## Risks

- DirectoryTree extension points may limit fine-grained refresh unless a custom tree model is introduced.

## Definition Of Done

- A user can manage common project files and folders from the tree safely.
- Watcher churn does not make the tree flicker or lag excessively.
