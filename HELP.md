# Textual_plus Help

This document describes how to use the current version of Textual_plus.

## Launching The App

After installation, you can launch Textual_plus from any directory.

Open the app on the current directory:

```bash
textual-plus
```

Open the app on a specific folder:

```bash
textual-plus /path/to/project
```

Example:

```bash
textual-plus ~/Desktop/Textual_plus
```

Shortcut alias:

```bash
tp
tp ~/Desktop/Textual_plus
```

## Installation

Run the installer from the project root:

```bash
./install_textual_plus.sh
```

The installer will:

- create a local virtual environment in `.venv`
- install Python dependencies
- install the package in editable mode
- create launchers at `~/.local/bin/textual-plus` and `~/.local/bin/tp`
- add `~/.local/bin` to your shell `PATH`
- add `alias tp="textual-plus"` to your shell profile

The installer updates your shell profile automatically. On bash this is typically `~/.bashrc` or `~/.bash_profile`. On zsh it is typically `~/.zshrc`.

After installation, reload your shell:

```bash
source ~/.bashrc
```

If your shell uses a different profile, source that file instead.

You can then run:

```bash
textual-plus
textual-plus /path/to/project
tp
tp /path/to/project
```

## Current Layout

Textual_plus has three main areas:

- Left pane: file tree
- Center pane: editor
- Bottom pane: embedded terminal

There is also a status bar at the bottom showing the current action or focused area.

## Keyboard Shortcuts

Current shortcuts:

- `Ctrl+O`: focus file tree
- `Ctrl+E`: focus editor
- `Ctrl+T`: toggle terminal fullscreen and focus terminal
- `Ctrl+S`: save current file
- `Ctrl+N`: next open buffer
- `Ctrl+P`: previous open buffer
- `F3`: close current file
- `F2`: new terminal tab
- `F4`: next terminal tab
- `F5`: previous terminal tab
- `F6`: close current terminal tab
- `Ctrl+B`: show or hide terminal
- `Ctrl+R`: reload file tree
- `Ctrl+Q`: quit the app

## Opening Files

To open a file:

1. Press `Ctrl+O` to focus the file tree.
2. Move through the tree using the keyboard.
3. Select a file to open it in the editor.

If the file is already open, Textual_plus switches to that buffer instead of opening a duplicate.

Binary files are blocked and will not open in the text editor.

## Editing Files

To edit a file:

1. Open the file from the file tree.
2. Press `Ctrl+E` to move focus into the editor.
3. Type normally to edit the file.

The current version tracks whether a file has unsaved changes.

If a file has unsaved changes, the tab label shows a `*`.

## Saving Files

To save the current file:

1. Make changes in the editor.
2. Press `Ctrl+S`.

The status bar confirms when the file has been saved.

Important current limitation:

- Saving only works for files that were opened from disk.
- There is no `Save As` flow yet.
- There is no prompt on quit yet for unsaved buffers.

## Switching Between Open Files

Textual_plus keeps a list of open buffers.

Use:

- `Ctrl+N` for the next buffer
- `Ctrl+P` for the previous buffer
- `F3` to close the current buffer

## Opening A Different Folder

Current behavior:

- Textual_plus opens one workspace folder when it starts.
- There is not yet an in-app "Open Folder" action.

If you want a different folder, quit the app and relaunch it with the new path.

Example:

```bash
textual-plus ~/Projects/my-app
```

If `textual-plus` is not in your shell `PATH`, use the full launcher path:

```bash
/Users/mrod50/.local/bin/textual-plus ~/Projects/my-app
```

You can also use the shortcut launcher directly:

```bash
/Users/mrod50/.local/bin/tp ~/Projects/my-app
```

## Using The Embedded Terminal

To focus the terminal:

```text
Ctrl+T
```

`Ctrl+T` toggles the terminal between its normal bottom pane and a fullscreen mode that takes over the main editor area.

The terminal now supports multiple terminal tabs.

Use:

- `F2` to open a new terminal tab
- `F4` for the next terminal tab
- `F5` for the previous terminal tab
- `F6` to close the current terminal tab

To return to the editor layout:

```text
Ctrl+E
```

You can also return to the file tree with:

```text
Ctrl+O
```

The pane starts a real shell session in the workspace directory you launched the app with.

That means:

- if you launched `textual-plus ~/Projects/my-app`
- the embedded terminal starts in `~/Projects/my-app`

You can also hide or show the terminal with:

```text
Ctrl+B
```

## Running Codex In The Embedded Terminal

The intended workflow is:

1. Launch Textual_plus on your project folder.
2. Press `Ctrl+T` to focus the embedded terminal.
3. Start Codex by typing:

```bash
codex
```

Because the terminal starts in the workspace directory, `codex` should open in that same current directory.

Recommended pattern:

```bash
textual-plus ~/Projects/my-app
```

Then inside the terminal pane:

```bash
codex
```

If you need to confirm where the embedded terminal is currently located, run:

```bash
pwd
```

If the directory is wrong, quit Textual_plus and relaunch it on the correct folder.

## Common Workflows

### Edit A Project File

1. Launch the app on the project folder.
2. Press `Ctrl+O`.
3. Open a file from the tree.
4. Press `Ctrl+E`.
5. Edit the file.
6. Press `Ctrl+S`.

### Work With Code And Shell Together

1. Launch the app on the project folder.
2. Open a file in the editor.
3. Press `Ctrl+T` to use the terminal.
4. Run commands like `python`, `npm`, `pytest`, or `codex`.
5. Press `Ctrl+E` to return to editing.

### Open Another Project

1. Press `Ctrl+Q` to quit.
2. Relaunch the app with the new folder path.

## Current Limitations

These are known current limitations:

- No in-app workspace switcher yet
- No save-as flow yet
- No unsaved-changes quit prompt yet
- Terminal behavior with `codex` still needs real interactive testing
- Advanced editor features like search UI, split panes, and LSP are not built yet

## Suggested Next Improvements

The highest-value next additions are:

- In-app "Open Folder"
- Unsaved changes confirmation on quit
- Terminal validation with `codex`
- Search in file
- Better tab UX
