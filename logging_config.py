"""
Structured JSON logging setup using python-json-logger.

Every log line is emitted as a single JSON object with a timestamp, level,
logger name, message, and any extra fields bound from middleware (such as
the request_id). Structured logs are the foundation of log aggregation
pipelines in production (Loki, CloudWatch, Datadog, etc.).
"""

import logging
import os
import sys
from pythonjsonlogger import jsonlogger


def configure_logging() -> None:
    """Configure the root logger to emit JSON to stdout."""
    level_name = os.getenv("LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)

    root = logging.getLogger()
    # Clear any handlers installed by libraries at import time
    for handler in list(root.handlers):
        root.removeHandler(handler)

    handler = logging.StreamHandler(sys.stdout)
    formatter = jsonlogger.JsonFormatter(
        "%(asctime)s %(levelname)s %(name)s %(message)s",
        rename_fields={"asctime": "timestamp", "levelname": "level"},
    )
    handler.setFormatter(formatter)
    root.addHandler(handler)
    root.setLevel(level)

    # Align uvicorn loggers with our JSON formatter
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        lg = logging.getLogger(name)
        lg.handlers = [handler]
        lg.setLevel(level)
        lg.propagate = False
