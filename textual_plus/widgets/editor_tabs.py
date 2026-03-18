from __future__ import annotations

from textual.widgets import Static

from textual_plus.services.buffers import Buffer


class EditorTabs(Static):
    def update_tabs(self, buffers: list[Buffer], current_index: int) -> None:
        if not buffers:
            self.update(" no file open ")
            return

        parts: list[str] = []
        for index, buffer in enumerate(buffers):
            if index == current_index:
                parts.append(f"[reverse] {buffer.display_name} [/reverse]")
            else:
                parts.append(f" {buffer.display_name} ")
        self.update("".join(parts))
