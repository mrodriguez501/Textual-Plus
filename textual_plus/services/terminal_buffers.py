from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

from textual_plus.services.terminal_session import TerminalSession


@dataclass(slots=True)
class TerminalBuffer:
    name: str
    session: TerminalSession
    exited_code: int | None = None
    degraded: bool = False
    render_error: str | None = None
    recent_output: deque[str] = field(default_factory=lambda: deque(maxlen=200))
    render_version: int = 0

    def reset_session(self, session: TerminalSession) -> None:
        self.session = session
        self.exited_code = None
        self.degraded = False
        self.render_error = None
        self.recent_output.clear()
        self.touch()

    @property
    def status(self) -> str:
        if self.degraded:
            return "degraded"
        state = getattr(self.session, "state", None)
        if state in {"starting", "active", "exited", "crashed", "closing", "closed"}:
            return state
        return "idle"

    @property
    def status_message(self) -> str | None:
        if self.degraded:
            return self.render_error or "terminal degraded"
        if self.status == "crashed":
            return getattr(self.session, "last_error", None) or "terminal crashed"
        if self.status == "starting":
            return "starting terminal..."
        if self.status == "exited":
            if self.exited_code is None:
                return "terminal exited"
            return f"terminal exited ({self.exited_code})"
        return None

    def record_output(self, data: str) -> None:
        for line in data.splitlines():
            self.recent_output.append(line)
        self.touch()

    def mark_degraded(self, message: str) -> None:
        self.degraded = True
        self.render_error = message
        self.touch()

    def clear_degraded(self) -> None:
        self.degraded = False
        self.render_error = None
        self.touch()

    def touch(self) -> None:
        self.render_version += 1

    def fallback_lines(self) -> list[str]:
        lines = list(self.recent_output)
        if self.status_message is not None:
            lines.append(self.status_message)
        return lines[-200:]

    @property
    def display_name(self) -> str:
        if self.status in {"crashed", "degraded"}:
            return f"{self.name}!"
        if self.exited_code is None:
            return self.name
        return f"{self.name}*"
