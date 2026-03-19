import asyncio

from textual_plus.app import TextualPlusApp
from textual_plus.config import AppConfig
from textual_plus.services.commands import OpenPath


def test_command_palette_runs_focus_command(tmp_path) -> None:
    async def scenario() -> None:
        (tmp_path / "alpha.py").write_text("print('alpha')\n", encoding="utf-8")

        app = TextualPlusApp(AppConfig(workspace=tmp_path, watch_workspace=False))
        async with app.run_test(size=(100, 30)) as pilot:
            await pilot.press("ctrl+k")
            await pilot.pause(0.05)
            await pilot.press("t", "r", "e", "e", "enter")
            await pilot.pause(0.05)

            assert app.file_tree.has_focus

    asyncio.run(scenario())


def test_file_launcher_opens_fuzzy_match(tmp_path) -> None:
    async def scenario() -> None:
        (tmp_path / "alpha.py").write_text("print('alpha')\n", encoding="utf-8")
        (tmp_path / "beta.py").write_text("print('beta')\n", encoding="utf-8")

        app = TextualPlusApp(AppConfig(workspace=tmp_path, watch_workspace=False))
        async with app.run_test(size=(100, 30)) as pilot:
            await pilot.press("ctrl+shift+o")
            await pilot.pause(0.05)
            await pilot.press("a", "l", "p", "h", "a", "enter")
            await pilot.pause(0.05)

            assert app.editor_view.current_path == tmp_path / "alpha.py"

    asyncio.run(scenario())


def test_recent_file_launcher_switches_between_buffers(tmp_path) -> None:
    async def scenario() -> None:
        alpha = tmp_path / "alpha.py"
        beta = tmp_path / "beta.py"
        alpha.write_text("print('alpha')\n", encoding="utf-8")
        beta.write_text("print('beta')\n", encoding="utf-8")

        app = TextualPlusApp(AppConfig(workspace=tmp_path, watch_workspace=False))
        async with app.run_test(size=(100, 30)) as pilot:
            app.controller.dispatch(OpenPath(alpha))
            app.controller.dispatch(OpenPath(beta))
            await pilot.pause(0.05)

            await pilot.press("ctrl+shift+r")
            await pilot.pause(0.05)
            await pilot.press("a", "l", "p", "h", "a", "enter")
            await pilot.pause(0.05)

            assert app.editor_view.current_path == alpha

    asyncio.run(scenario())


def test_search_current_file_moves_editor_cursor(tmp_path) -> None:
    async def scenario() -> None:
        target = tmp_path / "search_me.py"
        target.write_text("first line\nsecond needle line\nthird line\n", encoding="utf-8")

        app = TextualPlusApp(AppConfig(workspace=tmp_path, watch_workspace=False))
        async with app.run_test(size=(100, 30)) as pilot:
            app.controller.dispatch(OpenPath(target))
            await pilot.pause(0.05)

            await pilot.press("ctrl+f")
            await pilot.pause(0.05)
            await pilot.press("n", "e", "e", "d", "l", "e", "enter")
            await pilot.pause(0.05)

            assert app.editor_view.editor.cursor_location == (1, 7)

    asyncio.run(scenario())


def test_project_search_opens_match_and_moves_cursor(tmp_path) -> None:
    async def scenario() -> None:
        (tmp_path / "one.py").write_text("alpha\n", encoding="utf-8")
        target = tmp_path / "two.py"
        target.write_text("line one\nproject needle here\n", encoding="utf-8")

        app = TextualPlusApp(AppConfig(workspace=tmp_path, watch_workspace=False))
        async with app.run_test(size=(100, 30)) as pilot:
            await pilot.press("ctrl+shift+f")
            await pilot.pause(0.05)
            await pilot.press("n", "e", "e", "d", "l", "e", "enter")
            await pilot.pause(0.1)

            assert app.editor_view.current_path == target
            assert app.editor_view.editor.cursor_location == (1, 8)

    asyncio.run(scenario())
