from __future__ import annotations

import os
import threading
from pathlib import Path
from typing import Callable

import pyte
from ptyprocess import PtyProcessUnicode


class TerminalSession:
    """A PTY-backed shell session rendered through pyte."""

    def __init__(self, cwd: Path, scrollback: int = 2000) -> None:
        self.cwd = cwd
        self.scrollback = scrollback
        self.process: PtyProcessUnicode | None = None
        self.screen: pyte.HistoryScreen | None = None
        self.stream: pyte.Stream | None = None
        self._reader: threading.Thread | None = None
        self._alive = False

    def start(
        self,
        columns: int,
        rows: int,
        on_output: Callable[[str], None],
        on_exit: Callable[[int | None], None],
    ) -> None:
        shell = os.environ.get("SHELL", "/bin/bash")
        argv = [shell]
        shell_name = Path(shell).name
        if shell_name in {"bash", "zsh"}:
            argv.append("-il")

        env = os.environ.copy()
        env.setdefault("TERM", "xterm-256color")
        self.process = PtyProcessUnicode.spawn(
            argv,
            env=env,
            cwd=str(self.cwd),
            dimensions=(max(rows, 2), max(columns, 20)),
        )
        self.screen = pyte.HistoryScreen(
            max(columns, 20),
            max(rows, 2),
            history=self.scrollback,
        )
        self.stream = pyte.Stream(self.screen)
        self._alive = True
        self._reader = threading.Thread(
            target=self._read_loop,
            args=(on_output, on_exit),
            daemon=True,
        )
        self._reader.start()

    def _read_loop(
        self,
        on_output: Callable[[str], None],
        on_exit: Callable[[int | None], None],
    ) -> None:
        try:
            while self._alive and self.process is not None and self.process.isalive():
                try:
                    chunk = self.process.read(4096)
                except EOFError:
                    break
                if not chunk:
                    continue
                on_output(chunk)
        finally:
            self._alive = False
            code = None if self.process is None else self.process.exitstatus
            on_exit(code)

    def feed(self, data: str) -> None:
        if self.process is not None and self.process.isalive():
            self.process.write(data)

    def resize(self, columns: int, rows: int) -> None:
        if self.process is not None and self.process.isalive():
            self.process.setwinsize(max(rows, 2), max(columns, 20))
        if self.screen is not None:
            self.screen.resize(max(rows, 2), max(columns, 20))

    def close(self) -> None:
        self._alive = False
        if self.process is not None and self.process.isalive():
            self.process.terminate(force=True)
