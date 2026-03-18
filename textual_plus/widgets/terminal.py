from __future__ import annotations

from rich.text import Text
from textual.geometry import Size
from textual.widgets import Static

from textual_plus.services.terminal_session import TerminalSession


KEY_MAP = {
    "enter": "\r",
    "tab": "\t",
    "backspace": "\x7f",
    "delete": "\x1b[3~",
    "escape": "\x1b",
    "up": "\x1b[A",
    "down": "\x1b[B",
    "right": "\x1b[C",
    "left": "\x1b[D",
    "home": "\x1b[H",
    "end": "\x1b[F",
    "pageup": "\x1b[5~",
    "pagedown": "\x1b[6~",
}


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


class TerminalPane(Static, can_focus=True):
    def __init__(self, cwd, scrollback: int = 2000) -> None:
        super().__init__(id="terminal-pane")
        self.cwd = cwd
        self.scrollback = scrollback
        self.session: TerminalSession | None = None
        self.border_title = "terminal"

    def on_mount(self) -> None:
        self.start_session()

    def start_session(self) -> None:
        columns, rows = self._terminal_dimensions()
        self.session = TerminalSession(self.cwd, scrollback=self.scrollback)
        self.session.start(
            columns=columns,
            rows=rows,
            on_output=lambda data: self.app.call_from_thread(self._ingest_output, data),
            on_exit=lambda code: self.app.call_from_thread(self._handle_exit, code),
        )
        self.refresh()

    def _ingest_output(self, data: str) -> None:
        if self.session is None or self.session.stream is None:
            return
        self.session.stream.feed(data)
        self.refresh()

    def _handle_exit(self, code: int | None) -> None:
        self.border_title = f"terminal (exited {code})"
        self.refresh()

    def render(self) -> Text:
        if self.session is None or self.session.screen is None:
            return Text(" starting terminal... ")

        screen = self.session.screen
        cursor = getattr(screen, "cursor", None)
        lines = [line.rstrip() for line in screen.display]
        return render_terminal_text(
            lines,
            getattr(cursor, "x", None),
            getattr(cursor, "y", None),
        )

    def on_resize(self, event) -> None:
        if self.session is None:
            return
        columns, rows = self._terminal_dimensions(event.size)
        self.session.resize(columns, rows)
        self.refresh()

    def on_key(self, event) -> None:
        if self.session is None:
            return

        payload = self._translate_key(event)
        if payload is None:
            return

        self.session.feed(payload)
        event.stop()
        event.prevent_default()

    def _translate_key(self, event) -> str | None:
        if event.key.startswith("ctrl+") and len(event.key) == 6:
            letter = event.key[-1]
            return chr(ord(letter.lower()) - 96)
        if event.key in KEY_MAP:
            return KEY_MAP[event.key]
        if event.character:
            return event.character
        return None

    def close_session(self) -> None:
        if self.session is not None:
            self.session.close()

    def _terminal_dimensions(self, size: Size | None = None) -> tuple[int, int]:
        current_size = size or self.size
        content_size = getattr(self, "content_size", None)
        return compute_terminal_dimensions(current_size, content_size)
