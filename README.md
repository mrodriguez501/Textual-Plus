# Textual Plus

Textual Plus is a terminal IDE built with Python and [Textual](https://textual.textualize.io/).

It provides:

- a file tree on the left
- a code editor in the main pane
- an embedded terminal with multiple terminal tabs
- keyboard-driven navigation and editing

## Current Features

- Workspace file tree
- Open and edit text files
- Syntax highlighting through Textual syntax support
- Multiple editor buffers
- Embedded terminal with multiple terminal tabs
- Terminal zoom inside the editor area
- Auto-refreshing file tree when files are created, deleted, or renamed

## Requirements

- Python 3.11+
- macOS or Linux shell environment recommended

## Compatibility

- Supported Python: 3.11 and 3.12
- Supported OS: macOS and Linux
- Supported interactive shells: `bash`, `zsh`, and other shells available through `$SHELL`
- Dependency policy: runtime dependencies are version-ranged in `pyproject.toml` to avoid unbounded upgrades across Textual, Rich, pyte, and watchdog

## Installation

The canonical install path is the package metadata in `pyproject.toml`.

Install the current checkout:

```bash
git clone git@github.com:mrodriguez501/Textual-Plus.git
cd Textual-Plus
python3 -m pip install .
```

Install the development toolchain used by the quality gate:

```bash
python3 -m pip install -e ".[dev]"
```

Run tests only:

```bash
python3 -m pip install -e ".[test]"
```

Optional convenience installer:

```bash
./install_textual_plus.sh
```

That script creates a project-local virtual environment and drop-in launchers at `~/.local/bin/textual-plus` and `~/.local/bin/tp`, but it no longer edits your shell profile. Add `~/.local/bin` to `PATH` yourself if you want those launchers globally available.

## Launching

Open the current directory:

```bash
textual-plus
```

Open a specific directory:

```bash
textual-plus /path/to/project
```

Shortcut alias:

```bash
tp
tp /path/to/project
```

## Basic Usage

Layout:

- Left pane: file tree
- Right pane: editor and terminal area
- Bottom/status area: status bar and footer shortcuts

Basic workflow:

1. Launch Textual Plus on a project folder.
2. Press `Ctrl+O` to focus the file tree.
3. Select a file to open it.
4. Press `Ctrl+E` to edit.
5. Press `Ctrl+S` to save.
6. Press `Ctrl+T` to zoom the terminal into the editor area.

## Keyboard Shortcuts

- `Ctrl+O`: focus file tree
- `Ctrl+E`: focus editor
- `Ctrl+T`: toggle terminal zoom and focus terminal
- `Ctrl+S`: save current file
- `Ctrl+N`: next file tab
- `Ctrl+P`: previous file tab
- `F3`: close current file
- `F2`: open a new terminal tab
- `F4`: next terminal tab
- `F5`: previous terminal tab
- `F6`: close current terminal tab
- `Ctrl+B`: show or hide terminal
- `Ctrl+R`: reload file tree
- `Ctrl+Q`: quit

## Terminal Usage

The embedded terminal starts in the workspace directory you opened.

Terminal features:

- multiple terminal tabs
- terminal zoom inside the editor area
- return to editor with `Ctrl+E`
- return to tree with `Ctrl+O`

## System Architecture

The upgraded app is organized around a small set of UI components coordinated by an app controller and command bus.

```text
                         +----------------------+
                         |    TextualPlusApp    |
                         | app shell + bindings |
                         +----------+-----------+
                                    |
                                    v
                         +----------------------+
                         |    AppController     |
                         | command routing      |
                         | startup / shutdown   |
                         | workspace switching  |
                         +---+--------------+---+
                             |              |
                  commands    |              | diagnostics / status
                             v              v
                   +----------------+   +----------------------+
                   |   CommandBus    |   | NotificationService |
                   +----------------+   +----------+-----------+
                                                 |
                                                 v
                                       +----------------------+
                                       |  StatusBar + Logs    |
                                       +----------------------+

      +------------------+      +------------------+      +------------------+
      |     FileTree     |<---->|    EditorView    |<---->|   TerminalPane   |
      | workspace view   |      | buffers / saves  |      | PTY tabs / render|
      | context actions  |      | search / dirty   |      | shell-safe paste |
      +--------+---------+      +--------+---------+      +---------+--------+
               |                         |                          |
               v                         v                          v
      +------------------+      +------------------+      +------------------+
      | WorkspaceState   |      | Buffer models    |      | TerminalSession  |
      | path rules       |      | disk state       |      | PTY lifecycle    |
      | recent files     |      | save guards      |      | resize / exit    |
      +--------+---------+      +------------------+      +---------+--------+
               |                                                        |
               v                                                        v
      +------------------+                                     +------------------+
      | WorkspaceWatcher |------------------------------------>| TerminalBuffer   |
      | file events      |         refresh / state sync        | render state     |
      +------------------+                                     +------------------+
```

Interaction flow:

- `TextualPlusApp` owns the shell, keybindings, startup, and shutdown.
- `AppController` translates app actions into safe component operations and keeps workspace-wide state coherent.
- `FileTree`, `EditorView`, and `TerminalPane` are isolated UI components; failures in one path are reported instead of taking down the whole app.
- `WorkspaceWatcher` and terminal callbacks feed changes back through guarded controller/app paths so refreshes and failures stay visible.
- `NotificationService` and diagnostics keep user-facing status messages and error summaries synchronized.

## Development

Run from source:

```bash
python3 -m textual_plus
```

Install development tooling:

```bash
python3 -m pip install -e ".[dev]"
```

Install the test-only toolchain:

```bash
python3 -m pip install -e ".[test]"
```

Run the full local quality gate:

```bash
./scripts/check.sh
```

Build a release bundle:

```bash
./scripts/package_release.sh
```

Build artifacts are written to `dist/` and copied with release docs into `release/textual-plus/`.

## Current Limitations

- Terminal workflows still need more real-world testing

## License

MIT. See `LICENSE`.
