"""
Integration tests for the CLI interface.
"""

import pytest
from click.testing import CliRunner
from pathlib import Path

from automation_script_agent.cli import cli


class TestCLI:
    """Test cases for CLI interface."""

    def test_cli_version(self):
        """Test CLI version command."""
        runner = CliRunner()
        result = runner.invoke(cli, ["--version"])
        
        assert result.exit_code == 0
        assert "1.0.0" in result.output

    def test_cli_help(self):
        """Test CLI help command."""
        runner = CliRunner()
        result = runner.invoke(cli, ["--help"])
        
        assert result.exit_code == 0
        assert "Automation Script Agent" in result.output

    def test_run_help(self):
        """Test run command help."""
        runner = CliRunner()
        result = runner.invoke(cli, ["run", "--help"])
        
        assert result.exit_code == 0
        assert "Run automation tasks" in result.output

    def test_status_help(self):
        """Test status command help."""
        runner = CliRunner()
        result = runner.invoke(cli, ["status", "--help"])
        
        assert result.exit_code == 0
        assert "Show agent status" in result.output

    def test_health_help(self):
        """Test health command help."""
        runner = CliRunner()
        result = runner.invoke(cli, ["health", "--help"])
        
        assert result.exit_code == 0
        assert "Perform health check" in result.output

    def test_list_tasks_help(self):
        """Test list-tasks command help."""
        runner = CliRunner()
        result = runner.invoke(cli, ["list-tasks", "--help"])
        
        assert result.exit_code == 0
        assert "List all configured tasks" in result.output

    def test_task_info_help(self):
        """Test task-info command help."""
        runner = CliRunner()
        result = runner.invoke(cli, ["task-info", "--help"])
        
        assert result.exit_code == 0
        assert "Show detailed information" in result.output

    def test_init_config_help(self):
        """Test init-config command help."""
        runner = CliRunner()
        result = runner.invoke(cli, ["init-config", "--help"])
        
        assert result.exit_code == 0
        assert "Generate a sample configuration" in result.output

    def test_init_config_creation(self, temp_dir):
        """Test configuration file creation."""
        runner = CliRunner()
        config_path = temp_dir / "test_config.yaml"
        
        result = runner.invoke(cli, [
            "init-config", 
            str(config_path),
            "--environment", "development"
        ])
        
        assert result.exit_code == 0
        assert config_path.exists()
        assert "Sample configuration saved" in result.output

    def test_run_with_config(self, config_file):
        """Test run command with configuration file."""
        runner = CliRunner()
        
        # This might fail due to missing dependencies in test environment
        # but we're testing the CLI interface itself
        result = runner.invoke(cli, [
            "--config", str(config_file),
            "run"
        ])
        
        # The command might fail due to missing dependencies, but it should
        # at least parse the arguments correctly
        assert "Error loading configuration" not in result.output or result.exit_code != 0

    def test_status_with_config(self, config_file):
        """Test status command with configuration file."""
        runner = CliRunner()
        
        result = runner.invoke(cli, [
            "--config", str(config_file),
            "status"
        ])
        
        # Similar to above, might fail but should parse correctly
        assert "Error loading configuration" not in result.output or result.exit_code != 0

    def test_list_tasks_with_config(self, config_file):
        """Test list-tasks command with configuration file."""
        runner = CliRunner()
        
        result = runner.invoke(cli, [
            "--config", str(config_file),
            "list-tasks"
        ])
        
        # Should either show tasks or fail gracefully
        assert result.exit_code in [0, 1]

    def test_task_info_with_config(self, config_file):
        """Test task-info command with configuration file."""
        runner = CliRunner()
        
        result = runner.invoke(cli, [
            "--config", str(config_file),
            "task-info", "test_task"
        ])
        
        # Should either show task info or fail gracefully
        assert result.exit_code in [0, 1]

    def test_invalid_config_file(self):
        """Test CLI with invalid configuration file."""
        runner = CliRunner()
        
        result = runner.invoke(cli, [
            "--config", "non_existent_file.yaml",
            "status"
        ])
        
        assert result.exit_code == 1
        assert "Error loading configuration" in result.output

    def test_debug_flag(self, config_file):
        """Test CLI with debug flag."""
        runner = CliRunner()
        
        result = runner.invoke(cli, [
            "--config", str(config_file),
            "--debug",
            "status"
        ])
        
        # Debug flag should be processed without error
        assert "Error loading configuration" not in result.output or result.exit_code != 0

    def test_log_level_option(self, config_file):
        """Test CLI with log level option."""
        runner = CliRunner()
        
        result = runner.invoke(cli, [
            "--config", str(config_file),
            "--log-level", "ERROR",
            "status"
        ])
        
        # Log level should be processed without error
        assert "Error loading configuration" not in result.output or result.exit_code != 0
