from pathlib import Path

import textual_plus.services.app_controller as app_controller_module
from textual_plus.app import TextualPlusApp
from textual_plus.config import AppConfig
from textual_plus.services.buffers import Buffer
from textual_plus.services.file_watcher import WorkspaceWatcher
from textual_plus.services.terminal_buffers import TerminalBuffer
from textual_plus.services.terminal_session import TerminalSession
from textual_plus.widgets.editor import EditorView
from textual_plus.widgets.status_bar import StatusBar
from textual_plus.widgets.terminal import TerminalPane


def test_safe_action_wrapper_reports_failure(tmp_path: Path) -> None:
    app = TextualPlusApp(AppConfig(workspace=tmp_path, watch_workspace=False))

    class StatusBarStub:
        def __init__(self) -> None:
            self.messages: list[str] = []

        def set_status(self, text: str) -> None:
            self.messages.append(text)

    status_bar = StatusBarStub()
    app.query_one = lambda *args, **kwargs: status_bar  # type: ignore[assignment]

    def explode() -> None:
        raise RuntimeError("boom")

    assert app._run_guarded("explode", explode) is False
    assert status_bar.messages[-1] == "explode failed: RuntimeError"
    assert app.controller.state.component("editor").healthy is False
    assert app.controller.state.component("tree").healthy is True


def test_component_state_recovers_after_successful_action(tmp_path: Path) -> None:
    app = TextualPlusApp(AppConfig(workspace=tmp_path, watch_workspace=False))

    class StatusBarStub:
        def set_status(self, text: str) -> None:
            self.text = text

    app.query_one = lambda *args, **kwargs: StatusBarStub()  # type: ignore[assignment]

    def explode() -> None:
        raise RuntimeError("boom")

    assert app.controller.terminal.run("explode", explode) is False
    assert app.controller.state.component("terminal").healthy is False

    assert app.controller.terminal.run("recover", lambda: None) is True
    assert app.controller.state.component("terminal").healthy is True
    assert app.controller.state.component("terminal").last_error is None


def test_workspace_watcher_stop_is_idempotent(tmp_path: Path) -> None:
    watcher = WorkspaceWatcher(tmp_path, lambda: None)

    watcher.stop()
    watcher.stop()


def test_terminal_buffer_marks_crashed_session() -> None:
    session = TerminalSession(Path("."))
    session.state = "crashed"
    buffer = TerminalBuffer(name="term 1", session=session)

    assert buffer.display_name == "term 1!"


def test_terminal_session_close_is_idempotent() -> None:
    session = TerminalSession(Path("."))

    session.close()
    session.close()

    assert session.state == "closed"


def test_close_buffer_uses_confirmation_dialog_for_dirty_buffer(tmp_path: Path) -> None:
    app = TextualPlusApp(AppConfig(workspace=tmp_path, watch_workspace=False))

    class StatusBarStub:
        def set_status(self, text: str) -> None:
            self.text = text

    class EditorStub:
        def __init__(self) -> None:
            self.current_buffer = Buffer(path=Path("draft.py"), dirty=True)
            self.closed_forced = False
            self.saved = False

        def dirty_buffers(self) -> list[Buffer]:
            return [self.current_buffer]

        def close_current(self, force: bool = False) -> bool:
            self.closed_forced = force
            return True

        def save_current(self) -> None:
            self.saved = True
            self.current_buffer.dirty = False

    status = StatusBarStub()
    editor = EditorStub()
    captured: dict[str, object] = {}

    def query_one(selector, *args, **kwargs):
        if selector is StatusBar:
            return status
        if selector is EditorView:
            return editor
        raise AssertionError(f"Unexpected selector: {selector!r}")

    app.query_one = query_one  # type: ignore[assignment]
    app.push_screen = lambda screen, callback=None: captured.update(screen=screen, callback=callback)  # type: ignore[assignment]

    assert app.controller.close_buffer() is True
    assert "callback" in captured

    callback = captured["callback"]
    assert callable(callback)
    callback("save")

    assert editor.saved is True
    assert editor.closed_forced is True


