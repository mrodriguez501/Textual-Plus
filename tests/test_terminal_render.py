from textual_plus.widgets.terminal import render_terminal_text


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
