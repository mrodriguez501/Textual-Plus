from __future__ import annotations

from pathlib import Path

from textual.widgets import DirectoryTree


class FileTree(DirectoryTree):
    def __init__(self, root_path: Path) -> None:
        super().__init__(str(root_path), id="file-tree")
        self.root_path = root_path

    def reload_root(self) -> None:
        self.path = str(self.root_path)
        self.reload()
