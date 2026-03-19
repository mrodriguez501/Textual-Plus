from __future__ import annotations

import argparse
from pathlib import Path

from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual_plus.config import AppConfig, resolve_workspace
from textual_plus.keymap import BINDINGS
from textual_plus.services.app_controller import AppController, relative_workspace_path
from textual_plus.services.commands import (
    ActivateBuffer,
    BufferSaved,
    CloseBuffer,
    CloseTerminal,
    FocusEditor,
    FocusTerminal,
    FocusTree,
    NewTerminal,
    NextBuffer,
    NextTerminal,
    OpenPath,
    PreviousBuffer,
    PreviousTerminal,
    QuitApp,
    ReloadTree,
    ReloadTreeFromWatcher,
    RequestTreeContext,
    RequestTreeRefresh,
    SaveFile,
    ScheduleTreeRefresh,
    SearchCurrentFile,
    SearchProject,
    ShowCommandPalette,
    ShowEditorStatus,
    ShowFileLauncher,
    ShowRecentFiles,
    ShowWorkspaceSwitcher,
    ToggleTerminal,
    TreeContextAction,
)
from textual_plus.services.diagnostics import AppDiagnostics, DiagnosticRecord
from textual_plus.services.file_watcher import WorkspaceWatcher
from textual_plus.services.notifications import NotificationService
from textual_plus.services.workspace import WorkspaceState
from textual_plus.widgets.app_footer import AppFooter
from textual_plus.widgets.editor import EditorView
from textual_plus.widgets.file_tree import FileTree
from textual_plus.widgets.footer_actions_menu import FooterActionsMenu
from textual_plus.widgets.status_bar import StatusBar
from textual_plus.widgets.terminal import TerminalPane

__all__ = ["TextualPlusApp", "main", "relative_workspace_path"]


class TextualPlusApp(App):
    CSS_PATH = Path(__file__).with_name("themes") / "default.tcss"
    BINDINGS = BINDINGS

    def __init__(self, config: AppConfig) -> None:
        super().__init__()
        self.config = config
        self.workspace = WorkspaceState(root=config.workspace, extra_ignored_patterns=config.workspace_excludes)
        self.diagnostics = AppDiagnostics(config.workspace, log_dir=config.log_dir)
        self.notifications = NotificationService(self, self.diagnostics)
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
        yield AppFooter()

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
        self.controller.startup()
        if self.config.watch_workspace:
            self._workspace_watcher = WorkspaceWatcher(
                self.config.workspace,
                lambda: self.controller.dispatch(RequestTreeRefresh()),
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
        self.controller.dispatch(OpenPath(Path(event.path)))

    def on_file_tree_context_requested(self, event: FileTree.ContextRequested) -> None:
        self.controller.dispatch(RequestTreeContext(event.path))

    def on_editor_view_buffer_activated(self, event: EditorView.BufferActivated) -> None:
        self.controller.dispatch(ActivateBuffer(event.buffer))

    def on_editor_view_buffer_saved(self, event: EditorView.BufferSaved) -> None:
        self.controller.dispatch(BufferSaved(event.buffer))

    def on_editor_view_editor_status(self, event: EditorView.EditorStatus) -> None:
        self.controller.dispatch(ShowEditorStatus(event.text))

    def action_save_file(self) -> None:
        self.controller.dispatch(SaveFile())

    def action_show_command_palette(self) -> None:
        self.controller.dispatch(ShowCommandPalette())

    def action_show_footer_actions(self) -> None:
        self.push_screen(FooterActionsMenu())

    def action_show_file_launcher(self) -> None:
        self.controller.dispatch(ShowFileLauncher())

    def action_show_recent_files(self) -> None:
        self.controller.dispatch(ShowRecentFiles())

    def action_show_workspace_switcher(self) -> None:
        self.controller.dispatch(ShowWorkspaceSwitcher())

    def action_search_current_file(self) -> None:
        self.controller.dispatch(SearchCurrentFile())

    def action_search_project(self) -> None:
        self.controller.dispatch(SearchProject())

    def action_focus_tree(self) -> None:
        self.controller.dispatch(FocusTree())

    def action_focus_editor(self) -> None:
        self.controller.dispatch(FocusEditor())

    def action_focus_terminal(self) -> None:
        self.controller.dispatch(FocusTerminal())

    def action_next_buffer(self) -> None:
        self.controller.dispatch(NextBuffer())

    def action_previous_buffer(self) -> None:
        self.controller.dispatch(PreviousBuffer())

    def action_close_buffer(self) -> None:
        self.controller.dispatch(CloseBuffer())

    def action_toggle_terminal(self) -> None:
        self.controller.dispatch(ToggleTerminal())

    def action_reload_tree(self) -> None:
        self.controller.dispatch(ReloadTree())

    def action_new_terminal(self) -> None:
        self.controller.dispatch(NewTerminal())

    def action_next_terminal(self) -> None:
        self.controller.dispatch(NextTerminal())

    def action_previous_terminal(self) -> None:
        self.controller.dispatch(PreviousTerminal())

    def action_close_terminal(self) -> None:
        self.controller.dispatch(CloseTerminal())

    def action_quit(self) -> None:
        self.controller.dispatch(QuitApp())

    def _handle_tree_context_action(self, path: Path, action: str | None) -> None:
        self.controller.dispatch(TreeContextAction(path, action))

    def _request_tree_refresh(self) -> None:
        self.controller.dispatch(RequestTreeRefresh())

    def _schedule_tree_refresh(self) -> None:
        self.controller.dispatch(ScheduleTreeRefresh())

    def _reload_tree_from_watcher(self) -> None:
        self.controller.dispatch(ReloadTreeFromWatcher())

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
        self.notifications.set_status(text)

    def report_warning(
        self,
        component: str,
        action: str,
        message: str,
        *,
        path: Path | None = None,
        status_text: str | None = None,
    ) -> DiagnosticRecord:
        return self.notifications.warning(component, action, message, path=path, status_text=status_text)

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
        return self.notifications.exception(
            component,
            action,
            exc,
            path=path,
            fatal=fatal,
            status_text=status_text,
        )

    def _refresh_diagnostics_surface(self) -> None:
        self.notifications.refresh_diagnostics()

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
