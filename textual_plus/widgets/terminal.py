from __future__ import annotations

from pathlib import Path

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.geometry import Size
from textual.widgets import Static

from textual_plus.services.terminal_buffers import TerminalBuffer
from textual_plus.services.terminal_session import TerminalSession
from textual_plus.widgets.terminal_tabs import TerminalTabs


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

APP_SHORTCUTS = {
    "ctrl+s",
    "ctrl+o",
    "ctrl+e",
    "ctrl+t",
    "ctrl+n",
    "ctrl+p",
    "ctrl+b",
    "ctrl+r",
    "ctrl+q",
    "f2",
    "f3",
    "f4",
    "f5",
    "f6",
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


class TerminalDisplay(Static):
    def __init__(self) -> None:
        super().__init__(id="terminal-display")


class TerminalPane(Vertical, can_focus=True):
    def __init__(self, cwd: Path, scrollback: int = 2000) -> None:
        super().__init__(id="terminal-pane")
        self.cwd = cwd
        self.scrollback = scrollback
        self.terminals: list[TerminalBuffer] = []
        self.current_index = -1
        self._terminal_counter = 0
        self.border_title = "terminal"

    def compose(self) -> ComposeResult:
        yield TerminalTabs(id="terminal-tabs")
        yield TerminalDisplay()

    @property
    def tabs(self) -> TerminalTabs:
        return self.query_one("#terminal-tabs", TerminalTabs)

    @property
    def display_widget(self) -> TerminalDisplay:
        return self.query_one("#terminal-display", TerminalDisplay)

    @property
    def current_terminal(self) -> TerminalBuffer | None:
        if self.current_index < 0 or self.current_index >= len(self.terminals):
            return None
        return self.terminals[self.current_index]

    def on_mount(self) -> None:
        self.new_terminal()

    def new_terminal(self) -> None:
        columns, rows = self._terminal_dimensions()
        self._terminal_counter += 1
        buffer = TerminalBuffer(
            name=f"term {self._terminal_counter}",
            session=TerminalSession(self.cwd, scrollback=self.scrollback),
        )
        self.terminals.append(buffer)
        self.current_index = len(self.terminals) - 1
        buffer.session.start(
            columns=columns,
            rows=rows,
            on_output=lambda data, target=buffer: self.app.call_from_thread(
                self._ingest_output,
                target,
                data,
            ),
            on_exit=lambda code, target=buffer: self.app.call_from_thread(
                self._handle_exit,
                target,
                code,
            ),
        )
        self._update_tabs()
        self._refresh_display()

    def next_terminal(self) -> None:
        if len(self.terminals) < 2:
            return
        self.current_index = (self.current_index + 1) % len(self.terminals)
        self._update_tabs()
        self._refresh_display()

    def previous_terminal(self) -> None:
        if len(self.terminals) < 2:
            return
        self.current_index = (self.current_index - 1) % len(self.terminals)
        self._update_tabs()
        self._refresh_display()

    def close_current_terminal(self) -> None:
        if self.current_index < 0:
            return
        buffer = self.terminals.pop(self.current_index)
        buffer.session.close()
        if not self.terminals:
            self.current_index = -1
            self.new_terminal()
            return
        self.current_index = min(self.current_index, len(self.terminals) - 1)
        self._update_tabs()
        self._refresh_display()

    def _ingest_output(self, buffer: TerminalBuffer, data: str) -> None:
        session = buffer.session
        if session.stream is None:
            return
        session.stream.feed(data)
        if buffer is self.current_terminal:
            self._refresh_display()

    def _handle_exit(self, buffer: TerminalBuffer, code: int | None) -> None:
        buffer.exited_code = code
        self._update_tabs()
        if buffer is self.current_terminal:
            self._refresh_display()

    def _refresh_display(self) -> None:
        self.display_widget.update(self._render_current_terminal())
        self.refresh()

    def _render_current_terminal(self) -> Text:
        terminal = self.current_terminal
        if terminal is None or terminal.session.screen is None:
            return Text(" starting terminal... ")

        screen = terminal.session.screen
        cursor = getattr(screen, "cursor", None)
        lines = [line.rstrip() for line in screen.display]
        return render_terminal_text(
            lines,
            getattr(cursor, "x", None),
            getattr(cursor, "y", None),
        )

    def _update_tabs(self) -> None:
        self.tabs.update_tabs(self.terminals, self.current_index)

    def on_resize(self, event) -> None:
        columns, rows = self._terminal_dimensions()
        for terminal in self.terminals:
            terminal.session.resize(columns, rows)
        self._refresh_display()

    def on_key(self, event) -> None:
        terminal = self.current_terminal
        if terminal is None:
            return

        payload = self._translate_key(event)
        if payload is None:
            return

        terminal.session.feed(payload)
        event.stop()
        event.prevent_default()

    def _translate_key(self, event) -> str | None:
        if event.key in APP_SHORTCUTS:
            return None
        if event.key.startswith("ctrl+") and len(event.key) == 6:
            letter = event.key[-1]
            return chr(ord(letter.lower()) - 96)
        if event.key in KEY_MAP:
            return KEY_MAP[event.key]
        if event.character:
            return event.character
        return None

    def close_session(self) -> None:
        for terminal in self.terminals:
            terminal.session.close()

    def _terminal_dimensions(self, size: Size | None = None) -> tuple[int, int]:
        current_size = size or self.display_widget.size
        content_size = getattr(self.display_widget, "content_size", None)
        return compute_terminal_dimensions(current_size, content_size)
