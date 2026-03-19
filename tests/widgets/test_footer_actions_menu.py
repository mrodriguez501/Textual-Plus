import asyncio

from textual.widgets import OptionList
from textual.widgets._footer import FooterKey

from textual_plus.app import TextualPlusApp
from textual_plus.config import AppConfig
from textual_plus.keymap import BINDINGS
from textual_plus.widgets.app_footer import AppFooter


def test_footer_actions_menu_lists_all_shortcuts(tmp_path) -> None:
    async def scenario() -> None:
        app = TextualPlusApp(
            AppConfig(workspace=tmp_path, watch_workspace=False, log_dir=tmp_path / "logs")
        )
        async with app.run_test(size=(80, 24)) as pilot:
            await app.run_action("show_footer_actions")
            await pilot.pause(0.05)

            options = app.screen.query_one("#footer-actions-options", OptionList)
            expected_actions = [binding.action for binding in BINDINGS if binding.action != "show_footer_actions"]

            assert [option.id for option in options.options] == expected_actions

    asyncio.run(scenario())


def test_footer_actions_menu_runs_selected_action(tmp_path) -> None:
    async def scenario() -> None:
        app = TextualPlusApp(
            AppConfig(workspace=tmp_path, watch_workspace=False, log_dir=tmp_path / "logs")
        )
        async with app.run_test(size=(80, 24)) as pilot:
            await app.run_action("show_footer_actions")
            await pilot.pause(0.05)

            options = app.screen.query_one("#footer-actions-options", OptionList)
            target_index = next(
                index for index, option in enumerate(options.options) if option.id == "focus_tree"
            )
            options.highlighted = target_index

            await pilot.press("enter")
            await pilot.pause(0.05)

            assert app.file_tree.has_focus
            assert len(app.screen_stack) == 1

    asyncio.run(scenario())


def test_footer_actions_menu_closes_on_escape(tmp_path) -> None:
    async def scenario() -> None:
        app = TextualPlusApp(
            AppConfig(workspace=tmp_path, watch_workspace=False, log_dir=tmp_path / "logs")
        )
        async with app.run_test(size=(80, 24)) as pilot:
            await app.run_action("show_footer_actions")
            await pilot.pause(0.05)

            assert len(app.screen_stack) == 2

            await pilot.press("escape")
            await pilot.pause(0.05)

            assert len(app.screen_stack) == 1

    asyncio.run(scenario())


def test_footer_shows_labels_without_shortcuts(tmp_path) -> None:
    async def scenario() -> None:
        app = TextualPlusApp(
            AppConfig(workspace=tmp_path, watch_workspace=False, log_dir=tmp_path / "logs")
        )
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.pause(0.05)

            footer = app.query_one(AppFooter)
            footer_items = [
                widget
                for widget in footer.children
                if isinstance(widget, FooterKey) and not widget.has_class("-command-palette")
            ]

            assert sorted(widget.render().plain.strip() for widget in footer_items) == sorted([
                "All Actions",
                "Save",
                "Close File",
                "Terminal Zoom",
                "Quit",
            ])

    asyncio.run(scenario())
