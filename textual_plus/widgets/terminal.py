from __future__ import annotations

import shlex
from pathlib import Path

from rich.segment import Segment
from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.events import Key, MouseScrollDown, MouseScrollUp, Paste
from textual.geometry import Size
from textual.scroll_view import ScrollView
from textual.strip import Strip

from textual_plus.services.terminal_buffers import TerminalBuffer
from textual_plus.services.terminal_session import TerminalSession
from textual_plus.widgets.terminal_tabs import TerminalTabs


KEY_MAP = {
    "enter": "\r",
    "tab": "\t",
    "shift+tab": "\x1b[Z",
    "backspace": "\x7f",
    "delete": "\x1b[3~",
    "insert": "\x1b[2~",
    "escape": "\x1b",
    "up": "\x1b[A",
    "down": "\x1b[B",
    "right": "\x1b[C",
    "left": "\x1b[D",
    "home": "\x1b[H",
    "end": "\x1b[F",
    "pageup": "\x1b[5~",
    "pagedown": "\x1b[6~",
    "f1": "\x1bOP",
    "f7": "\x1b[18~",
    "f8": "\x1b[19~",
    "f9": "\x1b[20~",
    "f10": "\x1b[21~",
    "f11": "\x1b[23~",
    "f12": "\x1b[24~",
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


class TerminalDisplay(ScrollView):
    def __init__(self) -> None:
        super().__init__(id="terminal-display")
        self._strips: list[Strip] = [Strip.blank(1)]
        self.last_render_error: str | None = None

    def sync_terminal(self, terminal: TerminalBuffer | None, follow_output: bool) -> None:
        if terminal is None:
            self._strips = [Strip([Segment(" no terminal available ")], len(" no terminal available "))]
            self.last_render_error = None
            width = max((strip.cell_length for strip in self._strips), default=1)
            self.virtual_size = Size(max(width, self.size.width, 1), max(len(self._strips), self.size.height, 1))
            self.refresh()
            return

        screen = terminal.session.screen
        if terminal.session.state == "crashed":
            message = terminal.session.last_error or "terminal crashed"
            self._strips = [Strip([Segment(f" terminal unavailable: {message} ")], max(len(message) + 23, 1))]
            self.last_render_error = message
        elif screen is None:
            self._strips = [Strip([Segment(" starting terminal... ")], len(" starting terminal... "))]
            self.last_render_error = None
        else:
            try:
                self._strips = build_terminal_strips(screen, self.size.height)
                self.last_render_error = None
            except Exception as exc:
                self.last_render_error = f"{type(exc).__name__}: {exc}"
                self._strips = self._build_fallback_strips(screen, self.size.height)

        width = max((strip.cell_length for strip in self._strips), default=1)
        height = max(len(self._strips), self.size.height, 1)
        self.virtual_size = Size(max(width, self.size.width, 1), height)
        self.refresh()
        if follow_output:
            target_y = self.max_scroll_y
            self.scroll_to(y=target_y, animate=False, force=True, immediate=True)

    def render_line(self, y: int) -> Strip:
        scroll_x = int(self.scroll_offset.x)
        scroll_y = int(self.scroll_offset.y)
        line_index = y + scroll_y

        if line_index < 0 or line_index >= len(self._strips):
            return Strip.blank(self.size.width, self.rich_style)

        return self._strips[line_index].crop_extend(
            scroll_x,
            scroll_x + self.size.width,
            self.rich_style,
        )

    def _build_fallback_strips(self, screen, viewport_height: int) -> list[Strip]:
        lines = list(screen.display)
        if not lines:
            lines = [""]
        strips = [Strip([Segment(line)], max(len(line), 1)) for line in lines]
        if viewport_height > len(strips):
            padding = [Strip.blank(1) for _ in range(viewport_height - len(strips))]
            strips = padding + strips
        return strips


class TerminalPane(Vertical, can_focus=True):
    def __init__(self, cwd: Path, scrollback: int = 2000) -> None:
        super().__init__(id="terminal-pane")
        self.cwd = cwd
        self.scrollback = scrollback
        self.terminals: list[TerminalBuffer] = []
        self.current_index = -1
        self._terminal_counter = 0
        self._follow_output = True
        self._mounted = False
        self._last_issue_key: tuple[str, str] | None = None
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
        self._mounted = True
        if not self.terminals:
            self.new_terminal()

    def new_terminal(self) -> None:
        if not self._mounted:
            return
        columns, rows = self._terminal_dimensions()
        self._terminal_counter += 1
        buffer = TerminalBuffer(
            name=f"term {self._terminal_counter}",
            session=TerminalSession(self.cwd, scrollback=self.scrollback),
        )
        self.terminals.append(buffer)
        self.current_index = len(self.terminals) - 1
        self._follow_output = True
        self._start_buffer_session(buffer, columns, rows)
        self._update_tabs()
        self._refresh_display()

    def restart_current_terminal(self) -> bool:
        buffer = self.current_terminal
        if buffer is None or not self._mounted:
            return False
        try:
            buffer.session.close()
        except Exception:
            pass

        columns, rows = self._terminal_dimensions()
        buffer.reset_session(TerminalSession(self.cwd, scrollback=self.scrollback))
        self._follow_output = True
        self._start_buffer_session(buffer, columns, rows)
        self._update_tabs()
        self._refresh_display()
        return buffer.session.state != "crashed"

    def next_terminal(self) -> None:
        if len(self.terminals) < 2:
            return
        self.current_index = (self.current_index + 1) % len(self.terminals)
        self._follow_output = True
        self._update_tabs()
        self._refresh_display()

    def previous_terminal(self) -> None:
        if len(self.terminals) < 2:
            return
        self.current_index = (self.current_index - 1) % len(self.terminals)
        self._follow_output = True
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
        self._follow_output = True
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

    def _start_buffer_session(self, buffer: TerminalBuffer, columns: int, rows: int) -> None:
        buffer.session.start(
            columns=columns,
            rows=rows,
            on_output=lambda data, target=buffer: self._dispatch_session_callback(
                "terminal output",
                self._ingest_output,
                target,
                data,
            ),
            on_exit=lambda code, target=buffer: self._dispatch_session_callback(
                "terminal exit",
                self._handle_exit,
                target,
                code,
            ),
        )

    def _dispatch_session_callback(self, action: str, callback, *args) -> None:
        try:
            self.app.call_from_thread(self._run_session_callback, action, callback, *args)
        except RuntimeError:
            self.app.report_warning(
                "terminal",
                action,
                "Terminal callback dropped because the app is shutting down.",
            )

    def _run_session_callback(self, action: str, callback, *args) -> None:
        try:
            callback(*args)
        except Exception as exc:
            self.app.report_exception(
                "terminal",
                action,
                exc,
                status_text=f"{action} failed: {type(exc).__name__}",
            )

    def _refresh_display(self) -> None:
        try:
            self.display_widget.sync_terminal(self.current_terminal, self._follow_output)
        except Exception as exc:
            self.border_subtitle = "terminal degraded"
            self._report_terminal_issue(
                "render-exception",
                f"{type(exc).__name__}: {exc}",
                lambda: self.app.report_exception(
                    "terminal",
                    "render terminal",
                    exc,
                    status_text=f"Terminal render degraded: {type(exc).__name__}",
                ),
            )
            return

        current = self.current_terminal
        if current is not None and current.session.state == "crashed":
            self.border_subtitle = "terminal degraded"
            message = current.session.last_error or "startup failed"
            self._report_terminal_issue(
                "session-crashed",
                message,
                lambda: self.app.report_warning(
                    "terminal",
                    "terminal session crashed",
                    message,
                    status_text=f"Terminal unavailable: {message}",
                ),
            )
        elif self.display_widget.last_render_error is not None:
            self.border_subtitle = "terminal degraded"
            message = self.display_widget.last_render_error
            self._report_terminal_issue(
                "render-fallback",
                message,
                lambda: self.app.report_warning(
                    "terminal",
                    "terminal fallback render",
                    message,
                    status_text=f"Terminal fallback active: {message}",
                ),
            )
        else:
            self.border_subtitle = None
            self._last_issue_key = None
        self.refresh()

    def _report_terminal_issue(self, kind: str, message: str, reporter) -> None:
        issue_key = (kind, message)
        if self._last_issue_key == issue_key:
            return
        self._last_issue_key = issue_key
        reporter()

    def _update_tabs(self) -> None:
        self.tabs.update_tabs(self.terminals, self.current_index)

    def on_resize(self, event) -> None:
        columns, rows = self._terminal_dimensions()
        for terminal in self.terminals:
            terminal.session.resize(columns, rows)
        self._refresh_display()

    def on_key(self, event: Key) -> None:
        terminal = self.current_terminal
        if terminal is None:
            return

        payload = self._translate_key(event)
        if payload is None:
            return

        if not self._ensure_current_terminal_ready():
            event.stop()
            event.prevent_default()
            return

        self._follow_output = True
        terminal.session.feed(payload)
        event.stop()
        event.prevent_default()

    def on_mouse_scroll_up(self, event: MouseScrollUp) -> None:
        self._follow_output = False
        self.display_widget.scroll_relative(y=-1, animate=False, immediate=True)
        event.stop()
        event.prevent_default()

    def on_mouse_scroll_down(self, event: MouseScrollDown) -> None:
        self.display_widget.scroll_relative(y=1, animate=False, immediate=True)
        self._follow_output = self.display_widget.scroll_y >= self.display_widget.max_scroll_y
        event.stop()
        event.prevent_default()

    def on_paste(self, event: Paste) -> None:
        terminal = self.current_terminal
        if terminal is None:
            return

        if not self._ensure_current_terminal_ready():
            event.stop()
            event.prevent_default()
            return

        self._follow_output = True
        terminal.session.feed(event.text)
        event.stop()
        event.prevent_default()

    def _translate_key(self, event: Key) -> str | None:
        if any(alias in APP_SHORTCUTS for alias in event.aliases):
            return None
        if event.key.startswith("ctrl+") and len(event.key) == 6:
            letter = event.key[-1]
            return chr(ord(letter.lower()) - 96)
        if event.key == "ctrl+space":
            return "\x00"
        if event.key.startswith("alt+") and event.character:
            return f"\x1b{event.character}"
        if event.key in KEY_MAP:
            return KEY_MAP[event.key]
        if event.character:
            return event.character
        return None

    def close_session(self) -> None:
        for terminal in self.terminals:
            terminal.session.close()

    def on_unmount(self) -> None:
        self._mounted = False
        self.close_session()

    def insert_text(self, text: str) -> bool:
        terminal = self.current_terminal
        if terminal is None:
            return False
        if not self._ensure_current_terminal_ready():
            return False
        self._follow_output = True
        terminal.session.feed(text)
        return True

    def add_path(self, path: str) -> bool:
        return self.insert_text(f"{shlex.quote(path)} ")

    def _ensure_current_terminal_ready(self) -> bool:
        terminal = self.current_terminal
        if terminal is None:
            return False

        if terminal.session.state in {"active", "starting"}:
            return True

        return self.restart_current_terminal()

    def _terminal_dimensions(self, size: Size | None = None) -> tuple[int, int]:
        current_size = size or self.display_widget.size
        return compute_terminal_dimensions(current_size)