def test_request_quit_uses_confirmation_dialog_for_dirty_buffers(tmp_path: Path) -> None:
    app = TextualPlusApp(AppConfig(workspace=tmp_path, watch_workspace=False))

    class StatusBarStub:
        def set_status(self, text: str) -> None:
            self.text = text

    class EditorStub:
        def __init__(self) -> None:
            self.current_buffer = Buffer(path=Path("draft.py"), dirty=True)
            self.saved_count = 0

        def dirty_buffers(self) -> list[Buffer]:
            return [self.current_buffer]

        def save_dirty_buffers(self) -> int:
            self.saved_count += 1
            self.current_buffer.dirty = False
            return 1

    status = StatusBarStub()
    editor = EditorStub()
    captured: dict[str, object] = {}
    exited = {"value": False}

    def query_one(selector, *args, **kwargs):
        if selector is StatusBar:
            return status
        if selector is EditorView:
            return editor
        raise AssertionError(f"Unexpected selector: {selector!r}")

    app.query_one = query_one  # type: ignore[assignment]
    app.push_screen = lambda screen, callback=None: captured.update(screen=screen, callback=callback)  # type: ignore[assignment]
    app.exit = lambda *args, **kwargs: exited.__setitem__("value", True)  # type: ignore[assignment]

    assert app.controller.request_quit() is True
    callback = captured["callback"]
    assert callable(callback)
    callback("save")

    assert editor.saved_count == 1
    assert exited["value"] is True


def test_delete_dirty_file_uses_confirmation_dialog(tmp_path: Path) -> None:
    app = TextualPlusApp(AppConfig(workspace=tmp_path, watch_workspace=False))
    target = tmp_path / "draft.py"
    deleted: list[Path] = []

    class StatusBarStub:
        def set_status(self, text: str) -> None:
            self.text = text

    class FileTreeStub:
        def reload_root(self) -> None:
            self.reloaded = True

        def set_active_path(self, path: Path | None) -> None:
            self.active_path = path

    class EditorStub:
        def __init__(self) -> None:
            self.current_buffer = Buffer(path=target, dirty=True)
            self.saved_paths: list[Path] = []
            self.closed_root: Path | None = None

        def dirty_paths_under(self, path: Path) -> list[Path]:
            return [target] if path == target else []

        def save_paths(self, paths: list[Path]) -> bool:
            self.saved_paths.extend(paths)
            return True

        def close_paths_under(self, path: Path, force: bool = False) -> bool:
            self.closed_root = path if force else None
            return True

    status = StatusBarStub()
    tree = FileTreeStub()
    editor = EditorStub()
    captured: dict[str, object] = {}
    original_delete_path = app_controller_module.delete_path

    def query_one(selector, *args, **kwargs):
        if selector is StatusBar:
            return status
        if selector is EditorView:
            return editor
        if selector.__name__ == "FileTree":
            return tree
        raise AssertionError(f"Unexpected selector: {selector!r}")

    app.query_one = query_one  # type: ignore[assignment]
    app.push_screen = lambda screen, callback=None: captured.update(screen=screen, callback=callback)  # type: ignore[assignment]
    app_controller_module.delete_path = lambda root, path: deleted.append(path)

    try:
        assert app.controller.handle_tree_context_action(target, "delete_path") is True
        callback = captured["callback"]
        assert callable(callback)
        callback("save")
    finally:
        app_controller_module.delete_path = original_delete_path

    assert editor.saved_paths == [target]
    assert editor.closed_root == target
    assert deleted == [target]


def test_schedule_tree_refresh_coalesces_pending_updates(tmp_path: Path) -> None:
    app = TextualPlusApp(AppConfig(workspace=tmp_path, watch_workspace=False))
    scheduled: list[tuple[float, object]] = []

    app.set_timer = lambda delay, callback: scheduled.append((delay, callback))  # type: ignore[assignment]

    app.controller.schedule_tree_refresh()
    app.controller.schedule_tree_refresh()

    assert len(scheduled) == 1
    assert scheduled[0][0] == 0.15


