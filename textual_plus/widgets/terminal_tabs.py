from __future__ import annotations

from textual.widgets import Static

from textual_plus.services.terminal_buffers import TerminalBuffer


class TerminalTabs(Static):
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._last_rendered = ""

    def update_tabs(self, terminals: list[TerminalBuffer], current_index: int) -> None:
        if not terminals:
            rendered = " no terminal "
            if rendered != self._last_rendered:
                self._last_rendered = rendered
                self.update(rendered)
            return

        parts: list[str] = []
        for index, terminal in enumerate(terminals):
            label = terminal.display_name
            if index == current_index:
                parts.append(f"[{label}]")
            else:
                parts.append(label)
        rendered = " | ".join(parts)
        if rendered == self._last_rendered:
            return
        self._last_rendered = rendered
        self.update(rendered)
