from __future__ import annotations

from collections.abc import Callable

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.events import Key
from textual.screen import ModalScreen
from textual.widgets import Input, OptionList, Static
from textual.widgets.option_list import Option

from textual_plus.services.launcher import LauncherItem
from textual_plus.widgets.modal_dialog import MODAL_CSS, dialog_container, dialog_message, dialog_title


class LauncherDialog(ModalScreen[str | None]):
    CSS = (
        MODAL_CSS
        + """
    #launcher-dialog {
        width: 84;
    }

    #launcher-query {
        margin: 0 0 1 0;
    }

    #launcher-options {
        height: auto;
        min-height: 8;
        max-height: 18;
    }

    #launcher-empty {
        color: #7f96ac;
        height: auto;
    }

    #launcher-help {
        padding: 1 0 0 0;
        color: #7f96ac;
    }
    """
    )

    BINDINGS = [("escape", "dismiss(None)", "Close")]

    def __init__(
        self,
        title: str,
        message: str,
        item_provider: Callable[[str], list[LauncherItem]],
        *,
        placeholder: str = "",
        empty_message: str = "No matches.",
        initial_query: str = "",
    ) -> None:
        super().__init__()
        self.title = title
        self.message = message
        self.item_provider = item_provider
        self.placeholder = placeholder
        self.empty_message = empty_message
        self.initial_query = initial_query
        self._visible_items: list[LauncherItem] = []
        self.add_class("modal-backdrop")

    def compose(self) -> ComposeResult:
        yield dialog_container(
            dialog_title(self.title, "launcher-title"),
            dialog_message(self.message, "launcher-message"),
            Input(value=self.initial_query, placeholder=self.placeholder, id="launcher-query"),
            OptionList(id="launcher-options"),
            Static("", id="launcher-empty"),
            Static("Enter selects. Up and down move the highlighted result.", id="launcher-help"),
            width=84,
            dialog_id="launcher-dialog",
        )

    def on_mount(self) -> None:
        self.query_one(Input).focus()
        self._refresh_items()

    def on_input_changed(self, _event: Input.Changed) -> None:
        self._refresh_items()

    def on_input_submitted(self, _event: Input.Submitted) -> None:
        self._submit_selection()

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        self.dismiss(event.option.id)

    def on_key(self, event: Key) -> None:
        options = self.query_one(OptionList)
        if event.key == "down":
            options.action_cursor_down()
            options.scroll_to_highlight(animate=False)
            event.stop()
            return
        if event.key == "up":
            options.action_cursor_up()
            options.scroll_to_highlight(animate=False)
            event.stop()
            return
        if event.key == "enter":
            self._submit_selection()
            event.stop()

    def _refresh_items(self) -> None:
        query = self.query_one(Input).value
        self._visible_items = self.item_provider(query)
        options = self.query_one(OptionList)
        options.clear_options()
        if self._visible_items:
            options.add_options(self._build_option(item) for item in self._visible_items)
            options.display = True
            options.highlighted = 0
            self.query_one("#launcher-empty", Static).update("")
            return
        options.display = False
        self.query_one("#launcher-empty", Static).update(self.empty_message)

    def _submit_selection(self) -> None:
        if not self._visible_items:
            self.dismiss(None)
            return
        options = self.query_one(OptionList)
        highlighted = 0 if options.highlighted is None else options.highlighted
        if highlighted >= len(self._visible_items):
            highlighted = 0
        self.dismiss(self._visible_items[highlighted].id)

    def _build_option(self, item: LauncherItem) -> Option:
        prompt = Text()
        if item.section:
            prompt.append(f"{item.section}  ", style="#61afef")
        prompt.append(item.title, style="bold")
        if item.detail:
            prompt.append(f"  {item.detail}", style="#9eb2c7")
        return Option(prompt, id=item.id)
