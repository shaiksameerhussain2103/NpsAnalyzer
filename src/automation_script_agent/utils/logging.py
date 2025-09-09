"""
Logging utilities for the automation script agent.
"""

import logging
import logging.handlers
import sys
from pathlib import Path
from typing import Optional

from automation_script_agent.core.config import LoggingConfig


def setup_logging(config: LoggingConfig) -> logging.Logger:
    """
    Setup logging configuration.

    Args:
        config: Logging configuration

    Returns:
        Configured logger instance
    """
    logger = logging.getLogger("automation_script_agent")
    logger.setLevel(getattr(logging, config.level))

    # Remove existing handlers
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)

    # Create formatter
    formatter = logging.Formatter(config.format)

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # File handler (if configured)
    if config.file_path:
        file_path = Path(config.file_path)
        file_path.parent.mkdir(parents=True, exist_ok=True)

        file_handler = logging.handlers.RotatingFileHandler(
            file_path,
            maxBytes=config.max_file_size,
            backupCount=config.backup_count,
            encoding="utf-8",
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    # Prevent logging from propagating to root logger
    logger.propagate = False

    return logger


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """
    Get a logger instance.

    Args:
        name: Logger name (defaults to automation_script_agent)

    Returns:
        Logger instance
    """
    if name is None:
        name = "automation_script_agent"
    return logging.getLogger(name)


class ContextualLogger:
    """
    A logger wrapper that adds contextual information to log messages.
    """

    def __init__(self, logger: logging.Logger, context: dict) -> None:
        """
        Initialize the contextual logger.

        Args:
            logger: Base logger instance
            context: Context information to add to log messages
        """
        self.logger = logger
        self.context = context

    def _format_message(self, message: str) -> str:
        """
        Format message with context information.

        Args:
            message: Original message

        Returns:
            Formatted message with context
        """
        if self.context:
            context_str = " ".join(f"{k}={v}" for k, v in self.context.items())
            return f"[{context_str}] {message}"
        return message

    def debug(self, message: str, *args, **kwargs) -> None:
        """Log debug message with context."""
        self.logger.debug(self._format_message(message), *args, **kwargs)

    def info(self, message: str, *args, **kwargs) -> None:
        """Log info message with context."""
        self.logger.info(self._format_message(message), *args, **kwargs)

    def warning(self, message: str, *args, **kwargs) -> None:
        """Log warning message with context."""
        self.logger.warning(self._format_message(message), *args, **kwargs)

    def error(self, message: str, *args, **kwargs) -> None:
        """Log error message with context."""
        self.logger.error(self._format_message(message), *args, **kwargs)

    def critical(self, message: str, *args, **kwargs) -> None:
        """Log critical message with context."""
        self.logger.critical(self._format_message(message), *args, **kwargs)

    def exception(self, message: str, *args, **kwargs) -> None:
        """Log exception message with context."""
        self.logger.exception(self._format_message(message), *args, **kwargs)
