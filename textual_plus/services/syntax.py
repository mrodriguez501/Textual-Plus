from __future__ import annotations

from pathlib import Path


LANGUAGE_BY_NAME = {
    "dockerfile": "dockerfile",
    "makefile": "make",
    ".bashrc": "bash",
    ".zshrc": "bash",
}

LANGUAGE_BY_SUFFIX = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "jsx",
    ".ts": "typescript",
    ".tsx": "tsx",
    ".php": "php",
    ".html": "html",
    ".htm": "html",
    ".css": "css",
    ".scss": "css",
    ".json": "json",
    ".md": "markdown",
    ".sh": "bash",
    ".bash": "bash",
    ".yml": "yaml",
    ".yaml": "yaml",
    ".xml": "xml",
}


def detect_language(path: Path | None) -> str | None:
    if path is None:
        return None
    lowered = path.name.lower()
    if lowered in LANGUAGE_BY_NAME:
        return LANGUAGE_BY_NAME[lowered]
    return LANGUAGE_BY_SUFFIX.get(path.suffix.lower())
