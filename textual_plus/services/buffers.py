from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(slots=True)
class FileSnapshot:
    mtime_ns: int
    size: int
    read_only: bool


def snapshot_file(path: Path) -> FileSnapshot | None:
    if not path.exists() or not path.is_file():
        return None
    stat = path.stat()
    return FileSnapshot(
        mtime_ns=stat.st_mtime_ns,
        size=stat.st_size,
        read_only=not os.access(path, os.W_OK),
    )


@dataclass(slots=True)
class Buffer:
    path: Path | None
    text: str = ""
    language: str | None = None
    dirty: bool = False
    cursor_location: tuple[int, int] = field(default_factory=lambda: (0, 0))
    saved_text: str = ""
    externally_changed: bool = False
    missing_on_disk: bool = False
    read_only: bool = False
    last_known_mtime_ns: int | None = None
    last_known_size: int | None = None

    def __post_init__(self) -> None:
        self.saved_text = self.text
        self.capture_disk_state()

    @property
    def name(self) -> str:
        if self.path is None:
            return "untitled"
        return self.path.name

    @property
    def display_name(self) -> str:
        suffix = ""
        if self.dirty:
            suffix += "*"
        if self.externally_changed or self.missing_on_disk:
            suffix += "!"
        if self.read_only:
            suffix += " ro"
        return f"{self.name}{suffix}"

    def capture_disk_state(self) -> None:
        if self.path is None:
            self.read_only = False
            self.missing_on_disk = False
            self.externally_changed = False
            self.last_known_mtime_ns = None
            self.last_known_size = None
            return

        snapshot = snapshot_file(self.path)
        if snapshot is None:
            self.missing_on_disk = True
            self.read_only = False
            return

        self.read_only = snapshot.read_only
        self.missing_on_disk = False
        self.last_known_mtime_ns = snapshot.mtime_ns
        self.last_known_size = snapshot.size

    def refresh_disk_state(self) -> None:
        if self.path is None:
            self.capture_disk_state()
            return

        snapshot = snapshot_file(self.path)
        if snapshot is None:
            self.missing_on_disk = True
            self.externally_changed = False
            self.read_only = False
            return

        self.read_only = snapshot.read_only
        self.missing_on_disk = False
        if self.last_known_mtime_ns is None or self.last_known_size is None:
            self.last_known_mtime_ns = snapshot.mtime_ns
            self.last_known_size = snapshot.size
            self.externally_changed = False
            return

        self.externally_changed = (
            snapshot.mtime_ns != self.last_known_mtime_ns or snapshot.size != self.last_known_size
        )

    def mark_saved(self, path: Path | None = None) -> None:
        if path is not None:
            self.path = path
        self.saved_text = self.text
        self.dirty = False
        self.externally_changed = False
        self.missing_on_disk = False
        self.capture_disk_state()
