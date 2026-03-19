from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from textual_plus.services.diagnostics import AppDiagnostics, DiagnosticRecord
from textual_plus.widgets.status_bar import StatusBar

if TYPE_CHECKING:
    from textual_plus.app import TextualPlusApp


class NotificationService:
    def __init__(self, app: TextualPlusApp, diagnostics: AppDiagnostics) -> None:
        self.app = app
        self.diagnostics = diagnostics

    def set_status(self, text: str) -> None:
        status_bar = self._get_status_bar()
        if status_bar is not None:
            status_bar.set_status(text)
        self.refresh_diagnostics()

    def warning(
        self,
        component: str,
        action: str,
        message: str,
        *,
        path: Path | None = None,
        status_text: str | None = None,
    ) -> DiagnosticRecord:
        record = self.diagnostics.warning(component, action, message, path=path)
        if status_text is not None:
            status_bar = self._get_status_bar()
            if status_bar is not None:
                status_bar.set_status(status_text)
        self.refresh_diagnostics()
        return record

    def exception(
        self,
        component: str,
        action: str,
        exc: Exception,
        *,
        path: Path | None = None,
        fatal: bool = False,
        status_text: str | None = None,
    ) -> DiagnosticRecord:
        record = self.diagnostics.exception(component, action, exc, path=path, fatal=fatal)
        if status_text is not None:
            status_bar = self._get_status_bar()
            if status_bar is not None:
                status_bar.set_status(status_text)
        self.refresh_diagnostics()
        return record

    def refresh_diagnostics(self) -> None:
        status_bar = self._get_status_bar()
        if status_bar is None:
            return
        if hasattr(status_bar, "set_diagnostics"):
            status_bar.set_diagnostics(self.diagnostics.summary())

    def _get_status_bar(self) -> StatusBar | None:
        try:
            return self.app.status_bar
        except Exception:
            return None
