from __future__ import annotations

from textual import events

from textual_plus.app import TextualPlusApp
from textual_plus.widgets.terminal import TerminalPane


async def wait_for_terminal_ready(app: TextualPlusApp, pilot, attempts: int = 20) -> TerminalPane:
    terminal = app.terminal
    for _ in range(attempts):
        current = terminal.current_terminal
        if current is not None and current.session.screen is not None and current.session.process is not None:
            return terminal
        await pilot.pause(0.05)
    raise AssertionError("Terminal session did not become ready")


def bottom_line_text(terminal: TerminalPane) -> str:
    display = terminal.display_widget
    return display.render_line(display.size.height - 1).text


async def wait_for_bottom_line(terminal: TerminalPane, pilot, attempts: int = 30) -> str:
    for _ in range(attempts):
        text = bottom_line_text(terminal).strip()
        if text:
            return text
        await pilot.pause(0.05)
    raise AssertionError("Terminal did not render a visible bottom line")


async def run_terminal_script(terminal: TerminalPane, pilot, script: str) -> None:
    terminal.on_paste(events.Paste(script))
    await pilot.pause(0.4)
