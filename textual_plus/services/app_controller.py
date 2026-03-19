from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Callable

from textual_plus.services.files import delete_file
from textual_plus.services.workspace import WorkspaceState
from textual_plus.widgets.confirm_dialog import ConfirmDialog
from textual_plus.widgets.editor import EditorView
from textual_plus.widgets.file_tree import FileTree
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
            TreeContextMenu(relative_path, path.is_file()),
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

    def handle_file_selected(self, path: Path) -> bool:
        return self.editor.run("open file", lambda: self.editor.open_path(path))

    def handle_tree_context_requested(self, path: Path) -> bool:
        return self.tree.run("open tree menu", lambda: self.tree.open_context_menu(path))

    def handle_buffer_activated(self, buffer: Buffer) -> bool:
        return self.editor.run("activate buffer", lambda: self.editor.activate_buffer(buffer))

    def handle_buffer_saved(self, buffer: Buffer) -> bool:
        return self.editor.run("buffer saved", lambda: self.editor.buffer_saved(buffer))

    def handle_editor_status(self, text: str) -> bool:
        return self.editor.run("editor status", lambda: self.editor.show_status(text))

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
        if action == "delete_file":
            return self.tree.run("delete file", lambda: self._delete_tree_file(path))
        if action == "copy_relative_path":
            return self.tree.run("copy relative path", lambda: self._copy_relative_path(path))
        if action == "paste_relative_path":
            return self.editor.run("paste relative path", lambda: self._paste_relative_path(path))
        if action == "add_to_terminal":
            return self.terminal.run("add path to terminal", lambda: self._add_path_to_terminal(path))
        return True

    def _delete_tree_file(self, path: Path) -> None:
        if self.editor.is_path_dirty(path):
            self._confirm_delete_dirty_path(path)
            return
        try:
            delete_file(path)
        except ValueError as exc:
            self.app.report_warning("tree", "delete file", str(exc), path=path, status_text=str(exc))
            return
        self.editor.close_path(path, force=True)
        self.tree.widget.reload_root()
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
        if self.terminal.insert_text(relative_path):
            self.app.terminal.focus()
            self.app.set_status(f"Pasted relative path into terminal: {relative_path}")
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
            self.app.call_from_thread(self.schedule_tree_refresh)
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

    def _confirm_delete_dirty_path(self, path: Path) -> None:
        name = path.name
        self.app.push_screen(
            ConfirmDialog(
                "Delete file with unsaved changes",
                f"{name} has unsaved changes. Save before deleting, discard changes, or cancel?",
                [
                    ("save", "Save And Delete"),
                    ("discard", "Discard And Delete"),
                    ("cancel", "Cancel"),
                ],
            ),
            callback=lambda choice, target=path: self._handle_delete_dirty_path_confirmation(target, choice),
        )

    def _handle_delete_dirty_path_confirmation(self, path: Path, choice: str | None) -> None:
        if choice == "cancel" or choice is None:
            return
        if choice == "save" and not self.editor.run("save file", lambda: self.editor.save_path(path)):
            return
        if choice in {"save", "discard"}:
            try:
                delete_file(path)
            except ValueError as exc:
                self.app.report_warning("tree", "delete file", str(exc), path=path, status_text=str(exc))
                return
            self.editor.close_path(path, force=True)
            self.tree.widget.reload_root()
            self.app.set_status(f"Deleted: {relative_workspace_path(self.state.workspace.root, path)}")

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
