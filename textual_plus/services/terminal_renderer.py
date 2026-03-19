from __future__ import annotations

from rich.segment import Segment
from rich.text import Text
from textual.geometry import Size
from textual.strip import Strip

from textual_plus.services.terminal_buffers import TerminalBuffer


def compute_terminal_dimensions(size: Size, content_size: Size | None = None) -> tuple[int, int]:
    if content_size is not None and content_size.width > 0 and content_size.height > 0:
        return max(content_size.width, 20), max(content_size.height, 2)

    return max((size.width or 80) - 2, 20), max((size.height or 12) - 2, 2)


def render_terminal_text(
    lines: list[str],
    cursor_x: int | None = None,
    cursor_y: int | None = None,
) -> Text:
    if not lines:
        lines = [""]

    rendered = Text()

    for row, line in enumerate(lines):
        if row:
            rendered.append("\n")

        if cursor_x is None or cursor_y is None or row != cursor_y:
            rendered.append(line)
            continue

        padded_line = line
        if cursor_x >= len(padded_line):
            padded_line = padded_line.ljust(cursor_x + 1)

        rendered.append(padded_line[:cursor_x])
        cursor_cell = padded_line[cursor_x] if cursor_x < len(padded_line) else " "
        rendered.append(cursor_cell, style="bold #0b1014 on #66d9ef")
        rendered.append(padded_line[cursor_x + 1 :])

    return rendered


def build_terminal_strips(screen, viewport_height: int = 0) -> list[Strip]:
    history_lines = list(screen.history.top)

    live_rows = 1
    for row_index, row in screen.buffer.items():
        if any(char.data != " " for char in row.values()):
            live_rows = max(live_rows, row_index + 1)
    cursor = getattr(screen, "cursor", None)
    if cursor is not None and not cursor.hidden:
        live_rows = max(live_rows, cursor.y + 1)

    strips: list[Strip] = []
    total_rows = history_lines + [screen.buffer.get(row, {}) for row in range(live_rows)]

    for row in total_rows:
        line = _build_line_text(row)
        strips.append(Strip([Segment(line)], max(len(line), 1)))

    return bottom_align_strips(strips, viewport_height)


def build_terminal_buffer_strips(terminal: TerminalBuffer | None, viewport_height: int = 0) -> tuple[list[Strip], str | None]:
    if terminal is None:
        return _message_strips(" no terminal available ", viewport_height), None

    if terminal.status == "crashed":
        message = terminal.status_message or "terminal crashed"
        return _message_strips(f" terminal unavailable: {message} ", viewport_height), message

    screen = terminal.session.screen
    if screen is None:
        message = terminal.status_message or "starting terminal..."
        return _message_strips(f" {message} ", viewport_height), None

    try:
        return build_terminal_strips(screen, viewport_height), None
    except Exception as exc:
        message = f"{type(exc).__name__}: {exc}"
        terminal.mark_degraded(message)
        return _fallback_output_strips(terminal, viewport_height), message


def bottom_align_strips(strips: list[Strip], viewport_height: int) -> list[Strip]:
    if not strips:
        strips = [Strip.blank(1)]
    if viewport_height > len(strips):
        padding = [Strip.blank(1) for _ in range(viewport_height - len(strips))]
        strips = padding + strips
    return strips


def _build_line_text(row: dict[int, object]) -> str:
    last_column = 0
    for column, char in row.items():
        data = getattr(char, "data", " ")
        if data != " ":
            last_column = max(last_column, column + 1)

    if last_column == 0:
        return ""

    return "".join(getattr(row.get(column), "data", " ") for column in range(last_column))


def _fallback_output_strips(terminal: TerminalBuffer, viewport_height: int) -> list[Strip]:
    lines = terminal.fallback_lines()
    if not lines:
        lines = [terminal.status_message or " terminal degraded "]
    strips = [Strip([Segment(line)], max(len(line), 1)) for line in lines]
    return bottom_align_strips(strips, viewport_height)


def _message_strips(message: str, viewport_height: int) -> list[Strip]:
    return bottom_align_strips([Strip([Segment(message)], max(len(message), 1))], viewport_height)
