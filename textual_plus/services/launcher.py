from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from textual_plus.services.files import read_text_file
from textual_plus.services.workspace import WorkspaceState, ensure_workspace_path


@dataclass(frozen=True, slots=True)
class LauncherItem:
    id: str
    title: str
    detail: str = ""
    section: str = ""
    search_text: str = ""

    def haystack(self) -> str:
        parts = [self.title, self.detail, self.section, self.search_text]
        return " ".join(part for part in parts if part).lower()


def collect_workspace_files(workspace: WorkspaceState) -> list[Path]:
    root = workspace.root.resolve()
    files: list[Path] = []
    for current_root, dirnames, filenames in os.walk(root):
        current = Path(current_root)
        dirnames[:] = sorted(
            name for name in dirnames if not workspace.should_ignore(current / name)
        )
        for filename in sorted(filenames):
            path = current / filename
            if workspace.should_ignore(path):
                continue
            files.append(path)
    return files


def filter_launcher_items(items: list[LauncherItem], query: str, *, limit: int = 12) -> list[LauncherItem]:
    normalized_query = "".join(query.lower().split())
    if not normalized_query:
        return items[:limit]

    scored: list[tuple[int, LauncherItem]] = []
    for item in items:
        score = fuzzy_score(normalized_query, item.haystack())
        if score is None:
            continue
        scored.append((score, item))

    scored.sort(key=lambda entry: (-entry[0], entry[1].section, entry[1].title.lower(), entry[1].detail.lower()))
    return [item for _score, item in scored[:limit]]


def fuzzy_score(query: str, candidate: str) -> int | None:
    if not query:
        return 0

    candidate = candidate.lower()
    query_index = 0
    score = 0
    consecutive = 0

    for index, character in enumerate(candidate):
        if query_index >= len(query):
            break
        if character != query[query_index]:
            consecutive = 0
            continue

        score += 5
        if index == 0 or candidate[index - 1] in "/_- .":
            score += 4
        if consecutive:
            score += 3
        consecutive += 1
        query_index += 1

    if query_index != len(query):
        return None

    return score - len(candidate)


def build_file_items(workspace: WorkspaceState) -> list[LauncherItem]:
    items: list[LauncherItem] = []
    recent = {ensure_workspace_path(workspace.root, path) for path in workspace.recent_files if path.exists()}

    for path in collect_workspace_files(workspace):
        relative = path.relative_to(workspace.root).as_posix()
        parent = "." if path.parent == workspace.root else path.parent.relative_to(workspace.root).as_posix()
        section = "Recent" if path in recent else "Workspace"
        items.append(
            LauncherItem(
                id=relative,
                title=path.name,
                detail=relative if parent == "." else f"{relative}  [{parent}]",
                section=section,
                search_text=relative,
            )
        )

    items.sort(key=lambda item: (0 if item.section == "Recent" else 1, item.title.lower(), item.detail.lower()))
    return items


def build_recent_file_items(workspace: WorkspaceState) -> list[LauncherItem]:
    items: list[LauncherItem] = []
    for path in workspace.recent_files:
        try:
            resolved = ensure_workspace_path(workspace.root, path)
        except ValueError:
            continue
        if not resolved.exists() or not resolved.is_file():
            continue
        relative = resolved.relative_to(workspace.root).as_posix()
        items.append(
            LauncherItem(
                id=relative,
                title=resolved.name,
                detail=relative,
                section="Recent",
                search_text=relative,
            )
        )
    return items


def search_text_items(
    text: str,
    query: str,
    *,
    id_prefix: str,
    detail_prefix: str = "",
    limit: int = 40,
) -> list[LauncherItem]:
    normalized = query.strip().lower()
    if not normalized:
        return []

    items: list[LauncherItem] = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        column = line.lower().find(normalized)
        if column < 0:
            continue
        preview = line.strip() or "(blank line)"
        items.append(
            LauncherItem(
                id=f"{id_prefix}:{line_number}:{column + 1}",
                title=f"Line {line_number}",
                detail=f"{detail_prefix}{preview}",
                section="Results",
                search_text=preview,
            )
        )
        if len(items) >= limit:
            break
    return items


def search_workspace_items(workspace: WorkspaceState, query: str, *, limit: int = 60) -> list[LauncherItem]:
    normalized = query.strip().lower()
    if not normalized:
        return []

    items: list[LauncherItem] = []
    for path in collect_workspace_files(workspace):
        try:
            text = read_text_file(path)
        except ValueError:
            continue
        relative = path.relative_to(workspace.root).as_posix()
        for match in search_text_items(text, normalized, id_prefix=relative, detail_prefix=f"{relative}: ", limit=limit):
            items.append(match)
            if len(items) >= limit:
                return items
    return items
