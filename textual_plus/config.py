from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class AppConfig:
    workspace: Path
    terminal_height: int = 12
    terminal_scrollback: int = 2000
    watch_workspace: bool = True
    log_dir: Path | None = None
    workspace_excludes: tuple[str, ...] = ()


def resolve_workspace(raw_path: str | None) -> Path:
    if raw_path:
        return Path(raw_path).expanduser().resolve()
    return Path.cwd().resolve()
