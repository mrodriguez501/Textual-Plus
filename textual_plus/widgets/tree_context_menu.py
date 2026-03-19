from __future__ import annotations

from textual.app import ComposeResult
from textual.screen import ModalScreen
from textual.widgets import OptionList
from textual.widgets.option_list import Option

from textual_plus.widgets.modal_dialog import MODAL_CSS, dialog_container, dialog_title


class TreeContextMenu(ModalScreen[str | None]):
    CSS = (
        MODAL_CSS
        + """
    #tree-context-dialog {
        width: 34;
        height: auto;
    }

    #tree-context-options {
        height: auto;
        max-height: 8;
    }
    """
    )

    BINDINGS = [("escape", "dismiss(None)", "Close")]

    def __init__(self, target_name: str, *, is_file: bool, is_root: bool = False) -> None:
        super().__init__()
        self.target_name = target_name
        self.is_file = is_file
        self.is_root = is_root
        self.add_class("modal-backdrop")

    def compose(self) -> ComposeResult:
        yield dialog_container(
            dialog_title(f"Actions for {self.target_name}", "tree-context-title"),
            OptionList(
                Option("New File", id="create_file"),
                Option("New Folder", id="create_folder"),
                Option("Rename", id="rename_path", disabled=self.is_root),
                Option("Move", id="move_path", disabled=self.is_root),
                Option("Delete", id="delete_path", disabled=self.is_root),
                Option("Copy Relative Path", id="copy_relative_path"),
                Option("Paste Relative Path", id="paste_relative_path"),
                Option("Open In Terminal", id="add_to_terminal"),
                id="tree-context-options",
            ),
            width=34,
            dialog_id="tree-context-dialog",
        )

    def on_mount(self) -> None:
        options = self.query_one(OptionList)
        for index, option in enumerate(options.options):
            if not option.disabled:
                options.highlighted = index
                break

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        self.dismiss(event.option.id)
