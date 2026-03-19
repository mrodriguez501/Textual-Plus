from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer


class WorkspaceChangeHandler(FileSystemEventHandler):
    def __init__(
        self,
        on_change: Callable[[], None],
        *,
        should_ignore: Callable[[Path], bool] | None = None,
    ) -> None:
        self._on_change = on_change
        self._should_ignore = should_ignore or (lambda _path: False)
        super().__init__()

    def _path_changed(self, *raw_paths: str) -> None:
        paths = [Path(raw_path) for raw_path in raw_paths if raw_path]
        if not paths:
            return
        if all(self._should_ignore(path) for path in paths):
            return
        self._on_change()

    def on_created(self, event) -> None:
        self._path_changed(event.src_path)

    def on_deleted(self, event) -> None:
        self._path_changed(event.src_path)

    def on_moved(self, event) -> None:
        self._path_changed(event.src_path, event.dest_path)


class WorkspaceWatcher:
    def __init__(
        self,
        root: Path,
        on_change: Callable[[], None],
        *,
        should_ignore: Callable[[Path], bool] | None = None,
    ) -> None:
        self.root = root
        self._handler = WorkspaceChangeHandler(on_change, should_ignore=should_ignore)
        self._observer: Any | None = None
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
