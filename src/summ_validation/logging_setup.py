from __future__ import annotations

import logging
from pathlib import Path

_LOGGER_NAME = "summ_validation"
_HANDLER_MARKER = "_summ_validation_handler"


def setup_logging(level: str = "INFO", log_file: Path | None = Path("logs/app.log")) -> None:
    """Configure package logging without changing the host application's root logger."""
    logger = logging.getLogger(_LOGGER_NAME)
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    logger.propagate = False

    if not any(getattr(handler, _HANDLER_MARKER, False) for handler in logger.handlers):
        stream_handler = logging.StreamHandler()
        setattr(stream_handler, _HANDLER_MARKER, True)
        logger.addHandler(stream_handler)

    if log_file is not None and not any(
        getattr(handler, _HANDLER_MARKER, False)
        and getattr(handler, "baseFilename", None) == str(log_file.resolve())
        for handler in logger.handlers
    ):
        log_file.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        setattr(file_handler, _HANDLER_MARKER, True)
        logger.addHandler(file_handler)
