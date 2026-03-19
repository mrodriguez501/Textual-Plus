from __future__ import annotations

from dataclasses import dataclass

from textual_plus.services.terminal_session import TerminalSession


@dataclass(slots=True)
class TerminalBuffer:
    name: str
    session: TerminalSession
    exited_code: int | None = None

    def reset_session(self, session: TerminalSession) -> None:
        self.session = session
        self.exited_code = None

    @property
    def display_name(self) -> str:
        if getattr(self.session, "state", None) == "crashed":
            return f"{self.name}!"
        if self.exited_code is None:
            return self.name
        return f"{self.name}*"
