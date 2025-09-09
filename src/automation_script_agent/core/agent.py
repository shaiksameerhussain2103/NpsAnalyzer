"""
Main automation agent implementation.
"""

import asyncio
import logging
import signal
import subprocess
import sys
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from automation_script_agent.core.config import Config, TaskConfig
from automation_script_agent.core.exceptions import ExecutionError, ValidationError
from automation_script_agent.utils.logging import setup_logging
from automation_script_agent.services.automation import AutomationService


class AutomationAgent:
    """
    Main automation agent class responsible for orchestrating task execution.

    This class implements the core functionality of the automation script agent,
    including task management, execution, monitoring, and error handling.
    """

    def __init__(self, config: Config) -> None:
        """
        Initialize the automation agent.

        Args:
            config: Configuration object
        """
        self.config = config
        self.logger = setup_logging(config.logging)
        self.automation_service = AutomationService(config, self.logger)
        self._shutdown_event = threading.Event()
        self._running_tasks: Dict[str, subprocess.Popen] = {}
        self._task_results: Dict[str, Dict[str, Any]] = {}

        # Setup signal handlers for graceful shutdown
        self._setup_signal_handlers()

    def _setup_signal_handlers(self) -> None:
        """Setup signal handlers for graceful shutdown."""

        def signal_handler(signum: int, frame: Any) -> None:
            self.logger.info(f"Received signal {signum}, initiating shutdown...")
            self.shutdown()

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

    def validate_configuration(self) -> bool:
        """
        Validate the agent configuration.

        Returns:
            True if configuration is valid

        Raises:
            ValidationError: If configuration is invalid
        """
        try:
            # Validate basic configuration
            if not self.config.tasks:
                raise ValidationError(
                    "No tasks configured",
                    field_name="tasks",
                    field_value=self.config.tasks,
                )

            # Validate each task
            for task in self.config.tasks:
                self._validate_task(task)

            # Validate parallel execution settings
            if self.config.parallel_execution and self.config.max_workers <= 0:
                raise ValidationError(
                    "Max workers must be positive when parallel execution is enabled",
                    field_name="max_workers",
                    field_value=self.config.max_workers,
                )

            self.logger.info("Configuration validation successful")
            return True

        except ValidationError:
            raise
        except Exception as e:
            raise ValidationError(
                f"Configuration validation failed: {e}",
                details={"config": self.config.dict()},
            ) from e

    def _validate_task(self, task: TaskConfig) -> None:
        """
        Validate a single task configuration.

        Args:
            task: Task configuration to validate

        Raises:
            ValidationError: If task configuration is invalid
        """
        if not task.name:
            raise ValidationError(
                "Task name cannot be empty",
                field_name="name",
                field_value=task.name,
            )

        if not task.command:
            raise ValidationError(
                f"Task '{task.name}' has empty command",
                field_name="command",
                field_value=task.command,
            )

        # Validate working directory if specified
        if task.working_directory:
            work_dir = Path(task.working_directory)
            if not work_dir.exists():
                raise ValidationError(
                    f"Working directory does not exist for task '{task.name}': {work_dir}",
                    field_name="working_directory",
                    field_value=task.working_directory,
                )

    def run(self) -> Dict[str, Any]:
        """
        Run all enabled tasks according to configuration.

        Returns:
            Dictionary containing execution results

        Raises:
            ExecutionError: If task execution fails
        """
        try:
            self.logger.info("Starting automation agent...")

            # Validate configuration before execution
            self.validate_configuration()

            # Get enabled tasks
            enabled_tasks = self.config.get_enabled_tasks()

            if not enabled_tasks:
                self.logger.warning("No enabled tasks found")
                return {
                    "status": "success",
                    "message": "No tasks to execute",
                    "results": {},
                }

            self.logger.info(f"Found {len(enabled_tasks)} enabled tasks")

            # Execute tasks
            if self.config.parallel_execution:
                results = self._run_tasks_parallel(enabled_tasks)
            else:
                results = self._run_tasks_sequential(enabled_tasks)

            # Generate summary
            summary = self._generate_execution_summary(results)

            self.logger.info(f"Task execution completed. Summary: {summary}")

            return {
                "status": "success",
                "summary": summary,
                "results": results,
                "timestamp": time.time(),
            }

        except Exception as e:
            self.logger.error(f"Error running automation agent: {e}")
            raise ExecutionError(
                f"Automation agent execution failed: {e}",
                details={"config": self.config.dict()},
            ) from e

    def _run_tasks_sequential(
        self, tasks: List[TaskConfig]
    ) -> Dict[str, Dict[str, Any]]:
        """
        Run tasks sequentially.

        Args:
            tasks: List of tasks to execute

        Returns:
            Dictionary of task results
        """
        self.logger.info("Executing tasks sequentially...")
        results = {}

        for task in tasks:
            if self._shutdown_event.is_set():
                self.logger.info("Shutdown requested, stopping task execution")
                break

            self.logger.info(f"Executing task: {task.name}")
            result = self.automation_service.execute_task(task)
            results[task.name] = result

            # Log task result
            if result["success"]:
                self.logger.info(f"Task '{task.name}' completed successfully")
            else:
                self.logger.error(
                    f"Task '{task.name}' failed: {result.get('error', 'Unknown error')}"
                )

        return results

    def _run_tasks_parallel(self, tasks: List[TaskConfig]) -> Dict[str, Dict[str, Any]]:
        """
        Run tasks in parallel.

        Args:
            tasks: List of tasks to execute

        Returns:
            Dictionary of task results
        """
        self.logger.info(
            f"Executing tasks in parallel with {self.config.max_workers} workers..."
        )
        results = {}

        with ThreadPoolExecutor(max_workers=self.config.max_workers) as executor:
            # Submit all tasks
            future_to_task = {
                executor.submit(self.automation_service.execute_task, task): task
                for task in tasks
            }

            # Collect results
            for future in as_completed(future_to_task):
                task = future_to_task[future]

                if self._shutdown_event.is_set():
                    self.logger.info("Shutdown requested, cancelling remaining tasks")
                    # Cancel remaining futures
                    for f in future_to_task:
                        if not f.done():
                            f.cancel()
                    break

                try:
                    result = future.result()
                    results[task.name] = result

                    # Log task result
                    if result["success"]:
                        self.logger.info(f"Task '{task.name}' completed successfully")
                    else:
                        self.logger.error(
                            f"Task '{task.name}' failed: {result.get('error', 'Unknown error')}"
                        )

                except Exception as e:
                    self.logger.error(f"Task '{task.name}' raised an exception: {e}")
                    results[task.name] = {
                        "success": False,
                        "error": str(e),
                        "exception_type": type(e).__name__,
                    }

        return results

    def _generate_execution_summary(
        self, results: Dict[str, Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Generate execution summary from task results.

        Args:
            results: Dictionary of task results

        Returns:
            Execution summary
        """
        total_tasks = len(results)
        successful_tasks = sum(
            1 for result in results.values() if result.get("success", False)
        )
        failed_tasks = total_tasks - successful_tasks

        summary = {
            "total_tasks": total_tasks,
            "successful_tasks": successful_tasks,
            "failed_tasks": failed_tasks,
            "success_rate": (
                (successful_tasks / total_tasks * 100) if total_tasks > 0 else 0
            ),
        }

        if failed_tasks > 0:
            failed_task_names = [
                name
                for name, result in results.items()
                if not result.get("success", False)
            ]
            summary["failed_task_names"] = failed_task_names

        return summary

    def run_single_task(self, task_name: str) -> Dict[str, Any]:
        """
        Run a single task by name.

        Args:
            task_name: Name of the task to run

        Returns:
            Task execution result

        Raises:
            ExecutionError: If task is not found or execution fails
        """
        task = self.config.get_task_by_name(task_name)

        if task is None:
            raise ExecutionError(
                f"Task not found: {task_name}",
                task_name=task_name,
            )

        if not task.enabled:
            raise ExecutionError(
                f"Task is disabled: {task_name}",
                task_name=task_name,
            )

        self.logger.info(f"Executing single task: {task_name}")
        result = self.automation_service.execute_task(task)

        if result["success"]:
            self.logger.info(f"Task '{task_name}' completed successfully")
        else:
            self.logger.error(
                f"Task '{task_name}' failed: {result.get('error', 'Unknown error')}"
            )

        return result

    def get_status(self) -> Dict[str, Any]:
        """
        Get current agent status.

        Returns:
            Status information
        """
        return {
            "agent_version": "1.0.0",
            "environment": self.config.environment,
            "total_tasks": len(self.config.tasks),
            "enabled_tasks": len(self.config.get_enabled_tasks()),
            "parallel_execution": self.config.parallel_execution,
            "max_workers": self.config.max_workers,
            "running": not self._shutdown_event.is_set(),
        }

    def health_check(self) -> Dict[str, Any]:
        """
        Perform health check.

        Returns:
            Health check results
        """
        health_status = {
            "status": "healthy",
            "timestamp": time.time(),
            "checks": {},
        }

        try:
            # Check configuration
            self.validate_configuration()
            health_status["checks"]["configuration"] = "ok"
        except Exception as e:
            health_status["checks"]["configuration"] = f"error: {e}"
            health_status["status"] = "unhealthy"

        # Check if agent is running
        if self._shutdown_event.is_set():
            health_status["checks"]["agent_running"] = "shutdown"
            health_status["status"] = "shutdown"
        else:
            health_status["checks"]["agent_running"] = "ok"

        return health_status

    def shutdown(self) -> None:
        """Gracefully shutdown the agent."""
        self.logger.info("Shutting down automation agent...")
        self._shutdown_event.set()

        # Terminate any running tasks
        for task_name, process in list(self._running_tasks.items()):
            try:
                self.logger.info(f"Terminating task: {task_name}")
                process.terminate()
                process.wait(timeout=5)  # Wait up to 5 seconds
            except subprocess.TimeoutExpired:
                self.logger.warning(f"Force killing task: {task_name}")
                process.kill()
            except Exception as e:
                self.logger.error(f"Error terminating task {task_name}: {e}")
            finally:
                self._running_tasks.pop(task_name, None)

        self.logger.info("Automation agent shutdown complete")

    def __enter__(self) -> "AutomationAgent":
        """Context manager entry."""
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Context manager exit."""
        self.shutdown()
