from pathlib import Path

from textual_plus.services.terminal_buffers import TerminalBuffer
from textual_plus.services.terminal_session import TerminalSession
from textual_plus.widgets.editor_tabs import EditorTabs
from textual_plus.widgets.status_bar import StatusBar
from textual_plus.widgets.terminal import TerminalDisplay, TerminalPane


def test_status_bar_skips_redundant_updates(monkeypatch) -> None:
    status_bar = StatusBar()
    updates: list[str] = []
    monkeypatch.setattr(status_bar, "update", lambda text: updates.append(text))

    status_bar.set_status("Workspace: test")
    status_bar.set_status("Workspace: test")
    status_bar.set_diagnostics("ok")
    status_bar.set_diagnostics("ok")

    assert updates == [" Workspace: test", " Workspace: test | ok"]


def test_editor_tabs_skip_redundant_renders(monkeypatch) -> None:
    tabs = EditorTabs()
    updates: list[str] = []
    monkeypatch.setattr(tabs, "update", lambda text: updates.append(text))
    buffer = type("BufferStub", (), {"display_name": "alpha.py"})()

    tabs.update_tabs([buffer], 0)
    tabs.update_tabs([buffer], 0)

    assert updates == ["[reverse] alpha.py [/reverse]"]


def test_terminal_display_reuses_cached_render(monkeypatch) -> None:
    display = TerminalDisplay()
    calls: list[int | None] = []

    def fake_build(terminal, viewport_height):
        calls.append(None if terminal is None else terminal.render_version)
        return [display._strips[0]], None

    monkeypatch.setattr("textual_plus.widgets.terminal.build_terminal_buffer_strips", fake_build)

    session = TerminalSession(Path("."))
    buffer = TerminalBuffer(name="term 1", session=session)

    display.sync_terminal(buffer, False)
    display.sync_terminal(buffer, False)
    buffer.touch()
    display.sync_terminal(buffer, False)

    assert calls == [0, 1]


def test_terminal_pane_coalesces_scheduled_refreshes(monkeypatch, tmp_path: Path) -> None:
    pane = TerminalPane(tmp_path)
    scheduled: list[tuple[float, object]] = []
    refreshes: list[bool] = []

    monkeypatch.setattr(pane, "set_timer", lambda delay, callback: scheduled.append((delay, callback)))
    monkeypatch.setattr(pane, "_refresh_display", lambda force=False: refreshes.append(force))

    pane._schedule_display_refresh()
    pane._schedule_display_refresh()

    assert len(scheduled) == 1
    delay, callback = scheduled[0]
    assert delay == 0.03

    callback()

    assert refreshes == [False]
    assert pane._refresh_pending is False
