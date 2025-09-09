"""
Automation service for executing tasks.
"""

import os
import subprocess
import time
from logging import Logger
from pathlib import Path
from typing import Any, Dict, Optional

from automation_script_agent.core.config import Config, TaskConfig
from automation_script_agent.core.exceptions import ExecutionError
from automation_script_agent.utils.helpers import run_command, format_duration


class AutomationService:
    """
    Service class responsible for executing automation tasks.

    This class provides the core functionality for task execution,
    including environment setup, command execution, and result handling.
    """

    def __init__(self, config: Config, logger: Logger) -> None:
        """
        Initialize the automation service.

        Args:
            config: Configuration object
            logger: Logger instance
        """
        self.config = config
        self.logger = logger

    def execute_task(self, task: TaskConfig) -> Dict[str, Any]:
        """
        Execute a single automation task.

        Args:
            task: Task configuration

        Returns:
            Dictionary containing execution results
        """
        start_time = time.time()
        self.logger.info(f"Starting execution of task: {task.name}")

        try:
            # Validate task before execution
            self._validate_task_execution(task)

            # Setup execution environment
            env = self._prepare_environment(task)
            cwd = self._get_working_directory(task)

            # Execute task with retry logic
            result = self._execute_with_retry(task, env, cwd)

            execution_time = time.time() - start_time
            result["execution_time"] = execution_time
            result["execution_time_formatted"] = format_duration(execution_time)

            # Log execution result
            if result["success"]:
                self.logger.info(
                    f"Task '{task.name}' completed successfully in {format_duration(execution_time)}"
                )
            else:
                self.logger.error(
                    f"Task '{task.name}' failed after {format_duration(execution_time)}: {result.get('error', 'Unknown error')}"
                )

            return result

        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = f"Unexpected error executing task '{task.name}': {e}"
            self.logger.error(error_msg)

            return {
                "success": False,
                "task_name": task.name,
                "error": str(e),
                "exception_type": type(e).__name__,
                "execution_time": execution_time,
                "execution_time_formatted": format_duration(execution_time),
            }

    def _validate_task_execution(self, task: TaskConfig) -> None:
        """
        Validate task before execution.

        Args:
            task: Task configuration

        Raises:
            ExecutionError: If validation fails
        """
        if not task.enabled:
            raise ExecutionError(
                f"Task '{task.name}' is disabled",
                task_name=task.name,
            )

        if not task.command.strip():
            raise ExecutionError(
                f"Task '{task.name}' has empty command",
                task_name=task.name,
            )

        # Validate working directory
        if task.working_directory:
            work_dir = Path(task.working_directory)
            if not work_dir.exists():
                raise ExecutionError(
                    f"Working directory does not exist: {work_dir}",
                    task_name=task.name,
                )

    def _prepare_environment(self, task: TaskConfig) -> Dict[str, str]:
        """
        Prepare environment variables for task execution.

        Args:
            task: Task configuration

        Returns:
            Environment variables dictionary
        """
        # Start with current environment
        env = os.environ.copy()

        # Add task-specific environment variables
        if task.environment:
            env.update(task.environment)

        # Add automation agent specific variables
        env["AUTOMATION_AGENT_TASK_NAME"] = task.name
        env["AUTOMATION_AGENT_ENVIRONMENT"] = self.config.environment

        return env

    def _get_working_directory(self, task: TaskConfig) -> Optional[str]:
        """
        Get working directory for task execution.

        Args:
            task: Task configuration

        Returns:
            Working directory path or None
        """
        if task.working_directory:
            work_dir = Path(task.working_directory)
            if work_dir.is_absolute():
                return str(work_dir)
            else:
                # Relative to current working directory
                return str(Path.cwd() / work_dir)

        return None

    def _execute_with_retry(
        self, task: TaskConfig, env: Dict[str, str], cwd: Optional[str]
    ) -> Dict[str, Any]:
        """
        Execute task command with retry logic.

        Args:
            task: Task configuration
            env: Environment variables
            cwd: Working directory

        Returns:
            Execution result
        """
        last_result = None

        for attempt in range(task.retry_count + 1):
            if attempt > 0:
                self.logger.info(
                    f"Retrying task '{task.name}' (attempt {attempt + 1}/{task.retry_count + 1})"
                )
                time.sleep(task.retry_delay)

            result = self._execute_command(task, env, cwd)

            if result["success"]:
                if attempt > 0:
                    result["retry_attempt"] = attempt + 1
                return result

            last_result = result

            if attempt < task.retry_count:
                self.logger.warning(
                    f"Task '{task.name}' failed (attempt {attempt + 1}), retrying in {task.retry_delay} seconds..."
                )

        # All attempts failed
        if last_result:
            last_result["total_attempts"] = task.retry_count + 1
            last_result["error"] = (
                f"Task failed after {task.retry_count + 1} attempts. Last error: {last_result.get('error', 'Unknown error')}"
            )

        return last_result or {
            "success": False,
            "task_name": task.name,
            "error": "No execution result available",
        }

    def _execute_command(
        self, task: TaskConfig, env: Dict[str, str], cwd: Optional[str]
    ) -> Dict[str, Any]:
        """
        Execute the actual command.

        Args:
            task: Task configuration
            env: Environment variables
            cwd: Working directory

        Returns:
            Execution result
        """
        self.logger.debug(f"Executing command for task '{task.name}': {task.command}")

        # Use helper function to run command
        result = run_command(
            command=task.command,
            cwd=cwd,
            env=env,
            timeout=task.timeout,
            capture_output=True,
        )

        # Add task-specific information
        result["task_name"] = task.name
        result["working_directory"] = cwd

        # Log command output if in debug mode
        if self.config.debug and result.get("stdout"):
            self.logger.debug(f"Task '{task.name}' stdout: {result['stdout'][:1000]}")

        if not result["success"] and result.get("stderr"):
            self.logger.debug(f"Task '{task.name}' stderr: {result['stderr'][:1000]}")

        return result

    def get_task_status(self, task_name: str) -> Dict[str, Any]:
        """
        Get status of a specific task.

        Args:
            task_name: Name of the task

        Returns:
            Task status information
        """
        task = self.config.get_task_by_name(task_name)

        if task is None:
            return {
                "exists": False,
                "error": f"Task not found: {task_name}",
            }

        return {
            "exists": True,
            "name": task.name,
            "enabled": task.enabled,
            "command": task.command,
            "working_directory": task.working_directory,
            "timeout": task.timeout,
            "retry_count": task.retry_count,
            "retry_delay": task.retry_delay,
            "environment_vars": len(task.environment),
        }

    def validate_all_tasks(self) -> Dict[str, Any]:
        """
        Validate all configured tasks.

        Returns:
            Validation results for all tasks
        """
        results = {
            "total_tasks": len(self.config.tasks),
            "valid_tasks": 0,
            "invalid_tasks": 0,
            "task_results": {},
        }

        for task in self.config.tasks:
            try:
                self._validate_task_execution(task)
                results["task_results"][task.name] = {
                    "valid": True,
                    "enabled": task.enabled,
                }
                results["valid_tasks"] += 1
            except Exception as e:
                results["task_results"][task.name] = {
                    "valid": False,
                    "error": str(e),
                    "enabled": task.enabled,
                }
                results["invalid_tasks"] += 1

        return results
