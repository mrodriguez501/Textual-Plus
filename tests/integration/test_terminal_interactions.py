import asyncio

from textual import events

from tests.helpers import (
    bottom_line_text,
    run_terminal_script,
    wait_for_bottom_line,
    wait_for_terminal_ready,
)
from textual_plus.app import TextualPlusApp
from textual_plus.config import AppConfig


def test_terminal_prompt_stays_bottom_in_pane_and_zoom(tmp_path) -> None:
    async def scenario() -> None:
        app = TextualPlusApp(AppConfig(workspace=tmp_path, watch_workspace=False))
        async with app.run_test(size=(100, 30)) as pilot:
            terminal = await wait_for_terminal_ready(app, pilot)
            assert await wait_for_bottom_line(terminal, pilot)

            app.action_focus_terminal()
            assert await wait_for_bottom_line(terminal, pilot)

            assert not app.editor_view.display
            assert bottom_line_text(terminal).strip() != ""

    asyncio.run(scenario())


def test_terminal_new_tab_paste_and_follow_output(tmp_path) -> None:
    async def scenario() -> None:
        app = TextualPlusApp(AppConfig(workspace=tmp_path, watch_workspace=False))
        async with app.run_test(size=(100, 30)) as pilot:
            terminal = await wait_for_terminal_ready(app, pilot)
            await pilot.press("f2")
            await pilot.pause(0.2)

            assert len(terminal.terminals) == 2
            assert terminal.current_index == 1

            await run_terminal_script(
                terminal,
                pilot,
                "python3 - <<'PY'\nfor i in range(40):\n print(f\"line {i:02d}\")\nPY\n",
            )

            display = terminal.display_widget
            assert round(display.scroll_y) >= round(display.max_scroll_y) - 1

    asyncio.run(scenario())


def test_terminal_scrolls_line_by_line_and_returns_to_live_bottom_on_input(tmp_path) -> None:
    async def scenario() -> None:
        app = TextualPlusApp(AppConfig(workspace=tmp_path, watch_workspace=False))
        async with app.run_test(size=(100, 30)) as pilot:
            terminal = await wait_for_terminal_ready(app, pilot)
            await run_terminal_script(
                terminal,
                pilot,
                "python3 - <<'PY'\nfor i in range(60):\n print(f\"scroll {i:02d}\")\nPY\n",
            )

            display = terminal.display_widget
            start_scroll = round(display.scroll_y)

            terminal.on_mouse_scroll_up(
                events.MouseScrollUp(terminal, 0, 0, 0, -1, 0, False, False, False)
            )
            terminal.on_mouse_scroll_up(
                events.MouseScrollUp(terminal, 0, 0, 0, -1, 0, False, False, False)
            )
            await pilot.pause(0.05)

            assert round(display.scroll_y) == max(start_scroll - 2, 0)
            assert terminal._follow_output is False

            terminal.on_mouse_scroll_down(
                events.MouseScrollDown(terminal, 0, 0, 0, 1, 0, False, False, False)
            )
            await pilot.pause(0.05)

            assert round(display.scroll_y) == max(start_scroll - 1, 0)

            terminal.insert_text("printf 'tail\\n'\r")
            await pilot.pause(0.2)

            assert round(display.scroll_y) == round(display.max_scroll_y)
            assert terminal._follow_output is True

    asyncio.run(scenario())
