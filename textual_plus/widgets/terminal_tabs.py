from __future__ import annotations

from textual import events
from textual.message import Message
from textual.widgets import Static

from textual_plus.services.terminal_buffers import TerminalBuffer


class TerminalTabs(Static):
    class TabSelected(Message):
        def __init__(self, index: int) -> None:
            self.index = index
            super().__init__()

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._last_rendered = ""
        self._tab_ranges: list[tuple[int, int, int]] = []

    def update_tabs(self, terminals: list[TerminalBuffer], current_index: int) -> None:
        if not terminals:
            rendered = " no terminal "
            self._tab_ranges = []
            if rendered != self._last_rendered:
                self._last_rendered = rendered
                self.update(rendered)
            return

        parts: list[str] = []
        tab_ranges: list[tuple[int, int, int]] = []
        cursor = 0
        for index, terminal in enumerate(terminals):
            label = terminal.display_name
            if index == current_index:
                part = f"[{label}]"
            else:
                part = label
            parts.append(part)
            tab_ranges.append((cursor, cursor + len(part), index))
            cursor += len(part)
            if index < len(terminals) - 1:
                cursor += 3
        rendered = " | ".join(parts)
        self._tab_ranges = tab_ranges
        if rendered == self._last_rendered:
            return
        self._last_rendered = rendered
        self.update(rendered)

    async def on_mouse_down(self, event: events.MouseDown) -> None:
        if event.button != 1:
            return
        position = int(event.x)
        for start, end, index in self._tab_ranges:
            if start <= position < end:
                self.post_message(self.TabSelected(index))
                event.stop()
                event.prevent_default()
                return
