from __future__ import annotations

from textual.widgets import Static

from textual_plus.services.terminal_buffers import TerminalBuffer


class TerminalTabs(Static):
    def update_tabs(self, terminals: list[TerminalBuffer], current_index: int) -> None:
        if not terminals:
            self.update(" no terminal ")
            return

        parts: list[str] = []
        for index, terminal in enumerate(terminals):
            label = terminal.display_name
            if index == current_index:
                parts.append(f"[reverse] {label} [/reverse]")
            else:
                parts.append(f" {label} ")
        self.update("".join(parts))
