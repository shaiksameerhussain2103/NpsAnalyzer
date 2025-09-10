"""
Automation service for executing tasks.
"""

import os
import time
import uuid
from logging import Logger
from pathlib import Path
from typing import Any, Dict, List, Optional

from automation_script_agent.core.config import Config, TaskConfig
from automation_script_agent.core.exceptions import ExecutionError
from automation_script_agent.utils.helpers import format_duration, run_command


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

    def generate_automation_script(
        self,
        input_text: str,
        output_format: str = "csv",
        validate_java: bool = False,
        auto_src_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Generate automation script from natural language description.

        Args:
            input_text: Natural language description
            output_format: Output format (csv or text)
            validate_java: Whether to validate against Java methods
            auto_src_path: Path to auto_src directory for validation

        Returns:
            Dictionary containing generation results
        """
        try:
            self.logger.info(f"Generating automation script for: {input_text[:100]}...")

            # Initialize vector database if needed
            vector_db = self._get_vector_database()

            # Perform semantic search to find similar examples
            similar_examples = (
                vector_db.search_similar(input_text, top_k=5) if vector_db else []
            )

            # Generate script using AI/ML model or rule-based approach
            if similar_examples:
                # Use semantic similarity approach
                script = self._generate_from_examples(
                    input_text, similar_examples, output_format
                )
            else:
                # Use rule-based approach for basic automation patterns
                script = self._generate_rule_based(input_text, output_format)

            # Validate against Java source if requested
            validation_result = None
            if validate_java:
                if auto_src_path:
                    validation_result = self._validate_against_java_source(
                        script, auto_src_path
                    )
                else:
                    self.logger.warning(
                        "Java validation requested but no auto_src_path configured"
                    )
                    validation_result = {
                        "is_valid": False,
                        "missing_classes": [],
                        "missing_methods": [],
                        "parameter_mismatches": [],
                        "warnings": [
                            "Java validation requested but no auto_src_path configured. Please configure auto_src_path in settings."
                        ],
                        "discovered_methods": 0,
                        "valid_methods": 0,
                        "invalid_methods": 0,
                    }

            return {
                "success": True,
                "script": script,
                "input_text": input_text,
                "output_format": output_format,
                "validation": validation_result,
                "similar_examples_found": len(similar_examples),
                "generation_method": "semantic" if similar_examples else "rule-based",
            }

        except Exception as e:
            self.logger.error(f"Error generating automation script: {e}")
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
            output_format: Format of the output
            test_mode: If True, validate but don't save to database

        Returns:
            Dictionary containing training results
        """
        try:
            self.logger.info(f"Training with example: {input_text[:100]}...")

            # Validate the example
            validation_errors = self._validate_training_example(
                input_text, expected_output, output_format
            )

            if validation_errors and not test_mode:
                return {
                    "success": False,
                    "error": f"Training example validation failed: {validation_errors}",
                    "training_id": None,
                }

            if test_mode:
                # Just validate without saving
                return {
                    "success": True,
                    "message": "Training example validated successfully",
                    "validation_errors": validation_errors,
                    "training_id": None,
                }

            # Save to vector database
            vector_db = self._get_vector_database()
            if vector_db:
                training_id = str(uuid.uuid4())
                vector_db.add_training_example(
                    training_id=training_id,
                    input_text=input_text,
                    expected_output=expected_output,
                    output_format=output_format,
                )

                return {
                    "success": True,
                    "training_id": training_id,
                    "message": "Training example added successfully",
                    "db_size": vector_db.get_collection_size(),
                }
            else:
                return {
                    "success": False,
                    "error": "Vector database not available",
                    "training_id": None,
                }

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

            # Create vector database instance
            vector_db = self._create_vector_database(force=force)

            if vector_db:
                return {
                    "success": True,
                    "db_path": vector_db.get_db_path(),
                    "collections": vector_db.get_collection_count(),
                    "status": "Ready",
                    "message": "Vector database initialized successfully",
                }
            else:
                return {
                    "success": False,
                    "error": "Failed to initialize vector database",
                    "db_path": None,
                }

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

            vector_db = self._get_vector_database()
            if not vector_db:
                return {
                    "success": False,
                    "error": "Vector database not available",
                    "loaded_count": 0,
                }

            loaded_count = 0
            skipped_count = 0
            validation_errors = []
            start_time = time.time()

            # Process in batches
            for i in range(0, len(training_data), batch_size):
                batch = training_data[i : i + batch_size]

                for example in batch:
                    try:
                        # Validate example format
                        if validate:
                            errors = self._validate_training_example(
                                example.get("input", ""),
                                example.get("output", ""),
                                example.get("format", "csv"),
                            )
                            if errors:
                                validation_errors.append(errors)
                                if (
                                    len(validation_errors) > 10
                                ):  # Limit validation errors
                                    continue

                        # Load into vector database
                        training_id = example.get("id", str(uuid.uuid4()))
                        vector_db.add_training_example(
                            training_id=training_id,
                            input_text=example.get("input", ""),
                            expected_output=example.get("output", ""),
                            output_format=example.get("format", "csv"),
                        )
                        loaded_count += 1

                    except Exception as e:
                        self.logger.warning(f"Skipping invalid training example: {e}")
                        skipped_count += 1

            processing_time = time.time() - start_time

            return {
                "success": True,
                "loaded_count": loaded_count,
                "skipped_count": skipped_count,
                "total_count": vector_db.get_collection_size(),
                "processing_time": format_duration(processing_time),
                "validation_errors": validation_errors[:10],  # Return first 10 errors
            }

        except Exception as e:
            self.logger.error(f"Error loading training data: {e}")
            return {"success": False, "error": str(e), "loaded_count": 0}

    def _get_vector_database(self):
        """Get or create vector database instance."""
        # This would typically initialize ChromaDB or similar vector database
        # For now, return a mock implementation
        try:
            from automation_script_agent.utils.vector_db import VectorDatabase

            return VectorDatabase()
        except ImportError:
            self.logger.warning(
                "Vector database not available - ChromaDB not installed"
            )
            return None

    def _create_vector_database(self, force: bool = False):
        """Create and initialize vector database."""
        try:
            from automation_script_agent.utils.vector_db import VectorDatabase

            return VectorDatabase.initialize(force=force)
        except ImportError:
            self.logger.warning(
                "Vector database not available - ChromaDB not installed"
            )
            return None

    def _generate_from_examples(
        self, input_text: str, examples: List[Dict], output_format: str
    ) -> str:
        """Generate script using semantic similarity with existing examples."""
        # Use the most similar example as a template
        if examples:
            best_example = examples[0]  # Assuming examples are sorted by similarity
            # For now, return the best example's output
            # In a real implementation, this would adapt the example to the input
            return best_example.get("output", "")
        return self._generate_rule_based(input_text, output_format)

    def _generate_rule_based(self, input_text: str, output_format: str) -> str:
        """Generate script using rule-based approach for basic automation patterns."""
        # Simple rule-based generation for common patterns
        lower_text = input_text.lower()

        if output_format == "csv":
            # Generate CSV format automation script
            if "login" in lower_text:
                return (
                    '"R","ui","Button","click","1","#loginButton"\n'
                    '"R","ui","TextBox","setText","1","#username","admin"\n'
                    '"R","ui","TextBox","setText","1","#password","password123"\n'
                    '"R","ui","Button","click","1","#submitButton"'
                )
            elif "click" in lower_text and "button" in lower_text:
                return '"R","ui","Button","click","1","#submitButton"'
            elif "navigate" in lower_text or "open" in lower_text:
                return '"R","browser","Browser","navigate","1","https://example.com"'
            else:
                return '"R","ui","Button","click","1","#actionButton"'
        else:
            # Generate text format
            if "login" in lower_text:
                return "Click login button\nEnter username: admin\nEnter password: password123\nClick submit button"
            elif "click" in lower_text and "button" in lower_text:
                return "Click button"
            elif "navigate" in lower_text or "open" in lower_text:
                return "Navigate to website"
            else:
                return "Perform automation action"

    def _validate_against_java_source(
        self, script: str, auto_src_path: str
    ) -> Dict[str, Any]:
        """Validate generated script against Java source methods."""
        try:
            from automation_script_agent.utils.java_validator import JavaSourceValidator

            validator = JavaSourceValidator(auto_src_path)
            result = validator.validate_csv_script(script)

            # Convert ValidationResult dataclass to dict
            return {
                "is_valid": result.is_valid,
                "missing_classes": result.missing_classes,
                "missing_methods": result.missing_methods,
                "parameter_mismatches": result.parameter_mismatches,
                "warnings": result.warnings,
                "discovered_methods": result.discovered_methods,
                "valid_methods": result.discovered_methods
                - len(result.missing_methods),
                "invalid_methods": len(result.missing_methods),
            }
        except (ImportError, Exception) as e:
            self.logger.warning(f"Java validator not available or failed: {e}")
            # Return basic validation result without mock validator
            return {
                "is_valid": False,
                "missing_classes": [],
                "missing_methods": [],
                "parameter_mismatches": [],
                "warnings": ["Java validator not available - validation skipped"],
                "discovered_methods": 0,
                "valid_methods": 0,
                "invalid_methods": 0,
            }

    def _validate_training_example(
        self, input_text: str, expected_output: str, output_format: str
    ) -> List[str]:
        """Validate a training example for correctness."""
        errors = []

        if not input_text.strip():
            errors.append("Input text cannot be empty")

        if not expected_output.strip():
            errors.append("Expected output cannot be empty")

        if output_format == "csv":
            # Basic CSV validation
            lines = expected_output.strip().split("\n")
            for i, line in enumerate(lines):
                if line.count('"') % 2 != 0:
                    errors.append(f"Line {i+1}: Unmatched quotes in CSV")

        return errors

    def check_vector_database_health(self) -> Dict[str, Any]:
        """
        Check vector database health status.

        Returns:
            Dictionary containing health check results
        """
        try:
            vector_db = self._get_vector_database()

            if not vector_db:
                return {
                    "success": False,
                    "error": "Vector database not available (ChromaDB not installed)",
                }

            # Test basic operations
            collection_size = vector_db.get_collection_size()
            collection_count = vector_db.get_collection_count()

            return {
                "success": True,
                "message": "Vector database is healthy",
                "collection_size": collection_size,
                "collection_count": collection_count,
                "database_path": vector_db.get_db_path(),
            }

        except Exception as e:
            self.logger.error(f"Vector database health check failed: {e}")
            return {"success": False, "error": str(e)}
