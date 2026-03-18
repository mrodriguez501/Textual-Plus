from __future__ import annotations

from textual.widgets import Static


class StatusBar(Static):
    def set_status(self, text: str) -> None:
        self.update(f" {text}")
