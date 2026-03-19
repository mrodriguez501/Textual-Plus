from __future__ import annotations

import shlex
from pathlib import Path

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.events import Key, MouseScrollDown, MouseScrollUp, Paste
from textual.geometry import Size
from textual.scroll_view import ScrollView
from textual.strip import Strip

from textual_plus.services.terminal_buffers import TerminalBuffer
from textual_plus.services.terminal_renderer import (
    build_terminal_buffer_strips,
    build_terminal_strips,
    compute_terminal_dimensions,
    render_terminal_text,
)
from textual_plus.services.terminal_session import TerminalSession
from textual_plus.widgets.terminal_tabs import TerminalTabs

__all__ = [
    "TerminalDisplay",
    "TerminalPane",
    "build_terminal_strips",
    "compute_terminal_dimensions",
    "render_terminal_text",
]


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
    "ctrl+/",
    "ctrl+s",
    "ctrl+k",
    "ctrl+f",
    "ctrl+shift+f",
    "ctrl+shift+o",
    "ctrl+shift+r",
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


class TerminalDisplay(ScrollView):
    def __init__(self) -> None:
        super().__init__(id="terminal-display")
        self._strips: list[Strip] = [Strip.blank(1)]
        self.last_render_error: str | None = None
        self._last_render_key: tuple[int | None, int | None, int, int] | None = None

    def sync_terminal(self, terminal: TerminalBuffer | None, follow_output: bool) -> None:
        render_key = (
            None if terminal is None else id(terminal),
            None if terminal is None else terminal.render_version,
            self.size.width,
            self.size.height,
        )
        if render_key != self._last_render_key:
            self._strips, self.last_render_error = build_terminal_buffer_strips(terminal, self.size.height)
            width = max((strip.cell_length for strip in self._strips), default=1)
            height = max(len(self._strips), self.size.height, 1)
            self.virtual_size = self.virtual_size.__class__(max(width, self.size.width, 1), height)
            self._last_render_key = render_key
            self.refresh()

        if follow_output:
            target_y = self.max_scroll_y
            self.scroll_to(y=target_y, animate=False, force=True, immediate=True)

    def invalidate_cache(self) -> None:
        self._last_render_key = None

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
        self._refresh_pending = False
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
        self._refresh_display(force=True)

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
        self._refresh_display(force=True)
        return buffer.session.state != "crashed"

    def next_terminal(self) -> None:
        if len(self.terminals) < 2:
            return
        self.current_index = (self.current_index + 1) % len(self.terminals)
        self._follow_output = True
        self._update_tabs()
        self._refresh_display(force=True)

    def previous_terminal(self) -> None:
        if len(self.terminals) < 2:
            return
        self.current_index = (self.current_index - 1) % len(self.terminals)
        self._follow_output = True
        self._update_tabs()
        self._refresh_display(force=True)

    def on_terminal_tabs_tab_selected(self, event: TerminalTabs.TabSelected) -> None:
        if event.index < 0 or event.index >= len(self.terminals) or event.index == self.current_index:
            return
        self.current_index = event.index
        self._follow_output = True
        self._update_tabs()
        self._refresh_display(force=True)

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
        self._refresh_display(force=True)

    def _ingest_output(self, buffer: TerminalBuffer, data: str) -> None:
        session = buffer.session
        if session.stream is None:
            return
        buffer.record_output(data)
        session.stream.feed(data)
        buffer.clear_degraded()
        if buffer is self.current_terminal:
            self._schedule_display_refresh()

    def _handle_exit(self, buffer: TerminalBuffer, code: int | None) -> None:
        buffer.exited_code = code
        buffer.touch()
        self._update_tabs()
        if buffer is self.current_terminal:
            self._schedule_display_refresh()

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

    def _schedule_display_refresh(self) -> None:
        if self._refresh_pending:
            return
        self._refresh_pending = True
        self.set_timer(0.03, self._flush_display_refresh)

    def _flush_display_refresh(self) -> None:
        self._refresh_pending = False
        self._refresh_display()

    def _refresh_display(self, *, force: bool = False) -> None:
        try:
            if force:
                self.display_widget.invalidate_cache()
            self.display_widget.sync_terminal(self.current_terminal, self._follow_output)
        except Exception as exc:
            error = exc
            self.border_subtitle = "terminal degraded"
            self._report_terminal_issue(
                "render-exception",
                f"{type(error).__name__}: {error}",
                lambda: self.app.report_exception(
                    "terminal",
                    "render terminal",
                    error,
                    status_text=f"Terminal render degraded: {type(error).__name__}",
                ),
            )
            return

        current = self.current_terminal
        if current is not None and current.status == "crashed":
            self.border_subtitle = "terminal degraded"
            message = current.status_message or "startup failed"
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
        elif current is not None and current.status == "degraded":
            self.border_subtitle = "terminal degraded"
            message = current.status_message or "terminal degraded"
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
            terminal.touch()
        self._refresh_display(force=True)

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
            if letter.isalpha():
                return chr(ord(letter.lower()) - 96)
            return None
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

    def reset_workspace(self, cwd: Path) -> None:
        self.close_session()
        self.cwd = cwd
        self.terminals.clear()
        self.current_index = -1
        self._terminal_counter = 0
        self._follow_output = True
        self._last_issue_key = None
        self.border_subtitle = None
        if self._mounted:
            self.new_terminal()
            return
        self._update_tabs()
        self._refresh_display(force=True)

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

        if terminal.status in {"active", "starting"}:
            return True

        return self.restart_current_terminal()

    def _terminal_dimensions(self, size: Size | None = None) -> tuple[int, int]:
        current_size = size or self.display_widget.size
        return compute_terminal_dimensions(current_size)
