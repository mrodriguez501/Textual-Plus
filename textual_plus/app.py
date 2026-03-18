from __future__ import annotations

import argparse
from pathlib import Path

from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Footer

from textual_plus.config import AppConfig, resolve_workspace
from textual_plus.keymap import BINDINGS
from textual_plus.services.file_watcher import WorkspaceWatcher
from textual_plus.services.workspace import WorkspaceState
from textual_plus.widgets.editor import EditorView
from textual_plus.widgets.file_tree import FileTree
from textual_plus.widgets.status_bar import StatusBar
from textual_plus.widgets.terminal import TerminalPane


class TextualPlusApp(App):
    CSS_PATH = Path(__file__).with_name("themes") / "default.tcss"
    BINDINGS = BINDINGS

    def __init__(self, config: AppConfig) -> None:
        super().__init__()
        self.config = config
        self.workspace = WorkspaceState(root=config.workspace)
        self._workspace_watcher: WorkspaceWatcher | None = None
        self._tree_refresh_pending = False

    def compose(self) -> ComposeResult:
        yield Vertical(
            Horizontal(
                FileTree(self.config.workspace),
                EditorView(),
                id="top-pane",
            ),
            TerminalPane(self.config.workspace, scrollback=self.config.terminal_scrollback),
            StatusBar(id="status-bar"),
            id="app-shell",
        )
        yield Footer()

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
        self._workspace_watcher = WorkspaceWatcher(
            self.config.workspace,
            self._request_tree_refresh,
        )
        self._workspace_watcher.start()

    def on_directory_tree_file_selected(self, event: FileTree.FileSelected) -> None:
        path = Path(event.path)
        self.editor_view.open_path(path)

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
        self.editor_view.save_current()

    def action_focus_tree(self) -> None:
        self.file_tree.focus()
        self.status_bar.set_status("Focus: file tree")

    def action_focus_editor(self) -> None:
        self.editor_view.focus_editor()
        self.status_bar.set_status("Focus: editor")

    def action_focus_terminal(self) -> None:
        self.terminal.focus()
        self.status_bar.set_status("Focus: terminal")

    def action_next_buffer(self) -> None:
        self.editor_view.next_buffer()

    def action_previous_buffer(self) -> None:
        self.editor_view.previous_buffer()

    def action_close_buffer(self) -> None:
        self.editor_view.close_current()

    def action_toggle_terminal(self) -> None:
        terminal = self.terminal
        terminal.display = not terminal.display
        state = "shown" if terminal.display else "hidden"
        self.status_bar.set_status(f"Terminal {state}")

    def action_reload_tree(self) -> None:
        self.file_tree.reload_root()
        self.status_bar.set_status("Reloaded file tree")

    def _request_tree_refresh(self) -> None:
        try:
            self.call_from_thread(self._schedule_tree_refresh)
        except RuntimeError:
            pass

    def _schedule_tree_refresh(self) -> None:
        if self._tree_refresh_pending:
            return
        self._tree_refresh_pending = True
        self.set_timer(0.15, self._reload_tree_from_watcher)

    def _reload_tree_from_watcher(self) -> None:
        self._tree_refresh_pending = False
        self.file_tree.reload_root()

    def on_unmount(self) -> None:
        if self._workspace_watcher is not None:
            self._workspace_watcher.stop()
        terminals = list(self.query(TerminalPane))
        if terminals:
            terminals[0].close_session()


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
