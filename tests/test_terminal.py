from pathlib import Path

from textual import events
from textual.geometry import Size

from textual_plus.widgets.terminal import compute_terminal_dimensions
from textual_plus.widgets.terminal import TerminalPane


def test_terminal_dimensions_fall_back_to_inner_box_size() -> None:
    columns, rows = compute_terminal_dimensions(Size(80, 12))

    assert (columns, rows) == (78, 10)


def test_terminal_dimensions_prefer_content_size_when_available() -> None:
    columns, rows = compute_terminal_dimensions(Size(80, 12), Size(60, 8))

    assert (columns, rows) == (60, 8)

def test_terminal_translate_key_preserves_app_shortcuts() -> None:
    pane = TerminalPane(Path("."))

    assert pane._translate_key(events.Key("ctrl+t", None)) is None


def test_terminal_translate_key_supports_alt_sequences() -> None:
    pane = TerminalPane(Path("."))

    assert pane._translate_key(events.Key("alt+x", "x")) == "\x1bx"
