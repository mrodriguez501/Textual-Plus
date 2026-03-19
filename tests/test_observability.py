from pathlib import Path

from textual_plus.app import TextualPlusApp
from textual_plus.config import AppConfig
from textual_plus.services.diagnostics import AppDiagnostics
from textual_plus.widgets.status_bar import StatusBar


def test_app_diagnostics_writes_structured_log(tmp_path: Path) -> None:
    diagnostics = AppDiagnostics(workspace=tmp_path, log_dir=tmp_path / "logs")

    try:
        raise RuntimeError("boom")
    except RuntimeError as exc:
        record = diagnostics.exception("editor", "save file", exc, path=tmp_path / "draft.py")

    assert record.component == "editor"
    assert diagnostics.store.count() == 1
    assert diagnostics.log_path.exists() is True
    contents = diagnostics.log_path.read_text(encoding="utf-8")
    assert '"component": "editor"' not in contents
    assert 'component="editor"' in contents
    assert 'action="save file"' in contents
    assert 'path="' in contents


def test_component_failure_updates_diagnostics_surface(tmp_path: Path) -> None:
    app = TextualPlusApp(
        AppConfig(
            workspace=tmp_path,
            watch_workspace=False,
            log_dir=tmp_path / "logs",
        )
    )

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

    def explode() -> None:
        raise RuntimeError("boom")

    assert app._run_guarded("explode", explode) is False
    assert status_bar.messages[-1] == "explode failed: RuntimeError"
    assert status_bar.diagnostics[-1] is not None
    assert "editor error" in status_bar.diagnostics[-1]
    assert app.controller.state.component("editor").healthy is False


def test_status_bar_renders_latest_diagnostics() -> None:
    status_bar = StatusBar()
    captured: list[str] = []
    status_bar.update = lambda text: captured.append(text)  # type: ignore[assignment]

    status_bar.set_status("Workspace: /tmp/demo")
    status_bar.set_diagnostics("1 issue(s) | terminal warning: startup failed")

    assert captured[-1] == " Workspace: /tmp/demo | 1 issue(s) | terminal warning: startup failed"
