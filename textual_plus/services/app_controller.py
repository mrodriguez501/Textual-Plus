from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Callable

from textual_plus.services.commands import (
    ActivateBuffer,
    AppCommand,
    BufferSaved,
    CloseBuffer,
    CloseTerminal,
    CommandBus,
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
    RestartTerminal,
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
from textual_plus.services.file_watcher import WorkspaceWatcher
from textual_plus.services.launcher import (
    LauncherItem,
    build_file_items,
    build_recent_file_items,
    filter_launcher_items,
    search_text_items,
    search_workspace_items,
)
from textual_plus.services.workspace import (
    WorkspaceState,
    create_file,
    create_folder,
    delete_path,
    move_path,
    rename_path,
)
from textual_plus.widgets.confirm_dialog import ConfirmDialog
from textual_plus.widgets.editor import EditorView
from textual_plus.widgets.file_tree import FileTree
from textual_plus.widgets.launcher_dialog import LauncherDialog
from textual_plus.widgets.path_input_dialog import PathInputDialog
from textual_plus.widgets.terminal import TerminalPane
from textual_plus.widgets.tree_context_menu import TreeContextMenu

if TYPE_CHECKING:
    from textual_plus.app import TextualPlusApp
    from textual_plus.services.buffers import Buffer


def relative_workspace_path(workspace: Path, path: Path) -> str:
    try:
        return str(path.relative_to(workspace))
    except ValueError:
        return str(path)


@dataclass(slots=True)
class ComponentState:
    name: str
    healthy: bool = True
    last_error: str | None = None

    def mark_failed(self, exc: Exception) -> None:
        self.healthy = False
        self.last_error = f"{type(exc).__name__}: {exc}"

    def recover(self) -> None:
        self.healthy = True
        self.last_error = None


@dataclass(slots=True)
class AppState:
    workspace: WorkspaceState
    terminal_fullscreen: bool = False
    copied_relative_path: str | None = None
    components: dict[str, ComponentState] = field(
        default_factory=lambda: {
            "tree": ComponentState("tree"),
            "editor": ComponentState("editor"),
            "terminal": ComponentState("terminal"),
        }
    )

    def component(self, name: str) -> ComponentState:
        return self.components[name]


class BaseComponent:
    def __init__(self, app: TextualPlusApp, state: AppState, name: str) -> None:
        self.app = app
        self.state = state
        self.name = name

    @property
    def component_state(self) -> ComponentState:
        return self.state.component(self.name)

    def run(self, action_name: str, callback: Callable[[], None]) -> bool:
        try:
            callback()
        except Exception as exc:
            self.component_state.mark_failed(exc)
            self.app.report_exception(
                component=self.name,
                action=action_name,
                exc=exc,
                status_text=f"{action_name} failed: {type(exc).__name__}",
            )
            return False
        self.component_state.recover()
        return True

    def startup(self) -> None:
        self.component_state.recover()

    def shutdown(self) -> None:
        return

    def recover_component(self) -> None:
        self.component_state.recover()


class TreeComponent(BaseComponent):
    def __init__(self, app: TextualPlusApp, state: AppState) -> None:
        super().__init__(app, state, "tree")

    @property
    def widget(self) -> FileTree:
        return self.app.file_tree

    def focus(self) -> None:
        self.widget.focus()
        self.app.set_status("Focus: file tree")

    def reload(self) -> None:
        self.widget.reload_root()
        self.app.set_status("Reloaded file tree")

    def set_active_path(self, path: Path | None) -> None:
        self.widget.set_active_path(path)

    def open_context_menu(self, path: Path) -> None:
        relative_path = relative_workspace_path(self.state.workspace.root, path)
        self.app.push_screen(
            TreeContextMenu(
                relative_path,
                is_file=path.is_file(),
                is_root=path.resolve(strict=False) == self.state.workspace.root.resolve(),
            ),
            callback=lambda action, target=path: self.app.controller.handle_tree_context_action(target, action),
        )


class EditorComponent(BaseComponent):
    def __init__(self, app: TextualPlusApp, state: AppState) -> None:
        super().__init__(app, state, "editor")

    @property
    def widget(self) -> EditorView:
        return self.app.editor_view

    def focus(self) -> None:
        self.widget.focus_editor()
        self.app.set_status("Focus: editor")

    def open_path(self, path: Path) -> None:
        self.widget.open_path(path)

    def activate_buffer(self, buffer: Buffer) -> None:
        self.app.controller.tree.set_active_path(buffer.path)
        if buffer.path is not None:
            self.state.workspace.remember(buffer.path)
            self.app.set_status(f"Editing: {buffer.path}")
        else:
            self.app.set_status("Editing untitled buffer")

    def buffer_saved(self, buffer: Buffer) -> None:
        if buffer.path is not None:
            self.app.set_status(f"Saved: {buffer.path}")

    def save_current(self) -> None:
        self.widget.save_current()

    def save_path(self, path: Path) -> bool:
        return self.widget.save_path(path)

    def save_dirty_buffers(self) -> int:
        return self.widget.save_dirty_buffers()

    def next_buffer(self) -> None:
        self.widget.next_buffer()

    def previous_buffer(self) -> None:
        self.widget.previous_buffer()

    def close_current(self) -> None:
        self.widget.close_current()

    def close_path(self, path: Path, force: bool = False) -> bool:
        return self.widget.close_path(path, force=force)

    def close_current_safely(self) -> bool:
        return self.widget.close_current()

    def close_path_safely(self, path: Path) -> bool:
        return self.widget.close_path(path)

    def dirty_buffer_names(self) -> list[str]:
        return [buffer.name for buffer in self.widget.dirty_buffers()]

    def is_path_dirty(self, path: Path) -> bool:
        return self.widget.is_path_dirty(path)

    def dirty_paths_under(self, path: Path) -> list[Path]:
        return self.widget.dirty_paths_under(path)

    def open_paths_under(self, path: Path) -> list[Path]:
        return self.widget.open_paths_under(path)

    def current_buffer_name(self) -> str | None:
        buffer = self.widget.current_buffer
        return None if buffer is None else buffer.name

    def current_buffer_dirty(self) -> bool:
        buffer = self.widget.current_buffer
        if buffer is None:
            return False
        return buffer.dirty

    def insert_text(self, text: str) -> bool:
        return self.widget.insert_text(text)

    def save_paths(self, paths: list[Path]) -> bool:
        return self.widget.save_paths(paths)

    def close_paths_under(self, path: Path, force: bool = False) -> bool:
        return self.widget.close_paths_under(path, force=force)

    def remap_path(self, old_path: Path, new_path: Path) -> None:
        self.widget.remap_path(old_path, new_path)

    @property
    def has_focus_within(self) -> bool:
        return self.widget.has_focus_within

    def show_status(self, text: str) -> None:
        self.app.set_status(text)

    def set_terminal_fullscreen(self, enabled: bool) -> None:
        self.state.terminal_fullscreen = enabled
        self.widget.display = not enabled


class TerminalComponent(BaseComponent):
    def __init__(self, app: TextualPlusApp, state: AppState) -> None:
        super().__init__(app, state, "terminal")

    @property
    def widget(self) -> TerminalPane:
        return self.app.terminal

    def set_fullscreen(self, enabled: bool) -> None:
        self.state.terminal_fullscreen = enabled
        self.app.editor_view.display = not enabled
        self.widget.display = True
        self.widget.styles.height = "1fr" if enabled else self.app.config.terminal_height

    def focus(self) -> None:
        self.widget.focus()
        if self.state.terminal_fullscreen:
            self.app.set_status("Focus: terminal fullscreen")
        else:
            self.app.set_status("Focus: terminal")

    def toggle_visibility(self) -> None:
        if self.widget.display and self.state.terminal_fullscreen:
            self.set_fullscreen(False)
        self.widget.display = not self.widget.display
        state = "shown" if self.widget.display else "hidden"
        self.app.set_status(f"Terminal {state}")

    def toggle_focus_mode(self) -> None:
        self.set_fullscreen(not self.state.terminal_fullscreen)
        self.focus()

    def new_terminal(self) -> None:
        self.widget.new_terminal()
        self.set_fullscreen(True)
        self.widget.focus()
        current = self.widget.current_terminal
        name = "terminal" if current is None else current.name
        self.app.set_status(f"Opened {name}")

    def next_terminal(self) -> None:
        self.widget.next_terminal()
        current = self.widget.current_terminal
        if current is not None:
            self.app.set_status(f"Terminal: {current.name}")

    def previous_terminal(self) -> None:
        self.widget.previous_terminal()
        current = self.widget.current_terminal
        if current is not None:
            self.app.set_status(f"Terminal: {current.name}")

    def close_current(self) -> None:
        closing = self.widget.current_terminal
        self.widget.close_current_terminal()
        current = self.widget.current_terminal
        if current is None:
            self.app.set_status("Closed terminal")
        elif closing is not None:
            self.app.set_status(f"Closed {closing.name}; focus: {current.name}")

    def restart_current(self) -> None:
        if self.widget.restart_current_terminal():
            current = self.widget.current_terminal
            name = "terminal" if current is None else current.name
            self.app.set_status(f"Restarted {name}")
            return
        self.app.set_status("Unable to restart terminal")

    def insert_text(self, text: str) -> bool:
        return self.widget.insert_text(text)

    def add_path(self, path: str) -> bool:
        return self.widget.add_path(path)

    def close_session(self) -> None:
        self.widget.close_session()


class AppController:
    def __init__(self, app: TextualPlusApp) -> None:
        self.app = app
        self.state = AppState(workspace=app.workspace)
        self.tree = TreeComponent(app, self.state)
        self.editor = EditorComponent(app, self.state)
        self.terminal = TerminalComponent(app, self.state)
        self.bus = CommandBus()
        self._register_handlers()

    def _register_handlers(self) -> None:
        self.bus.register(OpenPath, lambda command: self.editor.run("open file", lambda: self.editor.open_path(command.path)))
        self.bus.register(
            RequestTreeContext,
            lambda command: self.tree.run("open tree menu", lambda: self.tree.open_context_menu(command.path)),
        )
        self.bus.register(
            ActivateBuffer,
            lambda command: self.editor.run("activate buffer", lambda: self.editor.activate_buffer(command.buffer)),
        )
        self.bus.register(
            BufferSaved,
            lambda command: self.editor.run("buffer saved", lambda: self.editor.buffer_saved(command.buffer)),
        )
        self.bus.register(
            ShowEditorStatus,
            lambda command: self.editor.run("editor status", lambda: self.editor.show_status(command.text)),
        )
        self.bus.register(ShowCommandPalette, lambda _command: self.show_command_palette())
        self.bus.register(ShowFileLauncher, lambda _command: self.show_file_launcher())
        self.bus.register(ShowRecentFiles, lambda _command: self.show_recent_files())
        self.bus.register(ShowWorkspaceSwitcher, lambda _command: self.show_workspace_switcher())
        self.bus.register(SearchCurrentFile, lambda _command: self.search_current_file())
        self.bus.register(SearchProject, lambda _command: self.search_project())
        self.bus.register(FocusTree, lambda _command: self.focus_tree())
        self.bus.register(FocusEditor, lambda _command: self.focus_editor())
        self.bus.register(FocusTerminal, lambda _command: self.focus_terminal())
        self.bus.register(SaveFile, lambda _command: self.save_file())
        self.bus.register(NextBuffer, lambda _command: self.next_buffer())
        self.bus.register(PreviousBuffer, lambda _command: self.previous_buffer())
        self.bus.register(CloseBuffer, lambda _command: self.close_buffer())
        self.bus.register(ToggleTerminal, lambda _command: self.toggle_terminal())
        self.bus.register(ReloadTree, lambda _command: self.reload_tree())
        self.bus.register(NewTerminal, lambda _command: self.new_terminal())
        self.bus.register(NextTerminal, lambda _command: self.next_terminal())
        self.bus.register(PreviousTerminal, lambda _command: self.previous_terminal())
        self.bus.register(CloseTerminal, lambda _command: self.close_terminal())
        self.bus.register(RestartTerminal, lambda _command: self.restart_terminal())
        self.bus.register(QuitApp, lambda _command: self.request_quit())
        self.bus.register(
            TreeContextAction,
            lambda command: self.handle_tree_context_action(command.path, command.action),
        )
        self.bus.register(RequestTreeRefresh, lambda _command: self.request_tree_refresh())
        self.bus.register(ScheduleTreeRefresh, lambda _command: self.schedule_tree_refresh())
        self.bus.register(ReloadTreeFromWatcher, lambda _command: self.reload_tree_from_watcher())

    def dispatch(self, command: AppCommand):
        return self.bus.dispatch(command)

    def startup(self) -> None:
        for component in (self.tree, self.editor, self.terminal):
            component.startup()

    def focus_tree(self) -> bool:
        return self.tree.run("focus tree", self._focus_tree)

    def _focus_tree(self) -> None:
        self.terminal.set_fullscreen(False)
        self.tree.focus()

    def focus_editor(self) -> bool:
        return self.editor.run("focus editor", self._focus_editor)

    def _focus_editor(self) -> None:
        self.terminal.set_fullscreen(False)
        self.editor.focus()

    def focus_terminal(self) -> bool:
        return self.terminal.run("focus terminal", self.terminal.toggle_focus_mode)

    def show_command_palette(self) -> bool:
        return self.editor.run("show command palette", self._show_command_palette)

    def show_file_launcher(self) -> bool:
        return self.tree.run("show file launcher", self._show_file_launcher)

    def show_recent_files(self) -> bool:
        return self.tree.run("show recent files", self._show_recent_files)

    def show_workspace_switcher(self) -> bool:
        return self.tree.run("show workspace switcher", self._show_workspace_switcher)

    def search_current_file(self) -> bool:
        return self.editor.run("search current file", self._search_current_file)

    def search_project(self) -> bool:
        return self.tree.run("search project", self._search_project)

    def _show_command_palette(self) -> None:
        items = [
            LauncherItem("command:save_file", "Save current file", "Write the active buffer", "Command", "save write"),
            LauncherItem("command:show_file_launcher", "Open file", "Jump to a workspace file", "Command", "open file"),
            LauncherItem("command:show_workspace_switcher", "Open folder", "Switch to a different workspace directory", "Command", "open folder workspace project"),
            LauncherItem("command:show_recent_files", "Recent files", "Switch to a recently opened file", "Command", "recent files"),
            LauncherItem("command:search_current_file", "Search current file", "Find text in the active editor buffer", "Command", "find search file"),
            LauncherItem("command:search_project", "Project search", "Search text across workspace files", "Command", "find search project"),
            LauncherItem("command:focus_tree", "Focus file tree", "Move focus to the file tree", "Command", "focus tree"),
            LauncherItem("command:focus_editor", "Focus editor", "Move focus to the editor", "Command", "focus editor"),
            LauncherItem("command:focus_terminal", "Focus terminal", "Toggle terminal focus mode", "Command", "focus terminal"),
            LauncherItem("command:toggle_terminal", "Toggle terminal", "Show or hide the terminal pane", "Command", "terminal"),
            LauncherItem("command:new_terminal", "New terminal", "Open another terminal tab", "Command", "terminal new"),
            LauncherItem("command:reload_tree", "Reload file tree", "Refresh workspace files", "Command", "reload tree refresh"),
            LauncherItem("command:quit", "Quit", "Exit the application", "Command", "quit exit"),
        ]
        self.app.push_screen(
            LauncherDialog(
                "Command palette",
                "Run commands without leaving the keyboard.",
                lambda query, source=items: filter_launcher_items(source, query, limit=12),
                placeholder="Type a command",
                empty_message="No commands match that query.",
            ),
            callback=self._handle_command_palette_selection,
        )

    def _show_file_launcher(self) -> None:
        items = build_file_items(self.state.workspace)
        self.app.push_screen(
            LauncherDialog(
                "Open file",
                "Fuzzy match files in the workspace. Recent files stay at the top.",
                lambda query, source=items: filter_launcher_items(source, query, limit=18),
                placeholder="Type a file name or path",
                empty_message="No workspace files match that query.",
            ),
            callback=self._handle_file_launcher_selection,
        )

    def _show_recent_files(self) -> None:
        items = build_recent_file_items(self.state.workspace)
        self.app.push_screen(
            LauncherDialog(
                "Recent files",
                "Switch back to a file you opened recently.",
                lambda query, source=items: filter_launcher_items(source, query, limit=12),
                placeholder="Type to filter recent files",
                empty_message="No recent files are available yet.",
            ),
            callback=self._handle_file_launcher_selection,
        )

    def _show_workspace_switcher(self) -> None:
        self.app.push_screen(
            PathInputDialog(
                "Open folder",
                "Switch to another workspace directory.",
                value=str(self.state.workspace.root),
                placeholder="/path/to/project",
                submit_label="Open",
            ),
            callback=self._handle_workspace_switcher_selection,
        )

    def _search_current_file(self) -> None:
        path = self.editor.widget.current_path
        if path is None:
            self.app.set_status("Open a file before searching in the editor.")
            return
        text = self.editor.widget.current_text
        relative = relative_workspace_path(self.state.workspace.root, path)
        self.app.push_screen(
            LauncherDialog(
                "Search current file",
                f"Find text in {relative}.",
                lambda query, buffer_text=text: search_text_items(
                    buffer_text,
                    query,
                    id_prefix="buffer",
                    detail_prefix="",
                    limit=40,
                ),
                placeholder="Type text to find",
                empty_message="Type a query to search this file.",
            ),
            callback=self._handle_current_file_search_selection,
        )

    def _search_project(self) -> None:
        self.app.push_screen(
            LauncherDialog(
                "Project search",
                "Search text across workspace files.",
                lambda query: search_workspace_items(self.state.workspace, query, limit=50),
                placeholder="Type text to search the workspace",
                empty_message="Type a query to search the workspace.",
            ),
            callback=self._handle_project_search_selection,
        )

    def _handle_command_palette_selection(self, selection: str | None) -> None:
        if selection is None:
            return
        command_name = selection.removeprefix("command:")
        command_map: dict[str, type[AppCommand]] = {
            "save_file": SaveFile,
            "show_file_launcher": ShowFileLauncher,
            "show_workspace_switcher": ShowWorkspaceSwitcher,
            "show_recent_files": ShowRecentFiles,
            "search_current_file": SearchCurrentFile,
            "search_project": SearchProject,
            "focus_tree": FocusTree,
            "focus_editor": FocusEditor,
            "focus_terminal": FocusTerminal,
            "toggle_terminal": ToggleTerminal,
            "new_terminal": NewTerminal,
            "reload_tree": ReloadTree,
            "quit": QuitApp,
        }
        command_type = command_map.get(command_name)
        if command_type is None:
            return
        self.dispatch(command_type())

    def _handle_file_launcher_selection(self, selection: str | None) -> None:
        if selection is None:
            return
        self.dispatch(OpenPath(self.state.workspace.root / selection))

    def _handle_current_file_search_selection(self, selection: str | None) -> None:
        if selection is None:
            return
        _prefix, line_number, column = selection.split(":", maxsplit=2)
        if self.editor.widget.move_cursor_to(int(line_number), int(column)):
            self.app.set_status(f"Moved to line {line_number}")

    def _handle_project_search_selection(self, selection: str | None) -> None:
        if selection is None:
            return
        relative_path, line_number, column = selection.rsplit(":", maxsplit=2)
        path = self.state.workspace.root / relative_path
        self.dispatch(OpenPath(path))
        if self.editor.widget.move_cursor_to(int(line_number), int(column)):
            self.app.set_status(f"Opened {relative_path}:{line_number}")

    def _handle_workspace_switcher_selection(self, selection: str | None) -> None:
        if selection is None:
            return
        target = Path(selection).expanduser()
        if not target.exists():
            self.app.report_warning(
                "tree",
                "open workspace",
                f"Folder does not exist: {target}",
                path=target,
                status_text=f"Folder does not exist: {target}",
            )
            return
        if not target.is_dir():
            self.app.report_warning(
                "tree",
                "open workspace",
                f"Not a folder: {target}",
                path=target,
                status_text=f"Not a folder: {target}",
            )
            return
        resolved = target.resolve()
        if resolved == self.state.workspace.root.resolve():
            self.app.set_status(f"Workspace already open: {resolved}")
            return
        dirty_buffers = self.editor.dirty_buffer_names()
        if dirty_buffers:
            names = ", ".join(dirty_buffers[:3])
            suffix = "" if len(dirty_buffers) <= 3 else ", ..."
            self.app.push_screen(
                ConfirmDialog(
                    "Open folder with unsaved buffers",
                    f"You have unsaved buffers: {names}{suffix}. What do you want to do?",
                    [
                        ("save", "Save All And Open"),
                        ("discard", "Discard And Open"),
                        ("cancel", "Cancel"),
                    ],
                ),
                callback=lambda choice, path=resolved, dirty_count=len(dirty_buffers): self._handle_workspace_switch_confirmation(
                    path,
                    dirty_count,
                    choice,
                ),
            )
            return
        self._switch_workspace(resolved)

    def _handle_workspace_switch_confirmation(
        self,
        path: Path,
        dirty_count: int,
        choice: str | None,
    ) -> None:
        if choice in {None, "cancel"}:
            return
        if choice == "save":
            saved = {"count": 0}
            if not self.editor.run("save all", lambda: saved.__setitem__("count", self.editor.save_dirty_buffers())):
                return
            if saved["count"] < dirty_count:
                self.app.set_status("Open folder canceled: some buffers could not be saved.")
                return
        self._switch_workspace(path)

    def _switch_workspace(self, path: Path) -> None:
        if self.app._workspace_watcher is not None:
            self.app._workspace_watcher.stop()
            self.app._workspace_watcher = None

        workspace = WorkspaceState(root=path, extra_ignored_patterns=self.app.config.workspace_excludes)
        self.app.config.workspace = path
        self.app.workspace = workspace
        self.state.workspace = workspace
        self.app.diagnostics.workspace = path
        self.app.sub_title = str(path)

        self.tree.widget.set_workspace(workspace)
        self.editor.widget.reset_workspace()
        self.terminal.widget.reset_workspace(path)
        self.state.terminal_fullscreen = False

        if self.app.config.watch_workspace:
            self.app._workspace_watcher = WorkspaceWatcher(
                path,
                lambda: self.dispatch(RequestTreeRefresh()),
                should_ignore=workspace.should_ignore,
            )
            try:
                self.app._workspace_watcher.start()
            except Exception as exc:
                self.app.report_exception(
                    component="watcher",
                    action="start workspace watcher",
                    exc=exc,
                    status_text=f"Workspace watcher unavailable: {type(exc).__name__}",
                )

        self.app.set_status(f"Workspace: {path}")

    def save_file(self) -> bool:
        return self.editor.run("save file", self.editor.save_current)

    def next_buffer(self) -> bool:
        return self.editor.run("next buffer", self.editor.next_buffer)

    def previous_buffer(self) -> bool:
        return self.editor.run("previous buffer", self.editor.previous_buffer)

    def close_buffer(self) -> bool:
        name = self.editor.current_buffer_name()
        if name is None:
            return True
        if self.editor.current_buffer_dirty():
            self._confirm_close_current_buffer(name)
            return True
        return self.editor.run("close buffer", self.editor.close_current_safely)

    def toggle_terminal(self) -> bool:
        return self.terminal.run("toggle terminal", self.terminal.toggle_visibility)

    def reload_tree(self) -> bool:
        return self.tree.run("reload tree", self.tree.reload)

    def new_terminal(self) -> bool:
        return self.terminal.run("new terminal", self.terminal.new_terminal)

    def next_terminal(self) -> bool:
        return self.terminal.run("next terminal", self.terminal.next_terminal)

    def previous_terminal(self) -> bool:
        return self.terminal.run("previous terminal", self.terminal.previous_terminal)

    def close_terminal(self) -> bool:
        return self.terminal.run("close terminal", self.terminal.close_current)

    def restart_terminal(self) -> bool:
        return self.terminal.run("restart terminal", self.terminal.restart_current)

    def request_quit(self) -> bool:
        return self.editor.run("quit", self._request_quit)

    def handle_tree_context_action(self, path: Path, action: str | None) -> bool:
        if action is None:
            return True
        if action == "create_file":
            return self.tree.run("create file", lambda: self._prompt_create_file(path))
        if action == "create_folder":
            return self.tree.run("create folder", lambda: self._prompt_create_folder(path))
        if action == "rename_path":
            return self.tree.run("rename path", lambda: self._prompt_rename_path(path))
        if action == "move_path":
            return self.tree.run("move path", lambda: self._prompt_move_path(path))
        if action == "delete_path":
            return self.tree.run("delete path", lambda: self._confirm_delete_path(path))
        if action == "copy_relative_path":
            return self.tree.run("copy relative path", lambda: self._copy_relative_path(path))
        if action == "paste_relative_path":
            return self.editor.run("paste relative path", lambda: self._paste_relative_path(path))
        if action == "add_to_terminal":
            return self.terminal.run("add path to terminal", lambda: self._add_path_to_terminal(path))
        return True

    def _prompt_create_file(self, path: Path) -> None:
        parent = path if path.is_dir() else path.parent
        relative_parent = relative_workspace_path(self.state.workspace.root, parent)
        self.app.push_screen(
            PathInputDialog(
                "New file",
                f"Create a file under {relative_parent}",
                placeholder="relative/path.py",
                submit_label="Create",
            ),
            callback=lambda value, target=parent: self._handle_create_file(target, value),
        )

    def _handle_create_file(self, parent: Path, value: str | None) -> None:
        if value is None:
            return
        try:
            created_path = create_file(
                self.state.workspace.root,
                value,
                base_dir=parent,
                should_ignore=self.state.workspace.should_ignore,
            )
        except ValueError as exc:
            self.app.report_warning("tree", "create file", str(exc), path=parent, status_text=str(exc))
            return
        self.tree.widget.reload_root()
        self.editor.open_path(created_path)
        self.tree.set_active_path(created_path)
        self.app.set_status(f"Created file: {relative_workspace_path(self.state.workspace.root, created_path)}")

    def _prompt_create_folder(self, path: Path) -> None:
        parent = path if path.is_dir() else path.parent
        relative_parent = relative_workspace_path(self.state.workspace.root, parent)
        self.app.push_screen(
            PathInputDialog(
                "New folder",
                f"Create a folder under {relative_parent}",
                placeholder="relative/folder",
                submit_label="Create",
            ),
            callback=lambda value, target=parent: self._handle_create_folder(target, value),
        )

    def _handle_create_folder(self, parent: Path, value: str | None) -> None:
        if value is None:
            return
        try:
            created_path = create_folder(
                self.state.workspace.root,
                value,
                base_dir=parent,
                should_ignore=self.state.workspace.should_ignore,
            )
        except ValueError as exc:
            self.app.report_warning("tree", "create folder", str(exc), path=parent, status_text=str(exc))
            return
        self.tree.widget.reload_root()
        self.tree.set_active_path(created_path)
        self.app.set_status(f"Created folder: {relative_workspace_path(self.state.workspace.root, created_path)}")

    def _prompt_rename_path(self, path: Path) -> None:
        self.app.push_screen(
            PathInputDialog(
                "Rename",
                f"Rename {relative_workspace_path(self.state.workspace.root, path)}",
                value=path.name,
                placeholder="new-name",
                submit_label="Rename",
            ),
            callback=lambda value, target=path: self._handle_rename_path(target, value),
        )

    def _handle_rename_path(self, path: Path, value: str | None) -> None:
        if value is None:
            return
        try:
            renamed_path = rename_path(
                self.state.workspace.root,
                path,
                value,
                should_ignore=self.state.workspace.should_ignore,
            )
        except ValueError as exc:
            self.app.report_warning("tree", "rename path", str(exc), path=path, status_text=str(exc))
            return
        self.editor.remap_path(path, renamed_path)
        self.tree.widget.reload_root()
        self.tree.set_active_path(renamed_path)
        self.app.set_status(f"Renamed to: {relative_workspace_path(self.state.workspace.root, renamed_path)}")

    def _prompt_move_path(self, path: Path) -> None:
        self.app.push_screen(
            PathInputDialog(
                "Move",
                f"Move {relative_workspace_path(self.state.workspace.root, path)} to",
                value=relative_workspace_path(self.state.workspace.root, path),
                placeholder="target/path",
                submit_label="Move",
            ),
            callback=lambda value, target=path: self._handle_move_path(target, value),
        )

    def _handle_move_path(self, path: Path, value: str | None) -> None:
        if value is None:
            return
        try:
            moved_path = move_path(
                self.state.workspace.root,
                path,
                value,
                should_ignore=self.state.workspace.should_ignore,
            )
        except ValueError as exc:
            self.app.report_warning("tree", "move path", str(exc), path=path, status_text=str(exc))
            return
        self.editor.remap_path(path, moved_path)
        self.tree.widget.reload_root()
        self.tree.set_active_path(moved_path)
        self.app.set_status(f"Moved to: {relative_workspace_path(self.state.workspace.root, moved_path)}")

    def _confirm_delete_path(self, path: Path) -> None:
        dirty_paths = self.editor.dirty_paths_under(path)
        target_name = relative_workspace_path(self.state.workspace.root, path)
        if dirty_paths:
            self.app.push_screen(
                ConfirmDialog(
                    "Delete with unsaved changes",
                    f"{target_name} contains unsaved buffers. Save before deleting, discard changes, or cancel?",
                    [
                        ("save", "Save And Delete"),
                        ("discard", "Discard And Delete"),
                        ("cancel", "Cancel"),
                    ],
                ),
                callback=lambda choice, target=path, dirty=dirty_paths: self._handle_delete_path_confirmation(
                    target,
                    dirty,
                    choice,
                ),
            )
            return
        self.app.push_screen(
            ConfirmDialog(
                "Delete path",
                f"Delete {target_name}?",
                [("delete", "Delete"), ("cancel", "Cancel")],
            ),
            callback=lambda choice, target=path: self._handle_delete_clean_path_confirmation(target, choice),
        )

    def _handle_delete_clean_path_confirmation(self, path: Path, choice: str | None) -> None:
        if choice != "delete":
            return
        self._perform_delete_path(path)

    def _handle_delete_path_confirmation(self, path: Path, dirty_paths: list[Path], choice: str | None) -> None:
        if choice in {None, "cancel"}:
            return
        if choice == "save" and not self.editor.run("save files", lambda: self.editor.save_paths(dirty_paths)):
            return
        self._perform_delete_path(path)

    def _perform_delete_path(self, path: Path) -> None:
        try:
            delete_path(self.state.workspace.root, path)
        except ValueError as exc:
            self.app.report_warning("tree", "delete path", str(exc), path=path, status_text=str(exc))
            return
        self.editor.close_paths_under(path, force=True)
        self.tree.widget.reload_root()
        self.tree.set_active_path(None)
        self.app.set_status(f"Deleted: {relative_workspace_path(self.state.workspace.root, path)}")

    def _copy_relative_path(self, path: Path) -> None:
        relative_path = relative_workspace_path(self.state.workspace.root, path)
        self.state.copied_relative_path = relative_path
        self.app.copy_to_clipboard(relative_path)
        self.app.set_status(f"Copied relative path: {relative_path}")

    def _paste_relative_path(self, path: Path) -> None:
        relative_path = self.state.copied_relative_path or relative_workspace_path(self.state.workspace.root, path)
        if self.editor.has_focus_within and self.editor.insert_text(relative_path):
            self.app.set_status(f"Pasted relative path into editor: {relative_path}")
            return
        if self.terminal.add_path(relative_path):
            self.app.terminal.focus()
            self.app.set_status(f"Pasted shell-safe path into terminal: {relative_path}")
            return
        self.app.set_status(f"No target available for: {relative_path}")

    def _add_path_to_terminal(self, path: Path) -> None:
        relative_path = relative_workspace_path(self.state.workspace.root, path)
        self.terminal.set_fullscreen(False)
        self.app.terminal.display = True
        if self.terminal.add_path(relative_path):
            self.app.terminal.focus()
            self.app.set_status(f"Added to terminal: {relative_path}")
            return
        self.app.set_status(f"Unable to add to terminal: {relative_path}")

    def request_tree_refresh(self) -> None:
        try:
            self.app.call_from_thread(lambda: self.dispatch(ScheduleTreeRefresh()))
        except RuntimeError:
            self.app.report_warning(
                "watcher",
                "request tree refresh",
                "Tree refresh request dropped because the app is shutting down.",
            )

    def schedule_tree_refresh(self) -> None:
        if self.app._tree_refresh_pending:
            return
        self.app._tree_refresh_pending = True
        self.app.set_timer(0.15, self.reload_tree_from_watcher)

    def reload_tree_from_watcher(self) -> None:
        self.app._tree_refresh_pending = False
        self.tree.run("watcher tree reload", self.tree.widget.reload_root)

    def shutdown(self) -> None:
        for component in (self.tree, self.editor, self.terminal):
            component.shutdown()
        if self.app._workspace_watcher is not None:
            self.app._workspace_watcher.stop()
            self.app._workspace_watcher = None
        for terminal in self.app.query(TerminalPane):
            self.terminal.run("close terminal session", terminal.close_session)

    def _request_quit(self) -> None:
        dirty_buffers = self.editor.dirty_buffer_names()
        if dirty_buffers:
            self._confirm_quit_dirty_buffers(dirty_buffers)
            return
        self.app.exit()

    def _confirm_close_current_buffer(self, name: str) -> None:
        self.app.push_screen(
            ConfirmDialog(
                "Unsaved changes",
                f"{name} has unsaved changes. What do you want to do?",
                [
                    ("save", "Save And Close"),
                    ("discard", "Discard Changes"),
                    ("cancel", "Cancel"),
                ],
            ),
            callback=self._handle_close_current_confirmation,
        )

    def _handle_close_current_confirmation(self, choice: str | None) -> None:
        if choice == "save":
            self.editor.run("save file", self.editor.save_current)
            self.editor.run("close buffer", lambda: self.editor.widget.close_current(force=True))
            return
        if choice == "discard":
            self.editor.run("close buffer", lambda: self.editor.widget.close_current(force=True))

    def _confirm_quit_dirty_buffers(self, dirty_buffers: list[str]) -> None:
        names = ", ".join(dirty_buffers[:3])
        suffix = "" if len(dirty_buffers) <= 3 else ", ..."
        self.app.push_screen(
            ConfirmDialog(
                "Unsaved buffers",
                f"You have unsaved buffers: {names}{suffix}. What do you want to do?",
                [
                    ("save", "Save All And Quit"),
                    ("discard", "Discard And Quit"),
                    ("cancel", "Cancel"),
                ],
            ),
            callback=self._handle_quit_confirmation,
        )

    def _handle_quit_confirmation(self, choice: str | None) -> None:
        if choice == "save":
            self.editor.run("save all", self.editor.save_dirty_buffers)
            self.app.exit()
            return
        if choice == "discard":
            self.app.exit()
