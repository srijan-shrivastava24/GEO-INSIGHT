"""
Logging configuration.

Provides a single `configure_logging()` entrypoint, called once at app
startup, and a `get_logger(name)` helper for use everywhere else. This
avoids the common problem of every module calling `logging.basicConfig`
differently (or not at all).

Two formats are supported:
- Human-readable text (default; convenient for local development)
- Structured JSON (enable with LOG_JSON=true; convenient for log
  aggregation systems in production, e.g. CloudWatch, Datadog, ELK)
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any

from app.config import get_settings


class JsonFormatter(logging.Formatter):
    """Minimal, dependency-free JSON log formatter."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        # Allow callers to attach structured context via `extra={...}`.
        reserved = set(logging.LogRecord(
            "", 0, "", 0, "", (), None
        ).__dict__.keys()) | {"message"}
        for key, value in record.__dict__.items():
            if key not in reserved and key not in payload:
                payload[key] = value

        return json.dumps(payload, default=str)


def configure_logging() -> None:
    """
    Configure the root logger for the whole process.

    Call this once, as early as possible (in `main.py`, before the FastAPI
    app is created), so every module's `logging.getLogger(__name__)` call
    inherits a consistent configuration.
    """
    settings = get_settings()

    root_logger = logging.getLogger()
    root_logger.setLevel(settings.log_level)

    # Avoid duplicate handlers if configure_logging() is called more than
    # once (e.g. in tests, or under a reloader).
    root_logger.handlers.clear()

    handler = logging.StreamHandler(stream=sys.stdout)

    if settings.log_json:
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter(
                fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )

    root_logger.addHandler(handler)

    # Quiet down noisy third-party loggers unless we're debugging.
    if settings.log_level != "DEBUG":
        logging.getLogger("httpx").setLevel(logging.WARNING)
        logging.getLogger("httpcore").setLevel(logging.WARNING)
        logging.getLogger("uvicorn.access").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Return a module-scoped logger. Use `get_logger(__name__)`."""
    return logging.getLogger(name)
