from pathlib import Path

from textual_plus.app import TextualPlusApp
from textual_plus.config import AppConfig
from textual_plus.services.commands import CloseBuffer, CommandBus, SaveFile, ShowEditorStatus
from textual_plus.services.notifications import NotificationService
from textual_plus.widgets.status_bar import StatusBar


def test_command_bus_dispatches_registered_command() -> None:
    bus = CommandBus()
    calls: list[str] = []
    bus.register(SaveFile, lambda command: calls.append(type(command).__name__))

    bus.dispatch(SaveFile())

    assert calls == ["SaveFile"]


def test_controller_registers_bus_handlers_for_app_actions(tmp_path: Path) -> None:
    app = TextualPlusApp(AppConfig(workspace=tmp_path, watch_workspace=False))

    class StatusBarStub:
        def __init__(self) -> None:
            self.messages: list[str] = []

        def set_status(self, text: str) -> None:
            self.messages.append(text)

        def set_diagnostics(self, text: str | None) -> None:
            self.diagnostics = text

    class EditorStub:
        def __init__(self) -> None:
            self.saved = False
            self.closed = False

        def save_current(self) -> None:
            self.saved = True

        def close_current(self) -> bool:
            self.closed = True
            return True

        def dirty_buffers(self) -> list[object]:
            return []

        @property
        def current_buffer(self):
            return type("BufferStub", (), {"name": "draft.py", "dirty": False})()

    status_bar = StatusBarStub()
    editor = EditorStub()

    def query_one(selector, *args, **kwargs):
        if selector is StatusBar:
            return status_bar
        selector_name = getattr(selector, "__name__", "")
        if selector_name == "EditorView":
            return editor
        raise AssertionError(f"Unexpected selector: {selector!r}")

    app.query_one = query_one  # type: ignore[assignment]

    assert app.controller.dispatch(SaveFile()) is True
    assert app.controller.dispatch(CloseBuffer()) is True

    assert editor.saved is True
    assert editor.closed is True


def test_notification_service_updates_status_and_diagnostics(tmp_path: Path) -> None:
    app = TextualPlusApp(AppConfig(workspace=tmp_path, watch_workspace=False, log_dir=tmp_path / "logs"))

    class StatusBarStub:
        def __init__(self) -> None:
            self.messages: list[str] = []
            self.diagnostics: list[str | None] = []

        def set_status(self, text: str) -> None:
            self.messages.append(text)

        def set_diagnostics(self, text: str | None) -> None:
            self.diagnostics.append(text)

    status_bar = StatusBarStub()
    app.query_one = lambda *args, **kwargs: status_bar  # type: ignore[assignment]
    notifications = NotificationService(app, app.diagnostics)

    notifications.set_status("Workspace: test")
    notifications.warning("editor", "save file", "disk full", status_text="save failed")

    assert status_bar.messages == ["Workspace: test", "save failed"]
    assert status_bar.diagnostics[-1] is not None
    assert "editor warning" in status_bar.diagnostics[-1]


def test_controller_dispatches_editor_status_command(tmp_path: Path) -> None:
    app = TextualPlusApp(AppConfig(workspace=tmp_path, watch_workspace=False))

    class StatusBarStub:
        def __init__(self) -> None:
            self.messages: list[str] = []

        def set_status(self, text: str) -> None:
            self.messages.append(text)

        def set_diagnostics(self, text: str | None) -> None:
            self.diagnostics = text

    status_bar = StatusBarStub()
    app.query_one = lambda *args, **kwargs: status_bar  # type: ignore[assignment]

    assert app.controller.dispatch(ShowEditorStatus("Saved draft.py")) is True
    assert status_bar.messages[-1] == "Saved draft.py"
