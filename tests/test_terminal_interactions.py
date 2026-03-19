import asyncio

from textual import events

from textual_plus.app import TextualPlusApp
from textual_plus.config import AppConfig
from textual_plus.widgets.terminal import TerminalPane


async def _wait_for_terminal_ready(app: TextualPlusApp, pilot, attempts: int = 20) -> TerminalPane:
    terminal = app.terminal
    for _ in range(attempts):
        current = terminal.current_terminal
        if current is not None and current.session.screen is not None and current.session.process is not None:
            return terminal
        await pilot.pause(0.05)
    raise AssertionError("Terminal session did not become ready")


def _bottom_line_text(terminal: TerminalPane) -> str:
    display = terminal.display_widget
    return display.render_line(display.size.height - 1).text


async def _wait_for_bottom_line(terminal: TerminalPane, pilot, attempts: int = 30) -> str:
    for _ in range(attempts):
        text = _bottom_line_text(terminal).strip()
        if text:
            return text
        await pilot.pause(0.05)
    raise AssertionError("Terminal did not render a visible bottom line")


async def _run_terminal_script(terminal: TerminalPane, pilot, script: str) -> None:
    terminal.on_paste(events.Paste(script))
    await pilot.pause(0.4)


def test_terminal_prompt_stays_bottom_in_pane_and_zoom(tmp_path) -> None:
    async def scenario() -> None:
        app = TextualPlusApp(AppConfig(workspace=tmp_path, watch_workspace=False))
        async with app.run_test(size=(100, 30)) as pilot:
            terminal = await _wait_for_terminal_ready(app, pilot)
            assert await _wait_for_bottom_line(terminal, pilot)

            app.action_focus_terminal()
            assert await _wait_for_bottom_line(terminal, pilot)

            assert not app.editor_view.display
            assert _bottom_line_text(terminal).strip() != ""

    asyncio.run(scenario())


def test_terminal_new_tab_paste_and_follow_output(tmp_path) -> None:
    async def scenario() -> None:
        app = TextualPlusApp(AppConfig(workspace=tmp_path, watch_workspace=False))
        async with app.run_test(size=(100, 30)) as pilot:
            terminal = await _wait_for_terminal_ready(app, pilot)
            await pilot.press("f2")
            await pilot.pause(0.2)

            assert len(terminal.terminals) == 2
            assert terminal.current_index == 1

            await _run_terminal_script(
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
            terminal = await _wait_for_terminal_ready(app, pilot)
            await _run_terminal_script(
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
