from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path

from textual_plus.services.logging import build_app_logger, resolve_log_dir


@dataclass(slots=True)
class DiagnosticRecord:
    level: str
    component: str
    action: str
    message: str
    workspace: str
    path: str | None = None
    exception_type: str | None = None
    fatal: bool = False


@dataclass(slots=True)
class DiagnosticsStore:
    limit: int = 20
    _records: list[DiagnosticRecord] = field(default_factory=list)

    def add(self, record: DiagnosticRecord) -> None:
        self._records.append(record)
        if len(self._records) > self.limit:
            del self._records[:-self.limit]

    def recent(self) -> list[DiagnosticRecord]:
        return list(self._records)

    def latest(self) -> DiagnosticRecord | None:
        if not self._records:
            return None
        return self._records[-1]

    def count(self) -> int:
        return len(self._records)


class AppDiagnostics:
    def __init__(self, workspace: Path, log_dir: Path | None = None) -> None:
        self.workspace = workspace
        self.store = DiagnosticsStore()
        self.logger, self.log_path = build_app_logger(resolve_log_dir(log_dir))

    def info(self, component: str, action: str, message: str, path: Path | None = None) -> None:
        self._log(logging.INFO, component, action, message, path=path)

    def warning(self, component: str, action: str, message: str, path: Path | None = None) -> DiagnosticRecord:
        return self._record(logging.WARNING, component, action, message, path=path)

    def error(
        self,
        component: str,
        action: str,
        message: str,
        path: Path | None = None,
        fatal: bool = False,
    ) -> DiagnosticRecord:
        return self._record(logging.ERROR, component, action, message, path=path, fatal=fatal)

    def exception(
        self,
        component: str,
        action: str,
        exc: Exception,
        path: Path | None = None,
        fatal: bool = False,
    ) -> DiagnosticRecord:
        return self._record(
            logging.ERROR,
            component,
            action,
            f"{type(exc).__name__}: {exc}",
            path=path,
            exception_type=type(exc).__name__,
            fatal=fatal,
            exc_info=(type(exc), exc, exc.__traceback__),
        )

    def summary(self) -> str | None:
        latest = self.store.latest()
        if latest is None:
            return None
        label = "fatal" if latest.fatal else latest.level.lower()
        return f"{self.store.count()} issue(s) | {latest.component} {label}: {latest.message}"

    def _record(
        self,
        level: int,
        component: str,
        action: str,
        message: str,
        path: Path | None = None,
        exception_type: str | None = None,
        fatal: bool = False,
        exc_info=None,
    ) -> DiagnosticRecord:
        record = DiagnosticRecord(
            level=logging.getLevelName(level),
            component=component,
            action=action,
            message=message,
            workspace=str(self.workspace),
            path=None if path is None else str(path),
            exception_type=exception_type,
            fatal=fatal,
        )
        self.store.add(record)
        self._log(
            level,
            component,
            action,
            message,
            path=path,
            exception_type=exception_type,
            fatal=fatal,
            exc_info=exc_info,
        )
        return record

    def _log(
        self,
        level: int,
        component: str,
        action: str,
        message: str,
        path: Path | None = None,
        exception_type: str | None = None,
        fatal: bool = False,
        exc_info=None,
    ) -> None:
        self.logger.log(
            level,
            message,
            extra={
                "component": component,
                "action": action,
                "workspace": str(self.workspace),
                "path": None if path is None else str(path),
                "fatal": fatal,
                "exception_type": exception_type,
            },
            exc_info=exc_info,
        )
