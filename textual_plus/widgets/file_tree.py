from __future__ import annotations

from pathlib import Path

from rich.text import Text
from textual.widgets import DirectoryTree


class FileTree(DirectoryTree):
    def __init__(self, root_path: Path) -> None:
        super().__init__(str(root_path), id="file-tree")
        self.root_path = root_path
        self.active_path: Path | None = None

    def reload_root(self) -> None:
        self.path = str(self.root_path)
        self.reload()

    def set_active_path(self, path: Path | None) -> None:
        self.active_path = path
        self.refresh()

    def render_label(self, node, base_style, style) -> Text:
        label = super().render_label(node, base_style, style)
        node_path = getattr(getattr(node, "data", None), "path", None)
        if node_path is not None and self.active_path == node_path:
            label.stylize("bold #61afef")
        return label
