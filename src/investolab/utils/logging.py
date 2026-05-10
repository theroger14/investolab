"""Centralised logging configuration backed by ``rich``.

All investolab modules should call :func:`get_logger` instead of using
``logging.getLogger`` directly so that handlers and formatting stay consistent
across the CLI and library entry points.
"""

from __future__ import annotations

import logging
import os
from logging import Logger

from rich.logging import RichHandler

_CONFIGURED = False
_DEFAULT_FORMAT = "%(message)s"


def _configure_root() -> None:
    """Install a single :class:`RichHandler` on the root logger.

    Idempotent — repeated calls are a no-op so that test runs and CLI
    invocations do not stack handlers.
    """
    global _CONFIGURED
    if _CONFIGURED:
        return

    level_name = os.environ.get("INVESTOLAB_LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)

    handler = RichHandler(
        rich_tracebacks=True,
        show_time=True,
        show_path=False,
        markup=False,
    )
    handler.setFormatter(logging.Formatter(_DEFAULT_FORMAT, datefmt="[%X]"))

    root = logging.getLogger("investolab")
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level)
    root.propagate = False

    _CONFIGURED = True


def get_logger(name: str) -> Logger:
    """Return a namespaced logger under the ``investolab`` tree.

    Parameters
    ----------
    name:
        Module name; the leading ``investolab.`` prefix is added automatically
        when callers pass a bare module name.
    """
    _configure_root()
    if not name.startswith("investolab"):
        name = f"investolab.{name}"
    return logging.getLogger(name)
