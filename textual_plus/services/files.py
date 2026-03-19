from __future__ import annotations

from pathlib import Path


READ_CHUNK_SIZE = 2048


def is_probably_binary(path: Path) -> bool:
    with path.open("rb") as handle:
        chunk = handle.read(READ_CHUNK_SIZE)
    return b"\x00" in chunk


def read_text_file(path: Path) -> str:
    if is_probably_binary(path):
        raise ValueError(f"{path} appears to be a binary file.")
    return path.read_text(encoding="utf-8", errors="replace")


def write_text_file(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def delete_file(path: Path) -> None:
    if not path.exists():
        raise ValueError(f"{path} does not exist.")
    if not path.is_file():
        raise ValueError(f"{path} is not a file.")
    path.unlink()
