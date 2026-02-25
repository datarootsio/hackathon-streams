"""Structured logging setup for hackathon streams."""

from __future__ import annotations

import logging
import sys


def setup_logging(level: int = logging.INFO) -> None:
    """
    Configure structured logging for the streams package.

    Outputs JSON-like structured lines to stderr for easy parsing.
    Call once at application startup.
    """
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(_StructuredFormatter())

    root = logging.getLogger("streams")
    root.setLevel(level)
    root.addHandler(handler)
    root.propagate = False


class _StructuredFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        from datetime import datetime, timezone

        ts = datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat()
        level = record.levelname
        name = record.name
        msg = record.getMessage()
        line = f"{ts} [{level}] {name}: {msg}"
        if record.exc_info:
            line += "\n" + self.formatException(record.exc_info)
        return line
