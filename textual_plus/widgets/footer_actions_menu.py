from __future__ import annotations

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.screen import ModalScreen
from textual.widgets import OptionList
from textual.widgets.option_list import Option

from textual_plus.keymap import BINDINGS
from textual_plus.widgets.modal_dialog import MODAL_CSS, dialog_container, dialog_title


class FooterActionsMenu(ModalScreen[str | None]):
    CSS = (
        MODAL_CSS
        + """
    #footer-actions-dialog {
        width: 42;
        height: auto;
    }

    #footer-actions-options {
        height: auto;
    }
    """
    )

    BINDINGS = [("escape", "dismiss(None)", "Close")]

    def __init__(self) -> None:
        super().__init__()
        self.add_class("modal-backdrop")

    def compose(self) -> ComposeResult:
        yield dialog_container(
            dialog_title("All Actions", "footer-actions-title"),
            OptionList(id="footer-actions-options"),
            width=42,
            dialog_id="footer-actions-dialog",
        )

    def on_mount(self) -> None:
        options = self.query_one(OptionList)
        options.add_options(self._build_option(binding) for binding in self._menu_bindings())
        options.highlighted = 0

    async def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        self.dismiss(event.option.id)
        if event.option.id is not None:
            await self.app.run_action(event.option.id)

    def _menu_bindings(self) -> list[Binding]:
        return [binding for binding in BINDINGS if binding.action != "show_footer_actions"]

    def _build_option(self, binding: Binding) -> Option:
        prompt = Text()
        prompt.append(self.app.get_key_display(binding), style="bold #61afef")
        prompt.append(f"  {binding.description}", style="#f3f7fb")
        return Option(prompt, id=binding.action)
