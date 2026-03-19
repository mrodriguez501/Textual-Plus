from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.screen import ModalScreen
from textual.widgets import Button, Input

from textual_plus.widgets.modal_dialog import (
    MODAL_CSS,
    dialog_container,
    dialog_message,
    dialog_title,
)


class PathInputDialog(ModalScreen[str | None]):
    CSS = (
        MODAL_CSS
        + """
    #path-input-dialog {
        width: 72;
        height: auto;
    }

    #path-input-field {
        margin: 0 0 1 0;
    }

    #path-input-actions {
        align-horizontal: right;
        height: auto;
    }
    """
    )

    BINDINGS = [("escape", "dismiss(None)", "Cancel")]

    def __init__(
        self,
        title: str,
        message: str,
        *,
        value: str = "",
        placeholder: str = "",
        submit_label: str = "Submit",
    ) -> None:
        super().__init__()
        self.dialog_title_text = title
        self.dialog_message_text = message
        self.initial_value = value
        self.input_placeholder = placeholder
        self.submit_button_label = submit_label
        self.add_class("modal-backdrop")

    def compose(self) -> ComposeResult:
        yield dialog_container(
            dialog_title(self.dialog_title_text, "path-input-title"),
            dialog_message(self.dialog_message_text, "path-input-message"),
            Input(self.initial_value, placeholder=self.input_placeholder, id="path-input-field"),
            Horizontal(
                Button("Cancel", id="cancel", variant="default"),
                Button(self.submit_button_label, id="submit", variant="primary"),
                id="path-input-actions",
            ),
            width=72,
            dialog_id="path-input-dialog",
        )

    def on_mount(self) -> None:
        self.query_one(Input).focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        self.dismiss(event.value)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss(None)
            return
        self.dismiss(self.query_one(Input).value)
