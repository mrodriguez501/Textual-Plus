from __future__ import annotations

import argparse
from pathlib import Path

from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Footer

from textual_plus.config import AppConfig, resolve_workspace
from textual_plus.keymap import BINDINGS
from textual_plus.services.file_watcher import WorkspaceWatcher
from textual_plus.services.files import delete_file
from textual_plus.services.workspace import WorkspaceState
from textual_plus.widgets.editor import EditorView
from textual_plus.widgets.file_tree import FileTree
from textual_plus.widgets.status_bar import StatusBar
from textual_plus.widgets.terminal import TerminalPane
from textual_plus.widgets.tree_context_menu import TreeContextMenu


def relative_workspace_path(workspace: Path, path: Path) -> str:
    try:
        return str(path.relative_to(workspace))
    except ValueError:
        return str(path)


class TextualPlusApp(App):
    CSS_PATH = Path(__file__).with_name("themes") / "default.tcss"
    BINDINGS = BINDINGS

    def __init__(self, config: AppConfig) -> None:
        super().__init__()
        self.config = config
        self.workspace = WorkspaceState(root=config.workspace)
        self._workspace_watcher: WorkspaceWatcher | None = None
        self._tree_refresh_pending = False
        self._terminal_fullscreen = False
        self._copied_relative_path: str | None = None

    def compose(self) -> ComposeResult:
        yield Vertical(
            Horizontal(
                FileTree(self.config.workspace),
                Vertical(
                    EditorView(),
                    TerminalPane(self.config.workspace, scrollback=self.config.terminal_scrollback),
                    id="main-pane",
                ),
                id="top-pane",
            ),
            StatusBar(id="status-bar"),
            id="app-shell",
        )
        yield Footer()

    @property
    def top_pane(self) -> Horizontal:
        return self.query_one("#top-pane", Horizontal)

    @property
    def file_tree(self) -> FileTree:
        return self.query_one(FileTree)

    @property
    def editor_view(self) -> EditorView:
        return self.query_one(EditorView)

    @property
    def terminal(self) -> TerminalPane:
        return self.query_one(TerminalPane)

    @property
    def status_bar(self) -> StatusBar:
        return self.query_one(StatusBar)

    def on_mount(self) -> None:
        self.title = "Textual_plus"
        self.sub_title = str(self.config.workspace)
        self.status_bar.set_status(f"Workspace: {self.config.workspace}")
        if self.config.watch_workspace:
            self._workspace_watcher = WorkspaceWatcher(
                self.config.workspace,
                self._request_tree_refresh,
            )
            try:
                self._workspace_watcher.start()
            except Exception as exc:
                self.status_bar.set_status(f"Workspace watcher unavailable: {type(exc).__name__}")

    def on_directory_tree_file_selected(self, event: FileTree.FileSelected) -> None:
        self._run_guarded("open file", lambda: self.editor_view.open_path(Path(event.path)))

    def on_file_tree_context_requested(self, event: FileTree.ContextRequested) -> None:
        relative_path = relative_workspace_path(self.config.workspace, event.path)
        self._run_guarded(
            "open tree menu",
            lambda: self.push_screen(
                TreeContextMenu(relative_path, event.path.is_file()),
                callback=lambda action, path=event.path: self._handle_tree_context_action(path, action),
            ),
        )

    def on_editor_view_buffer_activated(self, event: EditorView.BufferActivated) -> None:
        buffer = event.buffer
        self.file_tree.set_active_path(buffer.path)
        if buffer.path is not None:
            self.workspace.remember(buffer.path)
            self.status_bar.set_status(f"Editing: {buffer.path}")
        else:
            self.status_bar.set_status("Editing untitled buffer")

    def on_editor_view_buffer_saved(self, event: EditorView.BufferSaved) -> None:
        buffer = event.buffer
        if buffer.path is not None:
            self.status_bar.set_status(f"Saved: {buffer.path}")

    def on_editor_view_editor_status(self, event: EditorView.EditorStatus) -> None:
        self.status_bar.set_status(event.text)

    def action_save_file(self) -> None:
        self._run_guarded("save file", self.editor_view.save_current)

    def action_focus_tree(self) -> None:
        self._run_guarded("focus tree", self._focus_tree)

    def action_focus_editor(self) -> None:
        self._run_guarded("focus editor", self._focus_editor)

    def action_focus_terminal(self) -> None:
        self._run_guarded("focus terminal", self._focus_terminal)

    def action_next_buffer(self) -> None:
        self._run_guarded("next buffer", self.editor_view.next_buffer)

    def action_previous_buffer(self) -> None:
        self._run_guarded("previous buffer", self.editor_view.previous_buffer)

    def action_close_buffer(self) -> None:
        self._run_guarded("close buffer", self.editor_view.close_current)

    def action_toggle_terminal(self) -> None:
        self._run_guarded("toggle terminal", self._toggle_terminal)

    def action_reload_tree(self) -> None:
        self._run_guarded("reload tree", self._reload_tree_action)

    def action_new_terminal(self) -> None:
        self._run_guarded("new terminal", self._new_terminal)

    def action_next_terminal(self) -> None:
        self._run_guarded("next terminal", self._next_terminal)

    def action_previous_terminal(self) -> None:
        self._run_guarded("previous terminal", self._previous_terminal)

    def action_close_terminal(self) -> None:
        self._run_guarded("close terminal", self._close_terminal)

    def _handle_tree_context_action(self, path: Path, action: str | None) -> None:
        if action is None:
            return
        if action == "delete_file":
            self._run_guarded("delete file", lambda: self._delete_tree_file(path))
            return
        if action == "copy_relative_path":
            self._run_guarded("copy relative path", lambda: self._copy_relative_path(path))
            return
        if action == "paste_relative_path":
            self._run_guarded("paste relative path", lambda: self._paste_relative_path(path))
            return
        if action == "add_to_terminal":
            self._run_guarded("add path to terminal", lambda: self._add_path_to_terminal(path))

    def _delete_tree_file(self, path: Path) -> None:
        try:
            delete_file(path)
        except ValueError as exc:
            self.status_bar.set_status(str(exc))
            return
        self.editor_view.close_path(path)
        self.file_tree.reload_root()
        self.status_bar.set_status(f"Deleted: {relative_workspace_path(self.config.workspace, path)}")

    def _copy_relative_path(self, path: Path) -> None:
        relative_path = relative_workspace_path(self.config.workspace, path)
        self._copied_relative_path = relative_path
        self.copy_to_clipboard(relative_path)
        self.status_bar.set_status(f"Copied relative path: {relative_path}")

    def _paste_relative_path(self, path: Path) -> None:
        relative_path = self._copied_relative_path or relative_workspace_path(self.config.workspace, path)
        if self.editor_view.has_focus_within and self.editor_view.insert_text(relative_path):
            self.status_bar.set_status(f"Pasted relative path into editor: {relative_path}")
            return
        if self.terminal.insert_text(relative_path):
            self.terminal.focus()
            self.status_bar.set_status(f"Pasted relative path into terminal: {relative_path}")
            return
        self.status_bar.set_status(f"No target available for: {relative_path}")

    def _add_path_to_terminal(self, path: Path) -> None:
        relative_path = relative_workspace_path(self.config.workspace, path)
        self._set_terminal_fullscreen(False)
        self.terminal.display = True
        if self.terminal.add_path(relative_path):
            self.terminal.focus()
            self.status_bar.set_status(f"Added to terminal: {relative_path}")
            return
        self.status_bar.set_status(f"Unable to add to terminal: {relative_path}")

    def _request_tree_refresh(self) -> None:
        try:
            self.call_from_thread(lambda: self._run_guarded("schedule tree refresh", self._schedule_tree_refresh))
        except RuntimeError:
            pass

    def _schedule_tree_refresh(self) -> None:
        if self._tree_refresh_pending:
            return
        self._tree_refresh_pending = True
        self.set_timer(0.15, lambda: self._run_guarded("watcher tree reload", self._reload_tree_from_watcher))

    def _reload_tree_from_watcher(self) -> None:
        self._tree_refresh_pending = False
        self.file_tree.reload_root()

    def _reload_tree_action(self) -> None:
        self.file_tree.reload_root()
        self.status_bar.set_status("Reloaded file tree")

    def _set_terminal_fullscreen(self, enabled: bool) -> None:
        self._terminal_fullscreen = enabled
        self.editor_view.display = not enabled
        self.terminal.display = True
        self.terminal.styles.height = "1fr" if enabled else self.config.terminal_height

    def _focus_tree(self) -> None:
        self._set_terminal_fullscreen(False)
        self.file_tree.focus()
        self.status_bar.set_status("Focus: file tree")

    def _focus_editor(self) -> None:
        self._set_terminal_fullscreen(False)
        self.editor_view.focus_editor()
        self.status_bar.set_status("Focus: editor")

    def _focus_terminal(self) -> None:
        self._set_terminal_fullscreen(not self._terminal_fullscreen)
        self.terminal.focus()
        if self._terminal_fullscreen:
            self.status_bar.set_status("Focus: terminal fullscreen")
        else:
            self.status_bar.set_status("Focus: terminal")

    def _toggle_terminal(self) -> None:
        terminal = self.terminal
        if terminal.display and self._terminal_fullscreen:
            self._set_terminal_fullscreen(False)
        terminal.display = not terminal.display
        state = "shown" if terminal.display else "hidden"
        self.status_bar.set_status(f"Terminal {state}")

    def _new_terminal(self) -> None:
        self.terminal.new_terminal()
        self._set_terminal_fullscreen(True)
        self.terminal.focus()
        current = self.terminal.current_terminal
        name = "terminal" if current is None else current.name
        self.status_bar.set_status(f"Opened {name}")

    def _next_terminal(self) -> None:
        self.terminal.next_terminal()
        current = self.terminal.current_terminal
        if current is not None:
            self.status_bar.set_status(f"Terminal: {current.name}")

    def _previous_terminal(self) -> None:
        self.terminal.previous_terminal()
        current = self.terminal.current_terminal
        if current is not None:
            self.status_bar.set_status(f"Terminal: {current.name}")

    def _close_terminal(self) -> None:
        closing = self.terminal.current_terminal
        self.terminal.close_current_terminal()
        current = self.terminal.current_terminal
        if current is None:
            self.status_bar.set_status("Closed terminal")
        elif closing is not None:
            self.status_bar.set_status(f"Closed {closing.name}; focus: {current.name}")

    def _run_guarded(self, action_name: str, callback) -> bool:
        try:
            callback()
        except Exception as exc:
            self.status_bar.set_status(f"{action_name} failed: {type(exc).__name__}")
            return False
        return True

    def on_unmount(self) -> None:
        if self._workspace_watcher is not None:
            self._workspace_watcher.stop()
            self._workspace_watcher = None
        for terminal in self.query(TerminalPane):
            try:
                terminal.close_session()
            except Exception:
                pass


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Textual_plus terminal IDE")
    parser.add_argument(
        "workspace",
        nargs="?",
        default=None,
        help="Workspace directory to open. Defaults to current directory.",
    )
    return parser


def main() -> None:
    parser = build_arg_parser()
    args = parser.parse_args()
    workspace = resolve_workspace(args.workspace)
    config = AppConfig(workspace=workspace)
    app = TextualPlusApp(config)
    app.run()
