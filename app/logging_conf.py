"""Logging configuration for MyID microservice"""
import logging
import sys
from pythonjsonlogger import jsonlogger
from app.core.settings import settings


logger = logging.getLogger("myid-microservice")


class CustomJsonFormatter(jsonlogger.JsonFormatter):
    """
    Custom JSON formatter that adds contextual metadata and prevents KeyErrors.
    Compatible with Grafana Loki / ELK / Prometheus logging pipelines.
    """

    def add_fields(self, log_record, record, message_dict):
        # Call parent method (ensures basic fields like message are added)
        super().add_fields(log_record, record, message_dict)

        # Ensure standard logging fields exist
        if 'levelname' not in log_record:
            log_record['levelname'] = record.levelname
        if 'name' not in log_record:
            log_record['name'] = record.name
        if 'asctime' not in log_record:
            log_record['asctime'] = self.formatTime(record, self.datefmt)

        # Add custom fields
        log_record['service'] = 'myid-microservice'
        log_record['environment'] = getattr(settings, "APP_ENV", "unknown")
        log_record['level'] = record.levelname
        log_record['logger'] = record.name

        # Optionally include pathname and line number
        log_record['path'] = record.pathname
        log_record['line'] = record.lineno


def setup_logging():
    """Setup global logging configuration for the microservice."""

    # Clear existing handlers (avoid duplicate logs)
    logger.handlers.clear()

    # Set log level (from .env or default INFO)
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
    logger.setLevel(log_level)

    # Stream handler (stdout)
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(log_level)

    # Formatter
    if settings.LOG_FORMAT.lower() == "json":
        formatter = CustomJsonFormatter(
            fmt="%(asctime)s %(levelname)s %(name)s %(message)s",
            rename_fields={
                "levelname": "level",
                "name": "logger",
                "asctime": "timestamp"
            },
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    else:
        formatter = logging.Formatter(
            fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

    handler.setFormatter(formatter)
    logger.addHandler(handler)

    # Prevent propagation to root (no double logging)
    logger.propagate = False

    # Apply same config to Uvicorn / FastAPI loggers
    uvicorn_loggers = [
        "uvicorn",
        "uvicorn.error",
        "uvicorn.access",
        "fastapi",
    ]
    for name in uvicorn_loggers:
        uv_logger = logging.getLogger(name)
        uv_logger.handlers.clear()
        uv_logger.setLevel(log_level)
        uv_logger.addHandler(handler)
        uv_logger.propagate = False

    logger.info("✅ Logging configured successfully", extra={"format": settings.LOG_FORMAT})
    return logger
