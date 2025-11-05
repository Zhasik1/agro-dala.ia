"""Structured logging configuration for the Agro Dala.IA backend."""

from __future__ import annotations

import logging
from typing import Any

import structlog  # type: ignore[import-not-found]

from app.config import Settings

_LOGGING_CONFIGURED = False


def configure_logging(settings: Settings) -> None:
    global _LOGGING_CONFIGURED
    if _LOGGING_CONFIGURED:  # Avoid duplicating handlers when tests create multiple apps.
        return

    logging.basicConfig(level=settings.log_level.upper())

    timestamper = structlog.processors.TimeStamper(fmt="iso")
    processors: list[Any] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        timestamper,
    ]

    if settings.environment == "development":
        renderer: structlog.types.Processor = structlog.dev.ConsoleRenderer()
    else:
        renderer = structlog.processors.JSONRenderer()

    structlog.configure(
        processors=processors + [renderer],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    _LOGGING_CONFIGURED = True
