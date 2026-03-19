from __future__ import annotations

from pathlib import Path

from rich.text import Text
from textual import events
from textual.message import Message
from textual.widgets import DirectoryTree

from textual_plus.services.workspace import WorkspaceState


class FileTree(DirectoryTree):
    class ContextRequested(Message):
        def __init__(self, path: Path) -> None:
            self.path = path
            super().__init__()

    def __init__(self, workspace: WorkspaceState) -> None:
        root_path = workspace.root
        super().__init__(str(root_path), id="file-tree")
        self.workspace = workspace
        self.root_path = root_path
        self.active_path: Path | None = None

    def reload_root(self) -> None:
        self.path = str(self.root_path)
        self.reload()

    def set_active_path(self, path: Path | None) -> None:
        self.active_path = path
        self.refresh()
        self._reveal_active_path()

    def set_workspace(self, workspace: WorkspaceState) -> None:
        self.workspace = workspace
        self.root_path = workspace.root
        self.active_path = None
        self.cursor_line = -1
        self.path = str(workspace.root)
        self.reload()

    def _reveal_active_path(self) -> None:
        if self.active_path is None:
            return
        node = self._find_node_by_path(self.root, self.active_path.resolve(strict=False))
        if node is None:
            return
        self.move_cursor(node, animate=False)
        self.scroll_to_node(node, animate=False)

    def _find_node_by_path(self, node, target: Path):
        data = getattr(node, "data", None)
        node_path = getattr(data, "path", None)
        if node_path is not None and Path(node_path).resolve(strict=False) == target:
            return node
        for child in getattr(node, "children", []):
            found = self._find_node_by_path(child, target)
            if found is not None:
                return found
        return None

    def filter_paths(self, paths) -> list[Path]:
        return [path for path in paths if not self.workspace.should_ignore(path)]

    def render_label(self, node, base_style, style) -> Text:
        label = super().render_label(node, base_style, style)
        node_path = getattr(getattr(node, "data", None), "path", None)
        if node_path is not None and self.active_path == node_path:
            label.stylize("bold #61afef")
        return label

    async def on_mouse_down(self, event: events.MouseDown) -> None:
        if event.button != 3:
            return
        meta = event.style.meta or {}
        line = meta.get("line")
        if line is None:
            return
        node = self.get_node_at_line(line)
        node_path = getattr(getattr(node, "data", None), "path", None)
        if node is None or node_path is None:
            return
        self.cursor_line = line
        self.post_message(self.ContextRequested(Path(node_path)))
        event.stop()
        event.prevent_default()
