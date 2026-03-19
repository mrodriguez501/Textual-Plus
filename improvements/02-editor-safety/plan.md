# Editor Safety Plan

## Goal

Prevent user data loss during normal editing workflows.

## Why This Matters

The current editor can drop unsaved changes when closing tabs, deleting files from the tree, or quitting the app. That is acceptable in a prototype and unacceptable in a robust editor.

## Scope

- Unsaved-change prompts.
- Save, Save As, and new-file flows.
- External file modification handling.
- Better binary and large-file behavior.

## Implementation Plan

1. Introduce explicit buffer states: clean, dirty, externally changed, missing on disk, read-only.
2. Add confirmation dialogs for close-tab, quit, workspace switch, and delete-file when dirty buffers are involved.
3. Implement `Save As` and `New File` flows so untitled and renamed buffers are supported properly.
4. Detect external file changes and surface reload options instead of silently overwriting.
5. Add read-only and binary-file handling with clear user feedback.
6. Preserve cursor and scroll state across switches and reloads.
7. Add tests for all destructive editor flows.

## Concrete Changes

- Add modal confirmation flow for unsaved buffers.
- Add editor commands for `save_as`, `new_file`, `revert_file`, and `close_with_prompt`.
- Track file metadata on open and compare it before save.
- Split buffer state logic from the widget so it can be tested independently.

## Deliverables

- No silent data loss on close or quit.
- Save As and new-file workflows.
- Reliable dirty-state handling.
- Regression tests for destructive editor actions.

## Risks

- TextArea widget state may require careful synchronization to avoid dirty-state false positives.

## Definition Of Done

- Every destructive editor action either saves, confirms, or cancels safely.
- Dirty buffers remain recoverable until the user explicitly discards them.
