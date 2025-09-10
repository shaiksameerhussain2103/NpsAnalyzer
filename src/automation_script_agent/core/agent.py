"""
Main automation agent implementation.
"""

import signal
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List

from automation_script_agent.core.config import Config, TaskConfig
from automation_script_agent.core.exceptions import ExecutionError, ValidationError
from automation_script_agent.services.automation import AutomationService
from automation_script_agent.utils.logging import setup_logging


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

    def health_check(self, check_vector_db: bool = False) -> Dict[str, Any]:
        """
        Perform health check.

        Args:
            check_vector_db: Whether to include vector database health check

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

        # Check vector database if requested
        if check_vector_db:
            try:
                result = self.automation_service.check_vector_database_health()
                if result["success"]:
                    health_status["checks"]["vector_database"] = "ok"
                else:
                    health_status["checks"][
                        "vector_database"
                    ] = f"error: {result.get('error', 'Unknown error')}"
                    if health_status["status"] == "healthy":
                        health_status["status"] = "unhealthy"
            except Exception as e:
                health_status["checks"]["vector_database"] = f"error: {e}"
                if health_status["status"] == "healthy":
                    health_status["status"] = "unhealthy"

        return health_status

    def convert_to_script(
        self, input_text: str, validate_java: bool = False, output_format: str = "csv"
    ) -> Dict[str, Any]:
        """
        Convert natural language description to automation script.

        Args:
            input_text: Natural language description
            validate_java: Whether to validate against Java methods
            output_format: Output format (csv or text)

        Returns:
            Dictionary containing conversion results
        """
        try:
            self.logger.info(f"Converting input to script: {input_text[:100]}...")

            # Use the automation service to generate the script
            result = self.automation_service.generate_automation_script(
                input_text=input_text,
                output_format=output_format,
                validate_java=validate_java,
                auto_src_path=getattr(self.config, "auto_src_path", None),
            )

            return result

        except Exception as e:
            self.logger.error(f"Error converting to script: {e}")
            return {"success": False, "error": str(e), "script": None}

    def train_with_example(
        self,
        input_text: str,
        expected_output: str,
        output_format: str = "csv",
        test_mode: bool = False,
    ) -> Dict[str, Any]:
        """
        Train the agent with an example input/output pair.

        Args:
            input_text: Natural language input
            expected_output: Expected automation script output
            output_format: Format of the output (csv or text)
            test_mode: If True, validate but don't save to database

        Returns:
            Dictionary containing training results
        """
        try:
            self.logger.info(f"Training with example: {input_text[:100]}...")

            # Use the automation service to handle training
            result = self.automation_service.train_with_example(
                input_text=input_text,
                expected_output=expected_output,
                output_format=output_format,
                test_mode=test_mode,
            )

            return result

        except Exception as e:
            self.logger.error(f"Error training with example: {e}")
            return {"success": False, "error": str(e), "training_id": None}

    def initialize_vector_database(self, force: bool = False) -> Dict[str, Any]:
        """
        Initialize the vector database for semantic search and training.

        Args:
            force: Force reinitialize if database already exists

        Returns:
            Dictionary containing initialization results
        """
        try:
            self.logger.info("Initializing vector database...")

            # Use the automation service to initialize the vector DB
            result = self.automation_service.initialize_vector_database(force=force)

            return result

        except Exception as e:
            self.logger.error(f"Error initializing vector database: {e}")
            return {"success": False, "error": str(e), "db_path": None}

    def load_training_data(
        self,
        training_data: List[Dict[str, Any]],
        batch_size: int = 10,
        validate: bool = False,
    ) -> Dict[str, Any]:
        """
        Load training data from a list of examples into the vector database.

        Args:
            training_data: List of training examples
            batch_size: Number of examples to process at once
            validate: Whether to validate examples before loading

        Returns:
            Dictionary containing loading results
        """
        try:
            self.logger.info(f"Loading {len(training_data)} training examples...")

            # Use the automation service to load training data
            result = self.automation_service.load_training_data(
                training_data=training_data, batch_size=batch_size, validate=validate
            )

            return result

        except Exception as e:
            self.logger.error(f"Error loading training data: {e}")
            return {"success": False, "error": str(e), "loaded_count": 0}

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
