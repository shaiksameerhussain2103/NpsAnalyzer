"""
Configuration management for the automation script agent.
"""

import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field, field_validator

from automation_script_agent.core.exceptions import ConfigurationError


class LoggingConfig(BaseModel):
    """Logging configuration."""

    level: str = Field(default="INFO", description="Logging level")
    format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="Log format string",
    )
    file_path: Optional[str] = Field(default=None, description="Path to log file")
    max_file_size: int = Field(
        default=10485760, description="Maximum log file size in bytes"
    )  # 10MB
    backup_count: int = Field(
        default=5, description="Number of backup log files to keep"
    )

    @field_validator("level")
    @classmethod
    def validate_level(cls, v: str) -> str:
        """Validate logging level."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"Invalid logging level: {v}")
        return v.upper()


class TaskConfig(BaseModel):
    """Configuration for a single task."""

    name: str = Field(..., description="Task name")
    command: str = Field(..., description="Command to execute")
    working_directory: Optional[str] = Field(
        default=None, description="Working directory for the task"
    )
    timeout: Optional[int] = Field(default=300, description="Task timeout in seconds")
    retry_count: int = Field(default=0, description="Number of retries on failure")
    retry_delay: float = Field(
        default=1.0, description="Delay between retries in seconds"
    )
    environment: Dict[str, str] = Field(
        default_factory=dict, description="Environment variables for the task"
    )
    enabled: bool = Field(default=True, description="Whether the task is enabled")

    @field_validator("timeout")
    @classmethod
    def validate_timeout(cls, v: Optional[int]) -> Optional[int]:
        """Validate timeout value."""
        if v is not None and v <= 0:
            raise ValueError("Timeout must be positive")
        return v

    @field_validator("retry_count")
    @classmethod
    def validate_retry_count(cls, v: int) -> int:
        """Validate retry count."""
        if v < 0:
            raise ValueError("Retry count must be non-negative")
        return v

    @field_validator("retry_delay")
    @classmethod
    def validate_retry_delay(cls, v: float) -> float:
        """Validate retry delay."""
        if v < 0:
            raise ValueError("Retry delay must be non-negative")
        return v


class Config(BaseModel):
    """Main configuration class."""

    environment: str = Field(default="development", description="Environment name")
    debug: bool = Field(default=False, description="Debug mode flag")
    logging: LoggingConfig = Field(
        default_factory=LoggingConfig, description="Logging configuration"
    )
    tasks: List[TaskConfig] = Field(
        default_factory=list, description="List of tasks to execute"
    )
    parallel_execution: bool = Field(
        default=False, description="Enable parallel task execution"
    )
    max_workers: int = Field(default=4, description="Maximum number of worker threads")
    health_check_interval: int = Field(
        default=60, description="Health check interval in seconds"
    )
    metrics_enabled: bool = Field(default=True, description="Enable metrics collection")
    api_settings: Dict[str, Any] = Field(
        default_factory=dict, description="API settings"
    )
    auto_src_path: Optional[str] = Field(
        default=None,
        description="Path to auto_src directory containing Java automation functions",
    )

    @field_validator("environment")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        """Validate environment value."""
        valid_environments = ["development", "staging", "production", "test"]
        if v.lower() not in valid_environments:
            raise ValueError(f"Invalid environment: {v}")
        return v.lower()

    @field_validator("max_workers")
    @classmethod
    def validate_max_workers(cls, v: int) -> int:
        """Validate max workers."""
        if v <= 0:
            raise ValueError("Max workers must be positive")
        return v

    @field_validator("health_check_interval")
    @classmethod
    def validate_health_check_interval(cls, v: int) -> int:
        """Validate health check interval."""
        if v <= 0:
            raise ValueError("Health check interval must be positive")
        return v

    @classmethod
    def from_file(cls, config_path: Union[str, Path]) -> "Config":
        """
        Load configuration from a YAML file.

        Args:
            config_path: Path to the configuration file

        Returns:
            Config instance

        Raises:
            ConfigurationError: If the configuration file cannot be loaded
        """
        config_path = Path(config_path)

        if not config_path.exists():
            raise ConfigurationError(
                f"Configuration file not found: {config_path}",
                config_path=str(config_path),
            )

        try:
            with open(config_path, "r", encoding="utf-8") as file:
                data = yaml.safe_load(file)

            if data is None:
                data = {}

            return cls(**data)
        except yaml.YAMLError as e:
            raise ConfigurationError(
                f"Invalid YAML in configuration file: {e}",
                config_path=str(config_path),
            ) from e
        except Exception as e:
            raise ConfigurationError(
                f"Error loading configuration file: {e}",
                config_path=str(config_path),
            ) from e

    @classmethod
    def from_env(cls) -> "Config":
        """
        Load configuration from environment variables.

        Returns:
            Config instance with environment variable overrides
        """
        # Load .env file if it exists
        load_dotenv()

        config_data = {}

        # Environment
        if env_val := os.getenv("AUTOMATION_ENV"):
            config_data["environment"] = env_val

        # Debug mode
        if debug_val := os.getenv("DEBUG"):
            config_data["debug"] = debug_val.lower() in ("true", "1", "yes")

        # Logging configuration
        logging_config = {}
        if log_level := os.getenv("LOG_LEVEL"):
            logging_config["level"] = log_level
        if log_file := os.getenv("LOG_FILE"):
            logging_config["file_path"] = log_file
        if logging_config:
            config_data["logging"] = logging_config

        # Parallel execution
        if parallel_val := os.getenv("PARALLEL_EXECUTION"):
            config_data["parallel_execution"] = parallel_val.lower() in (
                "true",
                "1",
                "yes",
            )

        # Max workers
        if max_workers := os.getenv("MAX_WORKERS"):
            try:
                config_data["max_workers"] = int(max_workers)
            except ValueError:
                pass  # Ignore invalid values

        return cls(**config_data)

    def merge_with_env(self) -> "Config":
        """
        Merge current configuration with environment variables.

        Returns:
            New Config instance with environment variable overrides
        """
        env_config = self.from_env()
        merged_data = self.model_dump()

        # Merge environment-specific values
        for key, value in env_config.model_dump(exclude_unset=True).items():
            if key == "logging":
                # Merge logging configuration
                if "logging" in merged_data:
                    merged_data["logging"].update(value)
                else:
                    merged_data["logging"] = value
            else:
                merged_data[key] = value

        return Config(**merged_data)

    def save_to_file(self, config_path: Union[str, Path]) -> None:
        """
        Save configuration to a YAML file.

        Args:
            config_path: Path where to save the configuration

        Raises:
            ConfigurationError: If the configuration cannot be saved
        """
        config_path = Path(config_path)

        try:
            # Create directory if it doesn't exist
            config_path.parent.mkdir(parents=True, exist_ok=True)

            with open(config_path, "w", encoding="utf-8") as file:
                yaml.dump(
                    self.model_dump(),
                    file,
                    default_flow_style=False,
                    sort_keys=True,
                    indent=2,
                )
        except Exception as e:
            raise ConfigurationError(
                f"Error saving configuration file: {e}",
                config_path=str(config_path),
            ) from e

    def get_enabled_tasks(self) -> List[TaskConfig]:
        """
        Get list of enabled tasks.

        Returns:
            List of enabled task configurations
        """
        return [task for task in self.tasks if task.enabled]

    def get_task_by_name(self, name: str) -> Optional[TaskConfig]:
        """
        Get task configuration by name.

        Args:
            name: Task name

        Returns:
            Task configuration if found, None otherwise
        """
        for task in self.tasks:
            if task.name == name:
                return task
        return None
