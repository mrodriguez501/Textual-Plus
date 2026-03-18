from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(slots=True)
class Buffer:
    path: Path | None
    text: str = ""
    language: str | None = None
    dirty: bool = False
    cursor_location: tuple[int, int] = field(default_factory=lambda: (0, 0))

    @property
    def name(self) -> str:
        if self.path is None:
            return "untitled"
        return self.path.name

    @property
    def display_name(self) -> str:
        return f"{self.name}*" if self.dirty else self.name
