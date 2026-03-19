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
4. Improve watcher behavior so it coalesces events and filters noisy refresh sources.
5. Surface permissions and filesystem errors in the UI and logs.
6. Finish the UX and state-management pass for active-file tracking and tree refresh behavior, with any remaining fine-grained reveal and subtree refresh work tracked as backlog for a later tree model pass.
7. Add tests for workspace actions and watcher refresh behavior.

## Concrete Changes

- Extend the tree context menu with non-destructive file operations.
- Add workspace service helpers for create, rename, move, delete, and validation.
- Add a workspace settings layer for ignore patterns.
- Coalesce watcher refreshes and ignore high-noise filesystem paths.
- Defer finer-grained reveal-in-tree and subtree refresh behavior to backlog if current `DirectoryTree` hooks keep the implementation coarse.

## Deliverables

- Safer delete behavior.
- Full basic tree operations.
- Better large-workspace usability.
- More reliable watcher-driven tree refresh with noisy-path filtering.

## Risks

- DirectoryTree extension points may limit fine-grained refresh unless a custom tree model is introduced.

## Current Status

- Completed: safer destructive tree flows with confirmation.
- Completed: create file, create folder, rename, move, and delete workspace operations.
- Completed: workspace-bounded validation and error reporting for tree actions.
- Completed: ignore rules for noisy directories and configurable workspace excludes.
- Completed: watcher refresh coalescing plus ignored-path filtering.
- Completed: regression coverage for workspace operations and watcher filtering.
- Backlog under the final UX and state-management pass: reliable reveal-in-tree of the active file after open/rename/move and more targeted subtree refreshes instead of whole-tree reloads when the tree implementation can support them cleanly.

## Definition Of Done

- A user can manage common project files and folders from the tree safely.
- Watcher churn does not make the tree flicker or lag excessively.
- The remaining tree reveal and fine-grained refresh improvements are explicitly tracked as backlog rather than blocking the next roadmap item.
