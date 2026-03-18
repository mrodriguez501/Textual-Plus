from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(slots=True)
class WorkspaceState:
    root: Path
    recent_files: list[Path] = field(default_factory=list)

    def remember(self, path: Path) -> None:
        if path in self.recent_files:
            self.recent_files.remove(path)
        self.recent_files.insert(0, path)
        del self.recent_files[20:]
