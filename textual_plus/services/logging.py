from __future__ import annotations

import json
import logging
import os
import tempfile
from logging.handlers import RotatingFileHandler
from pathlib import Path


class StructuredLogFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        for key in ("component", "action", "workspace", "path", "fatal", "exception_type"):
            value = getattr(record, key, None)
            if value not in (None, ""):
                payload[key] = value

        if record.exc_info:
            payload["traceback"] = self.formatException(record.exc_info)

        return " ".join(f"{key}={json.dumps(value, ensure_ascii=True)}" for key, value in payload.items())


def resolve_log_dir(root: Path | None = None) -> Path:
    if root is not None:
        return root
    return Path.home() / ".textual_plus" / "logs"


def build_app_logger(log_dir: Path, mirror_to_stderr: bool | None = None) -> tuple[logging.Logger, Path]:
    log_dir = ensure_log_dir(log_dir)
    log_path = log_dir / "textual_plus.log"

    logger = logging.getLogger("textual_plus")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()

    formatter = StructuredLogFormatter(datefmt="%Y-%m-%dT%H:%M:%S")
    file_handler = RotatingFileHandler(
        log_path,
        maxBytes=1_000_000,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    should_mirror = mirror_to_stderr
    if should_mirror is None:
        should_mirror = os.environ.get("TEXTUAL_PLUS_LOG_STDERR") == "1"
    if should_mirror:
        stderr_handler = logging.StreamHandler()
        stderr_handler.setFormatter(formatter)
        logger.addHandler(stderr_handler)

    return logger, log_path


def ensure_log_dir(log_dir: Path) -> Path:
    try:
        log_dir.mkdir(parents=True, exist_ok=True)
        return log_dir
    except OSError:
        fallback = Path(tempfile.gettempdir()) / "textual_plus_logs"
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback
