"""Shared utilities — Rich Console singleton and logging setup."""

from __future__ import annotations

import logging
import sys

from rich.console import Console

console = Console(highlight=False, stderr=False)
err_console = Console(highlight=False, stderr=True)

_LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
_LOG_DATE_FMT = "%Y-%m-%d %H:%M:%S"


def setup_logging(level: int = logging.DEBUG) -> logging.Logger:
    """Configure root logger once; returns the ``automation`` logger."""
    logger = logging.getLogger("automation")
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stderr)
        handler.setLevel(level)
        handler.setFormatter(logging.Formatter(_LOG_FORMAT, datefmt=_LOG_DATE_FMT))
        logger.addHandler(handler)
        logger.setLevel(level)
    return logger
