import asyncio

from textual.app import App, ComposeResult
from textual.widgets import OptionList

from textual_plus.widgets.tree_context_menu import TreeContextMenu


class TreeContextMenuTestApp(App[None]):
    def compose(self) -> ComposeResult:
        yield OptionList()


def test_tree_context_menu_keeps_open_in_terminal_action() -> None:
    async def scenario() -> None:
        app = TreeContextMenuTestApp()
        async with app.run_test() as pilot:
            app.push_screen(TreeContextMenu("notes.txt", is_file=True))
            await pilot.pause(0.05)

            options = app.screen.query_one("#tree-context-options", OptionList)
            labels = [str(option.prompt) for option in options.options]

            assert "Open In Terminal" in labels

    asyncio.run(scenario())


def test_tree_context_menu_expands_to_fit_all_actions() -> None:
    async def scenario() -> None:
        app = TreeContextMenuTestApp()
        async with app.run_test() as pilot:
            app.push_screen(TreeContextMenu("notes.txt", is_file=True))
            await pilot.pause(0.05)

            options = app.screen.query_one("#tree-context-options", OptionList)

            assert options.size.height == len(options.options)
            assert options.virtual_size.height == len(options.options)

    asyncio.run(scenario())
