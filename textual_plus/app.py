from __future__ import annotations

import argparse
from pathlib import Path

from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Footer

from textual_plus.config import AppConfig, resolve_workspace
from textual_plus.keymap import BINDINGS
from textual_plus.services.app_controller import AppController, relative_workspace_path
from textual_plus.services.diagnostics import AppDiagnostics, DiagnosticRecord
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
        self.workspace = WorkspaceState(root=config.workspace, extra_ignored_patterns=config.workspace_excludes)
        self.diagnostics = AppDiagnostics(config.workspace, log_dir=config.log_dir)
        self._workspace_watcher: WorkspaceWatcher | None = None
        self._tree_refresh_pending = False
        self.controller = AppController(self)

    def compose(self) -> ComposeResult:
        yield Vertical(
            Horizontal(
                FileTree(self.workspace),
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
        self.set_status(f"Workspace: {self.config.workspace}")
        if self.config.watch_workspace:
            self._workspace_watcher = WorkspaceWatcher(
                self.config.workspace,
                self.controller.request_tree_refresh,
                should_ignore=self.workspace.should_ignore,
            )
            try:
                self._workspace_watcher.start()
            except Exception as exc:
                self.report_exception(
                    component="watcher",
                    action="start workspace watcher",
                    exc=exc,
                    status_text=f"Workspace watcher unavailable: {type(exc).__name__}",
                )

    def on_directory_tree_file_selected(self, event: FileTree.FileSelected) -> None:
        self.controller.handle_file_selected(Path(event.path))

    def on_file_tree_context_requested(self, event: FileTree.ContextRequested) -> None:
        self.controller.handle_tree_context_requested(event.path)

    def on_editor_view_buffer_activated(self, event: EditorView.BufferActivated) -> None:
        self.controller.handle_buffer_activated(event.buffer)

    def on_editor_view_buffer_saved(self, event: EditorView.BufferSaved) -> None:
        self.controller.handle_buffer_saved(event.buffer)

    def on_editor_view_editor_status(self, event: EditorView.EditorStatus) -> None:
        self.controller.handle_editor_status(event.text)

    def action_save_file(self) -> None:
        self.controller.save_file()

    def action_focus_tree(self) -> None:
        self.controller.focus_tree()

    def action_focus_editor(self) -> None:
        self.controller.focus_editor()

    def action_focus_terminal(self) -> None:
        self.controller.focus_terminal()

    def action_next_buffer(self) -> None:
        self.controller.next_buffer()

    def action_previous_buffer(self) -> None:
        self.controller.previous_buffer()

    def action_close_buffer(self) -> None:
        self.controller.close_buffer()

    def action_toggle_terminal(self) -> None:
        self.controller.toggle_terminal()

    def action_reload_tree(self) -> None:
        self.controller.reload_tree()

    def action_new_terminal(self) -> None:
        self.controller.new_terminal()

    def action_next_terminal(self) -> None:
        self.controller.next_terminal()

    def action_previous_terminal(self) -> None:
        self.controller.previous_terminal()

    def action_close_terminal(self) -> None:
        self.controller.close_terminal()

    def action_quit(self) -> None:
        self.controller.request_quit()

    def _handle_tree_context_action(self, path: Path, action: str | None) -> None:
        self.controller.handle_tree_context_action(path, action)

    def _request_tree_refresh(self) -> None:
        self.controller.request_tree_refresh()

    def _schedule_tree_refresh(self) -> None:
        self.controller.schedule_tree_refresh()

    def _reload_tree_from_watcher(self) -> None:
        self.controller.reload_tree_from_watcher()

    def _reload_tree_action(self) -> None:
        self.controller.reload_tree()

    def _set_terminal_fullscreen(self, enabled: bool) -> None:
        self.controller.terminal.set_fullscreen(enabled)

    def _focus_tree(self) -> None:
        self.controller.focus_tree()

    def _focus_editor(self) -> None:
        self.controller.focus_editor()

    def _focus_terminal(self) -> None:
        self.controller.focus_terminal()

    def _toggle_terminal(self) -> None:
        self.controller.toggle_terminal()

    def _new_terminal(self) -> None:
        self.controller.new_terminal()

    def _next_terminal(self) -> None:
        self.controller.next_terminal()

    def _previous_terminal(self) -> None:
        self.controller.previous_terminal()

    def _close_terminal(self) -> None:
        self.controller.close_terminal()

    def _run_guarded(self, action_name: str, callback) -> bool:
        return self.controller.editor.run(action_name, callback)

    def on_unmount(self) -> None:
        self.controller.shutdown()

    def set_status(self, text: str) -> None:
        status_bar = self._get_status_bar()
        if status_bar is not None:
            status_bar.set_status(text)
        self._refresh_diagnostics_surface()

    def report_warning(
        self,
        component: str,
        action: str,
        message: str,
        *,
        path: Path | None = None,
        status_text: str | None = None,
    ) -> DiagnosticRecord:
        record = self.diagnostics.warning(component, action, message, path=path)
        if status_text is not None:
            status_bar = self._get_status_bar()
            if status_bar is not None:
                status_bar.set_status(status_text)
        self._refresh_diagnostics_surface()
        return record

    def report_exception(
        self,
        component: str,
        action: str,
        exc: Exception,
        *,
        path: Path | None = None,
        fatal: bool = False,
        status_text: str | None = None,
    ) -> DiagnosticRecord:
        record = self.diagnostics.exception(component, action, exc, path=path, fatal=fatal)
        if status_text is not None:
            status_bar = self._get_status_bar()
            if status_bar is not None:
                status_bar.set_status(status_text)
        self._refresh_diagnostics_surface()
        return record

    def _refresh_diagnostics_surface(self) -> None:
        status_bar = self._get_status_bar()
        if status_bar is None:
            return
        if hasattr(status_bar, "set_diagnostics"):
            status_bar.set_diagnostics(self.diagnostics.summary())

    def _get_status_bar(self) -> StatusBar | None:
        try:
            return self.status_bar
        except Exception:
            return None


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
