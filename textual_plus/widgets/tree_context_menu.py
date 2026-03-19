from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Container
from textual.screen import ModalScreen
from textual.widgets import OptionList, Static
from textual.widgets.option_list import Option


class TreeContextMenu(ModalScreen[str | None]):
    CSS = """
    TreeContextMenu {
        align: center middle;
        background: rgba(5, 10, 14, 0.72);
    }

    #tree-context-dialog {
        width: 34;
        height: auto;
        padding: 1;
        border: solid #4f6b88;
        background: #101822;
    }

    #tree-context-title {
        padding: 0 0 1 0;
        color: #d7e0ea;
    }

    #tree-context-options {
        height: auto;
        max-height: 8;
    }
    """

    BINDINGS = [("escape", "dismiss(None)", "Close")]

    def __init__(self, target_name: str, *, is_file: bool, is_root: bool = False) -> None:
        super().__init__()
        self.target_name = target_name
        self.is_file = is_file
        self.is_root = is_root

    def compose(self) -> ComposeResult:
        yield Container(
            Static(f"Actions for {self.target_name}", id="tree-context-title"),
            OptionList(
                Option("New File", id="create_file"),
                Option("New Folder", id="create_folder"),
                Option("Rename", id="rename_path", disabled=self.is_root),
                Option("Move", id="move_path", disabled=self.is_root),
                Option("Delete", id="delete_path", disabled=self.is_root),
                Option("Copy Relative Path", id="copy_relative_path"),
                Option("Paste Relative Path", id="paste_relative_path"),
                Option("Add To Terminal", id="add_to_terminal"),
                id="tree-context-options",
            ),
            id="tree-context-dialog",
        )

    def on_mount(self) -> None:
        options = self.query_one(OptionList)
        for index, option in enumerate(options.options):
            if not option.disabled:
                options.highlighted = index
                break

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        self.dismiss(event.option.id)
