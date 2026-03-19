import os
from pathlib import Path

import pyte

from textual_plus.services.terminal_buffers import TerminalBuffer
from textual_plus.services.terminal_renderer import build_terminal_buffer_strips
from textual_plus.services.terminal_session import TerminalSession


def test_terminal_session_marks_invalid_shell_as_crashed(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("SHELL", str(tmp_path / "missing-shell"))
    session = TerminalSession(tmp_path)
    exits: list[int | None] = []

    session.start(80, 24, on_output=lambda data: None, on_exit=lambda code: exits.append(code))

    assert session.state == "crashed"
    assert session.last_error == f"Configured shell does not exist: {tmp_path / 'missing-shell'}"
    assert exits == [None]


def test_terminal_buffer_enters_degraded_mode_when_renderer_fails() -> None:
    session = TerminalSession(Path("."))
    session.state = "active"
    session.screen = object()
    buffer = TerminalBuffer(name="term 1", session=session)
    buffer.record_output("line 1\nline 2\n")

    strips, error = build_terminal_buffer_strips(buffer, viewport_height=4)

    assert error is not None
    assert buffer.status == "degraded"
    assert strips[-1].text.strip() == buffer.status_message
    assert "line 2" in strips[-2].text


def test_terminal_buffer_prefers_live_screen_when_rendering_succeeds() -> None:
    screen = pyte.HistoryScreen(20, 6, history=20)
    stream = pyte.Stream(screen)
    stream.feed("prompt")

    session = TerminalSession(Path("."))
    session.state = "active"
    session.screen = screen
    buffer = TerminalBuffer(name="term 1", session=session)

    strips, error = build_terminal_buffer_strips(buffer, viewport_height=4)

    assert error is None
    assert buffer.status == "active"
    assert strips[-1].text.startswith("prompt")
