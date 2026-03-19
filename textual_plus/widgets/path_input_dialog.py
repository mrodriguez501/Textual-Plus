from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Container, Horizontal
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Static


class PathInputDialog(ModalScreen[str | None]):
    CSS = """
    PathInputDialog {
        align: center middle;
        background: rgba(5, 10, 14, 0.72);
    }

    #path-input-dialog {
        width: 72;
        height: auto;
        padding: 1;
        border: solid #4f6b88;
        background: #101822;
    }

    #path-input-title {
        padding: 0 0 1 0;
        text-style: bold;
    }

    #path-input-message {
        padding: 0 0 1 0;
    }

    #path-input-field {
        margin: 0 0 1 0;
    }

    #path-input-actions {
        align-horizontal: right;
        height: auto;
    }
    """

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
        self.title = title
        self.message = message
        self.value = value
        self.placeholder = placeholder
        self.submit_label = submit_label

    def compose(self) -> ComposeResult:
        yield Container(
            Static(self.title, id="path-input-title"),
            Static(self.message, id="path-input-message"),
            Input(self.value, placeholder=self.placeholder, id="path-input-field"),
            Horizontal(
                Button("Cancel", id="cancel", variant="default"),
                Button(self.submit_label, id="submit", variant="primary"),
                id="path-input-actions",
            ),
            id="path-input-dialog",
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
