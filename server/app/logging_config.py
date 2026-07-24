import logging
import logging.config
import sys

logger = logging.getLogger("pasto")


class ColouredFormatter(logging.Formatter):
    """
    Custom log formatter that adds ANSI colors to the log level
    and displays the filename instead of the full system path.
    """

    # ANSI escape sequences for text colors
    CYAN = "\033[36m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    RED = "\033[31m"
    BOLD_RED = "\033[1;31m"
    RESET = "\033[0m"

    COLORS = {
        logging.DEBUG: CYAN,
        logging.INFO: GREEN,
        logging.WARNING: YELLOW,
        logging.ERROR: RED,
        logging.CRITICAL: BOLD_RED,
    }

    def __init__(self, fmt: str | None = None, datefmt: str | None = None) -> None:
        super().__init__(fmt=fmt, datefmt=datefmt)

    def format(self, record: logging.LogRecord) -> str:
        # Check if output is a TTY or if ANSI colors are supported
        use_color = sys.stdout.isatty()
        orig_levelname = record.levelname

        if use_color:
            color = self.COLORS.get(record.levelno, self.RESET)
            record.levelname = f"{color}{orig_levelname}{self.RESET}"

        # Standard formatter formatting
        result = super().format(record)

        # Restore original levelname so the record can be reused if needed
        record.levelname = orig_levelname
        return result


def setup_logging(log_level: str = "INFO") -> None:
    """
    Configure the global Python logging system, ensuring application logs
    and library logs (like Uvicorn and SQLAlchemy) use a standard,
    highly readable format.
    """
    level = log_level.upper()
    valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
    if level not in valid_levels:
        level = "INFO"

    # Use %(filename)s instead of %(pathname)s to keep log lines compact
    log_format = "[%(asctime)s] %(levelname)s in %(filename)s:%(lineno)d: %(message)s"

    config = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "standard": {
                "()": "app.logging_config.ColouredFormatter",
                "fmt": log_format,
                "datefmt": "%Y-%m-%d %H:%M:%S",
            },
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "formatter": "standard",
                "stream": "ext://sys.stdout",
            },
        },
        "root": {
            "level": level,
            "handlers": ["console"],
        },
        "loggers": {
            # Standardize Uvicorn logger format
            "uvicorn": {
                "level": level,
                "handlers": ["console"],
                "propagate": False,
            },
            "uvicorn.error": {
                "level": level,
                "handlers": ["console"],
                "propagate": False,
            },
            # We mute Uvicorn's standard line-by-line access log (by setting it to WARNING)
            # because our custom FastAPI middleware logs requests with richer details (e.g. latency, user ID)
            "uvicorn.access": {
                "level": "WARNING",
                "handlers": ["console"],
                "propagate": False,
            },
            # SQLModel/SQLAlchemy engine logging configuration
            "sqlalchemy.engine": {
                "level": "WARNING",
                "handlers": ["console"],
                "propagate": False,
            },
            # Pasto application logger
            "pasto": {
                "level": level,
                "handlers": ["console"],
                "propagate": False,
            },
        },
    }

    logging.config.dictConfig(config)
    logger.info("Logging configured successfully. Log level set to %s", level)
