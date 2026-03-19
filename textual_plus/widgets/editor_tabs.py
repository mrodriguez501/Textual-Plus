from __future__ import annotations

from textual.widgets import Static

from textual_plus.services.buffers import Buffer


class EditorTabs(Static):
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._last_rendered = ""

    def update_tabs(self, buffers: list[Buffer], current_index: int) -> None:
        if not buffers:
            rendered = " no file open "
            if rendered != self._last_rendered:
                self._last_rendered = rendered
                self.update(rendered)
            return

        parts: list[str] = []
        for index, buffer in enumerate(buffers):
            if index == current_index:
                parts.append(f"[reverse] {buffer.display_name} [/reverse]")
            else:
                parts.append(f" {buffer.display_name} ")
        rendered = "".join(parts)
        if rendered == self._last_rendered:
            return
        self._last_rendered = rendered
        self.update(rendered)
