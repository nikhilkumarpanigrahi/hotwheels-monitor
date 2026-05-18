"""
Logging configuration for the Hot Wheels monitor.

Provides structured logging with consistent formatting.
Log level is controlled via LOG_LEVEL environment variable.
"""
import logging
import os
import sys

DEFAULT_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s"
DEFAULT_DATEFMT = "%Y-%m-%d %H:%M:%S"


def get_logger(name: str) -> logging.Logger:
    """Get a logger with project-standard formatting.

    Reuses existing handlers if the logger already has them
    to avoid duplicate output on repeated calls.
    """
    logger = logging.getLogger(name)

    level = os.getenv("LOG_LEVEL", "INFO").upper()
    logger.setLevel(getattr(logging, level, logging.INFO))

    if logger.handlers:
        return logger

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(fmt=DEFAULT_FORMAT, datefmt=DEFAULT_DATEFMT))
    logger.addHandler(handler)

    return logger
