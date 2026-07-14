"""Logging configuration for the trading bot.

Writes structured logs with timestamps to ``logs/trading.log`` and optionally
mirrors INFO+ messages to stderr for CLI feedback.
"""

from __future__ import annotations

import logging
from pathlib import Path

_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# Project root: trading_bot/ (parent of the bot/ package)
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_DEFAULT_LOG_DIR = _PROJECT_ROOT / "logs"
_DEFAULT_LOG_FILE = _DEFAULT_LOG_DIR / "trading.log"

_configured = False


def setup_logging(
    *,
    log_file: Path | None = None,
    level: int = logging.INFO,
    console: bool = True,
) -> logging.Logger:
    """Configure application logging once and return the root bot logger.

    Args:
        log_file: Destination log file. Defaults to ``logs/trading.log``.
        level: Minimum log level for handlers.
        console: If True, also emit logs to stderr.

    Returns:
        Configured logger named ``trading_bot``.
    """
    global _configured

    logger = logging.getLogger("trading_bot")
    if _configured:
        return logger

    target = log_file or _DEFAULT_LOG_FILE
    target.parent.mkdir(parents=True, exist_ok=True)

    logger.setLevel(level)
    logger.handlers.clear()
    logger.propagate = False

    formatter = logging.Formatter(_LOG_FORMAT, datefmt=_DATE_FORMAT)

    file_handler = logging.FileHandler(target, encoding="utf-8")
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    if console:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.WARNING)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    _configured = True
    logger.debug("Logging initialized -> %s", target)
    return logger


def get_logger(name: str | None = None) -> logging.Logger:
    """Return a child logger under ``trading_bot``.

    Ensures logging is configured before returning the logger.
    """
    setup_logging()
    if name:
        return logging.getLogger(f"trading_bot.{name}")
    return logging.getLogger("trading_bot")