def test_paste_relative_path_uses_shell_safe_terminal_insert(tmp_path: Path) -> None:
    app = TextualPlusApp(AppConfig(workspace=tmp_path, watch_workspace=False))
    target = tmp_path / "folder name" / "draft file.py"
    target.parent.mkdir()
    target.write_text("print('hi')\n", encoding="utf-8")

    class StatusBarStub:
        def set_status(self, text: str) -> None:
            self.text = text

    class EditorStub:
        has_focus_within = False

        def insert_text(self, text: str) -> bool:
            raise AssertionError(f"editor insert should not be used: {text}")

    class TerminalStub:
        def __init__(self) -> None:
            self.added: list[str] = []
            self.focused = False

        def add_path(self, path: str) -> bool:
            self.added.append(path)
            return True

        def focus(self) -> None:
            self.focused = True

    status = StatusBarStub()
    editor = EditorStub()
    terminal = TerminalStub()

    def query_one(selector, *args, **kwargs):
        if selector is StatusBar:
            return status
        if selector is EditorView:
            return editor
        if selector is TerminalPane:
            return terminal
        raise AssertionError(f"Unexpected selector: {selector!r}")

    app.query_one = query_one  # type: ignore[assignment]

    app.controller._paste_relative_path(target)

    assert terminal.added == ["folder name/draft file.py"]
    assert terminal.focused is True
    assert status.text == "Pasted shell-safe path into terminal: folder name/draft file.py"


def test_open_workspace_switches_widgets_and_state(tmp_path: Path) -> None:
    app = TextualPlusApp(AppConfig(workspace=tmp_path, watch_workspace=False))
    target = tmp_path / "other-project"
    target.mkdir()

    class StatusBarStub:
        def __init__(self) -> None:
            self.messages: list[str] = []

        def set_status(self, text: str) -> None:
            self.messages.append(text)

        def set_diagnostics(self, text: str | None) -> None:
            self.diagnostics = text

    class TreeStub:
        def __init__(self) -> None:
            self.workspace = None

        def set_workspace(self, workspace) -> None:
            self.workspace = workspace

    class EditorStub:
        def __init__(self) -> None:
            self.reset_count = 0

        def dirty_buffers(self) -> list[Buffer]:
            return []

        def reset_workspace(self) -> None:
            self.reset_count += 1

    class TerminalStub:
        def __init__(self) -> None:
            self.reset_paths: list[Path] = []

        def reset_workspace(self, path: Path) -> None:
            self.reset_paths.append(path)

    status = StatusBarStub()
    tree = TreeStub()
    editor = EditorStub()
    terminal = TerminalStub()

    def query_one(selector, *args, **kwargs):
        if selector is StatusBar:
            return status
        if selector is EditorView:
            return editor
        if selector is TerminalPane:
            return terminal
        if selector.__name__ == "FileTree":
            return tree
        raise AssertionError(f"Unexpected selector: {selector!r}")

    app.query_one = query_one  # type: ignore[assignment]

    app.controller._handle_workspace_switcher_selection(str(target))

    assert app.workspace.root == target
    assert app.controller.state.workspace.root == target
    assert tree.workspace.root == target
    assert editor.reset_count == 1
    assert terminal.reset_paths == [target]
    assert status.messages[-1] == f"Workspace: {target}"


def test_open_workspace_prompts_for_dirty_buffers(tmp_path: Path) -> None:
    app = TextualPlusApp(AppConfig(workspace=tmp_path, watch_workspace=False))
    target = tmp_path / "other-project"
    target.mkdir()

    class StatusBarStub:
        def set_status(self, text: str) -> None:
            self.text = text

        def set_diagnostics(self, text: str | None) -> None:
            self.diagnostics = text

    class EditorStub:
        def dirty_buffers(self) -> list[Buffer]:
            return [Buffer(path=Path("draft.py"), dirty=True)]

    status = StatusBarStub()
    editor = EditorStub()
    captured: dict[str, object] = {}

    def query_one(selector, *args, **kwargs):
        if selector is StatusBar:
            return status
        if selector is EditorView:
            return editor
        raise AssertionError(f"Unexpected selector: {selector!r}")

    app.query_one = query_one  # type: ignore[assignment]
    app.push_screen = lambda screen, callback=None: captured.update(screen=screen, callback=callback)  # type: ignore[assignment]

    app.controller._handle_workspace_switcher_selection(str(target))

    callback = captured["callback"]
    assert callable(callback)
