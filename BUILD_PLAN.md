# Textual_plus Build Plan

This document is the implementation plan for building a daily-use terminal IDE in Python using Textual.

## Product Goal

Build a terminal IDE with:

- Left file tree
- Center code editor
- Bottom embedded terminal
- Good keyboard ergonomics
- Syntax highlighting for Python, JavaScript, JSX, TypeScript, TSX, PHP, HTML, CSS, JSON, Markdown, and shell
- Extensible syntax support for additional languages
- A real PTY-backed terminal pane that can run interactive CLI tools, especially `codex`

This is not a VS Code clone. It is a focused terminal IDE optimized for daily editing and shell-driven workflows.

## Non-Goals For V1

- LSP integration
- Git UI
- Plugin marketplace
- Debugger UI
- Multi-cursor editing
- Split editors
- Refactoring tools

These can be added later if the editor and embedded terminal are stable.

## Core Technical Decisions

### UI Framework

Use `Textual` for:

- App shell
- Layout management
- Focus handling
- Keyboard shortcuts
- File tree
- Editor widget

### Editor

Use `Textual.widgets.TextArea` as the base editor widget.

Reasons:

- Native fit with Textual
- Code editor mode exists
- Tree-sitter highlighting support exists
- Faster path to a usable editor than building a text engine from scratch

### Syntax Highlighting

Primary path:

- `tree-sitter`
- `tree-sitter-language-pack`

Fallback path:

- `Pygments`

Design rule:

- Use tree-sitter for supported languages in the editor
- Use Pygments as a fallback for unsupported or newly added languages
- Keep language registration isolated in one service module

### Embedded Terminal

Use a real PTY-backed terminal implementation.

Key components:

- Python `pty` or `ptyprocess` for subprocess PTY management
- `pyte` for terminal emulation
- A custom Textual widget for rendering the terminal screen and forwarding keyboard input

This is the highest-risk area and must be built early enough to validate that `codex` works inside the pane.

## Project Structure

Target structure:

```text
Textual_plus/
  BUILD_PLAN.md
  requirements.txt
  textual_plus/
    __init__.py
    app.py
    config.py
    keymap.py
    widgets/
      __init__.py
      file_tree.py
      editor.py
      editor_tabs.py
      terminal.py
      status_bar.py
    services/
      __init__.py
      files.py
      buffers.py
      syntax.py
      terminal_session.py
      workspace.py
    themes/
      default.tcss
  tests/
    test_files.py
    test_syntax.py
```

## Implementation Phases

### Phase 1: App Shell

Deliverables:

- Textual app boots
- Three-pane layout exists
- Left, center, and bottom panes render
- Focus can move between panes with keyboard shortcuts
- Status bar exists
- The app can open on a chosen working directory

Exit criteria:

- Stable layout
- Basic keybindings work
- Resize behavior is acceptable

### Phase 2: File Tree And Buffer Loading

Deliverables:

- Left pane shows directory tree
- Selecting a file opens it in the editor
- Opening binary files is blocked gracefully
- Multiple tabs or buffers are supported
- Dirty state is tracked
- Save and save-as work

Exit criteria:

- Editing multiple files in one session is reliable

### Phase 3: Editor Ergonomics

Deliverables:

- Line numbers
- Search in current file
- Undo/redo
- Basic indentation behavior
- Scroll behavior tuned
- Keyboard shortcuts for open, save, close tab, next tab, previous tab

Exit criteria:

- Editing feels fast enough for real use

### Phase 4: Syntax Highlighting

Deliverables:

- Language detection by extension and filename
- Tree-sitter highlighting for core languages
- Pygments fallback for unknown languages
- Registry for adding more languages later

Initial support target:

- Python
- JavaScript
- JSX
- TypeScript
- TSX
- PHP
- HTML
- CSS
- JSON
- Markdown
- Bash

Exit criteria:

- Core web and Python files highlight correctly

### Phase 5: Embedded Terminal

Deliverables:

- Spawn a login shell in a PTY
- Render terminal output through `pyte`
- Forward keyboard input to the PTY
- Handle resize events
- Scrollback support
- Terminal focus shortcut

Validation commands:

- `bash`
- `python`
- `npm`
- `php -a` if available
- `codex`

Exit criteria:

- Interactive CLI apps run normally
- `codex` launches and remains usable in the terminal pane

### Phase 6: Workspace Quality

Deliverables:

- Remember open files for the session
- Recent files list
- Better startup path handling
- Basic error notifications
- Cleaner styling and theme defaults

Exit criteria:

- Comfortable enough for repeated daily use

## Risks

### Highest Risk

Embedded terminal compatibility.

If alternate screen behavior, keyboard forwarding, or resize handling is incomplete, `codex` and other interactive tools may misbehave.

Mitigation:

- Build terminal early
- Test with real CLI workflows, not just `echo`

### Medium Risk

TextArea limitations for heavier editing workflows.

Mitigation:

- Stay within the actual capabilities of the widget
- Avoid promising advanced editor features in v1

### Low Risk

Syntax coverage for new languages.

Mitigation:

- Centralize language registration
- Allow Pygments fallback

## Build Order

Implementation order must be:

1. App shell and layout
2. File tree and file opening
3. Editing and saving
4. Syntax highlighting
5. Embedded terminal
6. Daily-use polish

Do not spend time on advanced features before validating the terminal pane with `codex`.

## Acceptance Standard

The project is considered successful for v1 when:

- It can be launched from a terminal
- It can open a working directory
- Files can be browsed and edited comfortably
- Syntax highlighting works for the main target languages
- The embedded terminal is PTY-backed and supports interactive tools
- `codex` can be run from the embedded terminal in a normal workflow
