"""
Pytest configuration and fixtures.
"""

import os
import tempfile
from pathlib import Path
import pytest

from automation_script_agent.core.config import Config, TaskConfig, LoggingConfig


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        yield Path(tmp_dir)


@pytest.fixture
def sample_config():
    """Create a sample configuration for testing."""
    return Config(
        environment="test",
        debug=True,
        logging=LoggingConfig(
            level="DEBUG",
            file_path=None,
        ),
        tasks=[
            TaskConfig(
                name="test_task",
                command="echo 'test'",
                timeout=10,
                retry_count=0,
                enabled=True,
            ),
            TaskConfig(
                name="disabled_task",
                command="echo 'disabled'",
                timeout=5,
                enabled=False,
            ),
        ],
        parallel_execution=False,
        max_workers=1,
    )


@pytest.fixture
def sample_task():
    """Create a sample task configuration for testing."""
    return TaskConfig(
        name="sample_task",
        command="echo 'Hello, World!'",
        timeout=30,
        retry_count=1,
        retry_delay=0.1,
        enabled=True,
    )


@pytest.fixture
def config_file(temp_dir, sample_config):
    """Create a temporary configuration file."""
    config_path = temp_dir / "test_config.yaml"
    sample_config.save_to_file(config_path)
    return config_path


@pytest.fixture
def mock_env(monkeypatch):
    """Mock environment variables for testing."""
    test_env = {
        "AUTOMATION_ENV": "test",
        "LOG_LEVEL": "DEBUG",
        "DEBUG": "true",
        "PARALLEL_EXECUTION": "false",
        "MAX_WORKERS": "2",
    }
    
    for key, value in test_env.items():
        monkeypatch.setenv(key, value)
    
    return test_env
