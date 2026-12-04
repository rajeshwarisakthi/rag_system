import logging
from pathlib import Path
from logging.handlers import RotatingFileHandler


def setup_logging(service_name: str):

    # Create logs directory
    log_directory = Path(__file__).resolve().parent / "logs"
    log_directory.mkdir(parents=True, exist_ok=True)

    # Log format
    log_format = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # INFO and above
    app_handler = RotatingFileHandler(
        log_directory / "app.log",
        maxBytes=10 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8"
    )
    app_handler.setLevel(logging.INFO)
    app_handler.setFormatter(log_format)

    # ERROR and above
    error_handler = RotatingFileHandler(
        log_directory / "error.log",
        maxBytes=10 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8"
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(log_format)

    # Console logging for systemd journal
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(log_format)

    # Configure root logger only once per service process
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    if not getattr(root_logger, "_rag_logging_configured", False):

        root_logger.addHandler(app_handler)
        root_logger.addHandler(error_handler)
        root_logger.addHandler(console_handler)

        root_logger._rag_logging_configured = True

    return logging.getLogger(service_name)