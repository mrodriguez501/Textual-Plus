from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Container
from textual.screen import ModalScreen
from textual.widgets import OptionList, Static
from textual.widgets.option_list import Option


class ConfirmDialog(ModalScreen[str | None]):
    CSS = """
    ConfirmDialog {
        align: center middle;
        background: rgba(5, 10, 14, 0.72);
    }

    #confirm-dialog {
        width: 52;
        height: auto;
        padding: 1;
        border: solid;
        background: #101822;
    }

    #confirm-title {
        padding: 0 0 1 0;
        text-style: bold;
    }

    #confirm-message {
        padding: 0 0 1 0;
    }

    #confirm-options {
        height: auto;
    }
    """

    BINDINGS = [("escape", "dismiss('cancel')", "Cancel")]

    def __init__(self, title: str, message: str, options: list[tuple[str, str]]) -> None:
        super().__init__()
        self.title = title
        self.message = message
        self.options = options

    def compose(self) -> ComposeResult:
        yield Container(
            Static(self.title, id="confirm-title"),
            Static(self.message, id="confirm-message"),
            OptionList(
                *(Option(label, id=option_id) for option_id, label in self.options),
                id="confirm-options",
            ),
            id="confirm-dialog",
        )

    def on_mount(self) -> None:
        self.query_one(OptionList).highlighted = 0

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        self.dismiss(event.option.id)
