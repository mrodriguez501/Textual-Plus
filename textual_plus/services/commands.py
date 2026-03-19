from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from textual_plus.services.buffers import Buffer


@dataclass(slots=True)
class AppCommand:
    pass


@dataclass(slots=True)
class OpenPath(AppCommand):
    path: Path


@dataclass(slots=True)
class RequestTreeContext(AppCommand):
    path: Path


@dataclass(slots=True)
class ActivateBuffer(AppCommand):
    buffer: Buffer


@dataclass(slots=True)
class BufferSaved(AppCommand):
    buffer: Buffer


@dataclass(slots=True)
class ShowEditorStatus(AppCommand):
    text: str


@dataclass(slots=True)
class ShowCommandPalette(AppCommand):
    pass


@dataclass(slots=True)
class ShowFileLauncher(AppCommand):
    pass


@dataclass(slots=True)
class ShowRecentFiles(AppCommand):
    pass


@dataclass(slots=True)
class ShowWorkspaceSwitcher(AppCommand):
    pass


@dataclass(slots=True)
class SearchCurrentFile(AppCommand):
    pass


@dataclass(slots=True)
class SearchProject(AppCommand):
    pass


@dataclass(slots=True)
class TreeContextAction(AppCommand):
    path: Path
    action: str | None


@dataclass(slots=True)
class RequestTreeRefresh(AppCommand):
    pass


@dataclass(slots=True)
class ScheduleTreeRefresh(AppCommand):
    pass


@dataclass(slots=True)
class ReloadTreeFromWatcher(AppCommand):
    pass


@dataclass(slots=True)
class FocusTree(AppCommand):
    pass


@dataclass(slots=True)
class FocusEditor(AppCommand):
    pass


@dataclass(slots=True)
class FocusTerminal(AppCommand):
    pass


@dataclass(slots=True)
class SaveFile(AppCommand):
    pass


@dataclass(slots=True)
class NextBuffer(AppCommand):
    pass


@dataclass(slots=True)
class PreviousBuffer(AppCommand):
    pass


@dataclass(slots=True)
class CloseBuffer(AppCommand):
    pass


@dataclass(slots=True)
class ToggleTerminal(AppCommand):
    pass


@dataclass(slots=True)
class ReloadTree(AppCommand):
    pass


@dataclass(slots=True)
class NewTerminal(AppCommand):
    pass


@dataclass(slots=True)
class NextTerminal(AppCommand):
    pass


@dataclass(slots=True)
class PreviousTerminal(AppCommand):
    pass


@dataclass(slots=True)
class CloseTerminal(AppCommand):
    pass


@dataclass(slots=True)
class RestartTerminal(AppCommand):
    pass


@dataclass(slots=True)
class QuitApp(AppCommand):
    pass


class CommandBus:
    def __init__(self) -> None:
        self._handlers: dict[type[AppCommand], Any] = {}

    def register(self, command_type: type[AppCommand], handler) -> None:
        self._handlers[command_type] = handler

    def dispatch(self, command: AppCommand) -> Any:
        handler = self._handlers.get(type(command))
        if handler is None:
            raise KeyError(f"No handler registered for {type(command).__name__}")
        return handler(command)
