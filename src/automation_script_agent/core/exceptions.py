"""
Custom exceptions for the automation script agent.
"""

from typing import Any, Dict, Optional


class AutomationAgentError(Exception):
    """Base exception class for all automation agent errors."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None) -> None:
        """
        Initialize the exception.

        Args:
            message: Error message
            details: Additional error details
        """
        super().__init__(message)
        self.message = message
        self.details = details or {}

    def __str__(self) -> str:
        """String representation of the exception."""
        if self.details:
            return f"{self.message}. Details: {self.details}"
        return self.message


class ConfigurationError(AutomationAgentError):
    """Raised when there are configuration-related errors."""

    def __init__(
        self,
        message: str,
        config_path: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Initialize the configuration error.

        Args:
            message: Error message
            config_path: Path to the configuration file
            details: Additional error details
        """
        super().__init__(message, details)
        self.config_path = config_path


class ExecutionError(AutomationAgentError):
    """Raised when there are errors during task execution."""

    def __init__(
        self,
        message: str,
        task_name: Optional[str] = None,
        exit_code: Optional[int] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Initialize the execution error.

        Args:
            message: Error message
            task_name: Name of the failed task
            exit_code: Exit code from failed execution
            details: Additional error details
        """
        super().__init__(message, details)
        self.task_name = task_name
        self.exit_code = exit_code


class ValidationError(AutomationAgentError):
    """Raised when data validation fails."""

    def __init__(
        self,
        message: str,
        field_name: Optional[str] = None,
        field_value: Any = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Initialize the validation error.

        Args:
            message: Error message
            field_name: Name of the field that failed validation
            field_value: Value that failed validation
            details: Additional error details
        """
        super().__init__(message, details)
        self.field_name = field_name
        self.field_value = field_value


class ConnectionError(AutomationAgentError):
    """Raised when there are connection-related errors."""

    def __init__(
        self,
        message: str,
        host: Optional[str] = None,
        port: Optional[int] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Initialize the connection error.

        Args:
            message: Error message
            host: Host that couldn't be connected to
            port: Port that couldn't be connected to
            details: Additional error details
        """
        super().__init__(message, details)
        self.host = host
        self.port = port


class TimeoutError(AutomationAgentError):
    """Raised when operations timeout."""

    def __init__(
        self,
        message: str,
        timeout_duration: Optional[float] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Initialize the timeout error.

        Args:
            message: Error message
            timeout_duration: Duration after which timeout occurred
            details: Additional error details
        """
        super().__init__(message, details)
        self.timeout_duration = timeout_duration
