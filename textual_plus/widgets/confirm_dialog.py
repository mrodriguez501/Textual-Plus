from __future__ import annotations

from textual.app import ComposeResult
from textual.screen import ModalScreen
from textual.widgets import OptionList
from textual.widgets.option_list import Option

from textual_plus.widgets.modal_dialog import (
    MODAL_CSS,
    dialog_container,
    dialog_message,
    dialog_title,
)


class ConfirmDialog(ModalScreen[str | None]):
    CSS = (
        MODAL_CSS
        + """
    #confirm-dialog {
        width: 54;
        height: auto;
    }

    #confirm-options {
        height: auto;
    }
    """
    )

    BINDINGS = [("escape", "dismiss('cancel')", "Cancel")]

    def __init__(self, title: str, message: str, options: list[tuple[str, str]]) -> None:
        super().__init__()
        self.dialog_title_text = title
        self.dialog_message_text = message
        self.options = options
        self.add_class("modal-backdrop")

    def compose(self) -> ComposeResult:
        yield dialog_container(
            dialog_title(self.dialog_title_text, "confirm-title"),
            dialog_message(self.dialog_message_text, "confirm-message"),
            OptionList(
                *(Option(label, id=option_id) for option_id, label in self.options),
                id="confirm-options",
            ),
            width=54,
            dialog_id="confirm-dialog",
        )

    def on_mount(self) -> None:
        self.query_one(OptionList).highlighted = 0

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        self.dismiss(event.option.id)
