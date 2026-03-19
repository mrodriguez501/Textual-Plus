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
        self.state = "idle"
        self.last_error: str | None = None
        self.exit_code: int | None = None
        self.shell: str | None = None

    def start(
        self,
        columns: int,
        rows: int,
        on_output: Callable[[str], None],
        on_exit: Callable[[int | None], None],
    ) -> None:
        if self._alive and self.process is not None and self.process.isalive():
            return

        shell = os.environ.get("SHELL", "/bin/bash")
        self.state = "starting"
        if not self._validate_shell(shell):
            on_exit(None)
            return
        argv = [shell]
        shell_name = Path(shell).name
        if shell_name in {"bash", "zsh"}:
            argv.append("-il")

        env = os.environ.copy()
        env.setdefault("TERM", "xterm-256color")
        self.shell = shell
        self.exit_code = None
        self.last_error = None
        self.screen = pyte.HistoryScreen(
            max(columns, 20),
            max(rows, 2),
            history=self.scrollback,
        )
        self.stream = pyte.Stream(self.screen)

        try:
            self.process = PtyProcessUnicode.spawn(
                argv,
                env=env,
                cwd=str(self.cwd),
                dimensions=(max(rows, 2), max(columns, 20)),
            )
        except Exception as exc:
            self.process = None
            self._alive = False
            self.state = "crashed"
            self.last_error = f"{type(exc).__name__}: {exc}"
            on_exit(None)
            return

        self._alive = True
        self.state = "active"
        self._reader = threading.Thread(
            target=self._read_loop,
            args=(on_output, on_exit),
            daemon=True,
            name=f"terminal-session:{self.cwd}",
        )
        self._reader.start()

    def _validate_shell(self, shell: str) -> bool:
        shell_path = Path(shell)
        if not shell_path.exists():
            self._alive = False
            self.state = "crashed"
            self.last_error = f"Configured shell does not exist: {shell}"
            return False
        if not os.access(shell_path, os.X_OK):
            self._alive = False
            self.state = "crashed"
            self.last_error = f"Configured shell is not executable: {shell}"
            return False
        return True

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
                except Exception as exc:
                    self.last_error = f"{type(exc).__name__}: {exc}"
                    self.state = "crashed"
                    break
                if not chunk:
                    continue
                try:
                    on_output(chunk)
                except Exception:
                    break
        finally:
            self._alive = False
            code = None if self.process is None else self.process.exitstatus
            self.exit_code = code
            if self.state != "crashed":
                self.state = "exited"
            try:
                on_exit(code)
            except Exception:
                pass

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
        self.state = "closing"
        process = self.process
        self.process = None
        if process is not None and not process.closed:
            closer = threading.Thread(
                target=self._close_process,
                args=(process,),
                daemon=True,
                name=f"terminal-close:{self.cwd}",
            )
            closer.start()
            closer.join(timeout=0.5)
        if self._reader is not None and self._reader.is_alive():
            self._reader.join(timeout=0.5)
        self.state = "closed"

    def _close_process(self, process: PtyProcessUnicode) -> None:
        try:
            process.close(force=True)
        except Exception:
            pass
