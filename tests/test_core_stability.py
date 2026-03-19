from pathlib import Path

from textual_plus.app import TextualPlusApp
from textual_plus.config import AppConfig
from textual_plus.services.file_watcher import WorkspaceWatcher
from textual_plus.services.terminal_buffers import TerminalBuffer
from textual_plus.services.terminal_session import TerminalSession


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
