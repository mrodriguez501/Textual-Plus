import pyte

from textual_plus.widgets.terminal import render_terminal_text
from textual_plus.widgets.terminal import build_terminal_strips


def test_terminal_render_highlights_cursor_cell() -> None:
    rendered = render_terminal_text(["hello"], 1, 0)

    assert rendered.plain == "hello"
    assert len(rendered.spans) == 1
    assert rendered.spans[0].start == 1
    assert rendered.spans[0].end == 2


def test_terminal_render_pads_line_when_cursor_is_past_text() -> None:
    rendered = render_terminal_text([""], 2, 0)

    assert rendered.plain == "   "
    assert len(rendered.spans) == 1
    assert rendered.spans[0].start == 2
    assert rendered.spans[0].end == 3


def test_terminal_strips_bottom_align_short_content() -> None:
    screen = pyte.HistoryScreen(20, 6, history=20)
    stream = pyte.Stream(screen)
    stream.feed("prompt")

    strips = build_terminal_strips(screen, viewport_height=4)

    assert len(strips) == 4
    assert strips[-1].text.startswith("prompt")
    assert strips[0].text.strip() == ""
