from pathlib import Path

from textual import events
from textual.geometry import Size

from textual_plus.services.terminal_buffers import TerminalBuffer
from textual_plus.services.terminal_session import TerminalSession
from textual_plus.widgets.terminal import TerminalPane, compute_terminal_dimensions
from textual_plus.widgets.terminal_tabs import TerminalTabs


def test_terminal_dimensions_fall_back_to_inner_box_size() -> None:
    columns, rows = compute_terminal_dimensions(Size(80, 12))

    assert (columns, rows) == (78, 10)


def test_terminal_dimensions_prefer_content_size_when_available() -> None:
    columns, rows = compute_terminal_dimensions(Size(80, 12), Size(60, 8))

    assert (columns, rows) == (60, 8)

def test_terminal_translate_key_preserves_app_shortcuts() -> None:
    pane = TerminalPane(Path("."))

    assert pane._translate_key(events.Key("ctrl+t", None)) is None


def test_terminal_translate_key_ignores_non_letter_ctrl_shortcuts() -> None:
    pane = TerminalPane(Path("."))

    assert pane._translate_key(events.Key("ctrl+/", None)) is None


def test_terminal_translate_key_supports_alt_sequences() -> None:
    pane = TerminalPane(Path("."))

    assert pane._translate_key(events.Key("alt+x", "x")) == "\x1bx"


def test_terminal_tabs_post_selected_index_on_click() -> None:
    tabs = TerminalTabs()
    tabs.update_tabs(
        [
            TerminalBuffer(name="term 1", session=TerminalSession(Path("."))),
            TerminalBuffer(name="term 2", session=TerminalSession(Path("."))),
        ],
        0,
    )
    messages: list[int] = []
    tabs.post_message = lambda message: messages.append(message.index)  # type: ignore[assignment]

    import asyncio

    async def scenario() -> None:
        await tabs.on_mouse_down(events.MouseDown(tabs, 11, 0, 0, 0, 1, False, False, False))

    asyncio.run(scenario())

    assert messages == [1]


def test_terminal_restart_replaces_crashed_session() -> None:
    pane = TerminalPane(Path("."))
    pane._mounted = True
    pane._update_tabs = lambda: None  # type: ignore[assignment]
    pane._refresh_display = lambda force=False: None  # type: ignore[assignment]
    pane._terminal_dimensions = lambda size=None: (80, 24)  # type: ignore[assignment]

    crashed = TerminalSession(Path("."))
    crashed.state = "crashed"
    buffer = TerminalBuffer(name="term 1", session=crashed, exited_code=1)
    pane.terminals = [buffer]
    pane.current_index = 0

    def fake_start(target: TerminalBuffer, columns: int, rows: int) -> None:
        target.session.state = "active"

    pane._start_buffer_session = fake_start  # type: ignore[assignment]

    assert pane.restart_current_terminal() is True
    assert pane.current_terminal is not None
    assert pane.current_terminal.session is not crashed
    assert pane.current_terminal.session.state == "active"
    assert pane.current_terminal.exited_code is None


def test_terminal_insert_text_restarts_before_feeding() -> None:
    pane = TerminalPane(Path("."))
    pane._mounted = True
    pane._update_tabs = lambda: None  # type: ignore[assignment]
    pane._refresh_display = lambda force=False: None  # type: ignore[assignment]
    pane._terminal_dimensions = lambda size=None: (80, 24)  # type: ignore[assignment]

    fed: list[str] = []

    class DummySession:
        def __init__(self) -> None:
            self.state = "exited"

        def close(self) -> None:
            self.state = "closed"

        def feed(self, text: str) -> None:
            fed.append(text)

    buffer = TerminalBuffer(name="term 1", session=DummySession())  # type: ignore[arg-type]
    pane.terminals = [buffer]
    pane.current_index = 0

    def fake_start(target: TerminalBuffer, columns: int, rows: int) -> None:
        target.session.feed = lambda text: fed.append(text)  # type: ignore[method-assign]
        target.session.state = "active"

    pane._start_buffer_session = fake_start  # type: ignore[assignment]

    assert pane.insert_text("echo hi") is True
    assert fed == ["echo hi"]


def test_terminal_insert_text_returns_false_when_restart_leaves_session_unavailable() -> None:
    pane = TerminalPane(Path("."))
    pane._mounted = True
    pane._update_tabs = lambda: None  # type: ignore[assignment]
    pane._refresh_display = lambda force=False: None  # type: ignore[assignment]
    pane._terminal_dimensions = lambda size=None: (80, 24)  # type: ignore[assignment]

    class DummySession:
        def __init__(self) -> None:
            self.state = "exited"

        def close(self) -> None:
            self.state = "closed"

        def feed(self, text: str) -> None:
            raise AssertionError(f"feed should not be called with {text!r}")

    buffer = TerminalBuffer(name="term 1", session=DummySession())  # type: ignore[arg-type]
    pane.terminals = [buffer]
    pane.current_index = 0

    def fake_start(target: TerminalBuffer, columns: int, rows: int) -> None:
        target.session.state = "crashed"

    pane._start_buffer_session = fake_start  # type: ignore[assignment]

    assert pane.insert_text("echo hi") is False
