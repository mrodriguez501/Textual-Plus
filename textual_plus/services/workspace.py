from __future__ import annotations

import shutil
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_IGNORED_NAMES = (
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "node_modules",
    "__pycache__",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    "build",
    "dist",
)
DEFAULT_IGNORED_GLOBS = (
    "*.pyc",
    "*.pyo",
    "*.swp",
    "*.tmp",
)


def ensure_workspace_path(root: Path, path: Path) -> Path:
    resolved_root = root.resolve()
    resolved_path = path.resolve(strict=False)
    try:
        resolved_path.relative_to(resolved_root)
    except ValueError as exc:
        raise ValueError(f"{path} is outside the workspace.") from exc
    return resolved_path


def resolve_workspace_input(root: Path, raw_path: str, *, base_dir: Path | None = None) -> Path:
    candidate = raw_path.strip()
    if not candidate:
        raise ValueError("Path cannot be empty.")
    anchor = root if base_dir is None else ensure_workspace_path(root, base_dir)
    path = Path(candidate).expanduser()
    if not path.is_absolute():
        path = anchor / path
    return ensure_workspace_path(root, path)


def validate_target_path(path: Path, *, should_ignore: Callable[[Path], bool] | None = None) -> None:
    if should_ignore is not None and should_ignore(path):
        raise ValueError(f"Path is ignored by the workspace: {path.name}")


def create_file(
    root: Path,
    raw_path: str,
    *,
    base_dir: Path | None = None,
    should_ignore: Callable[[Path], bool] | None = None,
) -> Path:
    target = resolve_workspace_input(root, raw_path, base_dir=base_dir)
    validate_target_path(target, should_ignore=should_ignore)
    if target.exists():
        raise ValueError(f"{target.name} already exists.")
    if not target.parent.exists():
        raise ValueError(f"Parent folder does not exist: {target.parent}")
    if not target.parent.is_dir():
        raise ValueError(f"Parent path is not a folder: {target.parent}")
    target.touch()
    return target


def create_folder(
    root: Path,
    raw_path: str,
    *,
    base_dir: Path | None = None,
    should_ignore: Callable[[Path], bool] | None = None,
) -> Path:
    target = resolve_workspace_input(root, raw_path, base_dir=base_dir)
    validate_target_path(target, should_ignore=should_ignore)
    if target.exists():
        raise ValueError(f"{target.name} already exists.")
    if not target.parent.exists():
        raise ValueError(f"Parent folder does not exist: {target.parent}")
    if not target.parent.is_dir():
        raise ValueError(f"Parent path is not a folder: {target.parent}")
    target.mkdir()
    return target


def rename_path(
    root: Path,
    source: Path,
    new_name: str,
    *,
    should_ignore: Callable[[Path], bool] | None = None,
) -> Path:
    current = ensure_workspace_path(root, source)
    if current == root.resolve():
        raise ValueError("Cannot rename the workspace root.")
    candidate = new_name.strip()
    if not candidate:
        raise ValueError("Name cannot be empty.")
    if Path(candidate).name != candidate or candidate in {".", ".."}:
        raise ValueError("Rename expects a single file or folder name.")
    target = current.with_name(candidate)
    if target == current:
        return current
    ensure_workspace_path(root, target)
    validate_target_path(target, should_ignore=should_ignore)
    if target.exists():
        raise ValueError(f"{target.name} already exists.")
    current.rename(target)
    return target


def move_path(
    root: Path,
    source: Path,
    raw_destination: str,
    *,
    base_dir: Path | None = None,
    should_ignore: Callable[[Path], bool] | None = None,
) -> Path:
    current = ensure_workspace_path(root, source)
    if current == root.resolve():
        raise ValueError("Cannot move the workspace root.")
    destination = resolve_workspace_input(root, raw_destination, base_dir=base_dir)
    if destination.exists() and destination.is_dir():
        destination = destination / current.name
    if destination == current:
        return current
    ensure_workspace_path(root, destination)
    validate_target_path(destination, should_ignore=should_ignore)
    if destination.exists():
        raise ValueError(f"{destination.name} already exists.")
    if not destination.parent.exists():
        raise ValueError(f"Parent folder does not exist: {destination.parent}")
    if current.is_dir():
        try:
            destination.relative_to(current)
        except ValueError:
            pass
        else:
            raise ValueError("Cannot move a folder inside itself.")
    current.rename(destination)
    return destination


def delete_path(root: Path, target: Path) -> None:
    current = ensure_workspace_path(root, target)
    if current == root.resolve():
        raise ValueError("Cannot delete the workspace root.")
    if not current.exists():
        raise ValueError(f"{current} does not exist.")
    if current.is_dir():
        shutil.rmtree(current)
        return
    current.unlink()


@dataclass(slots=True)
class WorkspaceState:
    root: Path
    recent_files: list[Path] = field(default_factory=list)
    ignored_names: tuple[str, ...] = DEFAULT_IGNORED_NAMES
    ignored_globs: tuple[str, ...] = DEFAULT_IGNORED_GLOBS
    extra_ignored_patterns: tuple[str, ...] = ()

    def remember(self, path: Path) -> None:
        if path in self.recent_files:
            self.recent_files.remove(path)
        self.recent_files.insert(0, path)
        del self.recent_files[20:]

    def should_ignore(self, path: Path) -> bool:
        try:
            relative = ensure_workspace_path(self.root, path).relative_to(self.root.resolve())
        except ValueError:
            return False
        if not relative.parts:
            return False
        if any(part in self.ignored_names for part in relative.parts):
            return True
        relative_text = relative.as_posix()
        if any(relative.match(pattern) for pattern in self.ignored_globs):
            return True
        if any(relative.match(pattern) or relative_text == pattern for pattern in self.extra_ignored_patterns):
            return True
        return False
