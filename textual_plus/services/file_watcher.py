from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer


class WorkspaceChangeHandler(FileSystemEventHandler):
    def __init__(self, on_change: Callable[[], None]) -> None:
        self._on_change = on_change
        super().__init__()

    def on_created(self, event) -> None:
        self._on_change()

    def on_deleted(self, event) -> None:
        self._on_change()

    def on_moved(self, event) -> None:
        self._on_change()


class WorkspaceWatcher:
    def __init__(self, root: Path, on_change: Callable[[], None]) -> None:
        self.root = root
        self._handler = WorkspaceChangeHandler(on_change)
        self._observer: Observer | None = None
        self.last_error: str | None = None

    def start(self) -> None:
        if self._observer is not None:
            return
        observer = Observer()
        try:
            observer.schedule(self._handler, str(self.root), recursive=True)
            observer.start()
        except Exception as exc:
            self.last_error = f"{type(exc).__name__}: {exc}"
            try:
                observer.stop()
            except Exception:
                pass
            raise
        self.last_error = None
        self._observer = observer

    def stop(self, timeout: float = 1.0) -> None:
        observer = self._observer
        if observer is None:
            return
        self._observer = None
        try:
            observer.stop()
        finally:
            observer.join(timeout=timeout)
