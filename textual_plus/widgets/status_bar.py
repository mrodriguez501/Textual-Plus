from __future__ import annotations

from textual.widgets import Static


class StatusBar(Static):
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._status_text = ""
        self._diagnostic_text: str | None = None
        self._last_rendered = ""

    def set_status(self, text: str) -> None:
        self._status_text = text
        self._refresh_content()

    def set_diagnostics(self, text: str | None) -> None:
        self._diagnostic_text = text
        self._refresh_content()

    def _refresh_content(self) -> None:
        message = self._status_text
        if self._diagnostic_text:
            if message:
                message = f"{message} | {self._diagnostic_text}"
            else:
                message = self._diagnostic_text
        rendered = f" {message}"
        if rendered == self._last_rendered:
            return
        self._last_rendered = rendered
        self.update(rendered)
