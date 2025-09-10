"""
Unit tests for the automation agent.
"""

import pytest
from unittest.mock import Mock, patch
import time

from automation_script_agent.core.agent import AutomationAgent
from automation_script_agent.core.config import Config, TaskConfig
from automation_script_agent.core.exceptions import ExecutionError, ValidationError


class TestAutomationAgent:
    """Test cases for AutomationAgent class."""

    def test_initialization(self, sample_config):
        """Test agent initialization."""
        with patch('automation_script_agent.utils.logging.setup_logging') as mock_logging:
            mock_logger = Mock()
            mock_logging.return_value = mock_logger
            
            agent = AutomationAgent(sample_config)
            
            assert agent.config == sample_config
            assert agent.logger == mock_logger
            mock_logging.assert_called_once_with(sample_config.logging)

    def test_validate_configuration_success(self, sample_config):
        """Test successful configuration validation."""
        with patch('automation_script_agent.utils.logging.setup_logging'):
            agent = AutomationAgent(sample_config)
            
            # Should not raise any exception
            result = agent.validate_configuration()
            assert result is True

    def test_validate_configuration_no_tasks(self):
        """Test configuration validation with no tasks."""
        config = Config(tasks=[])
        
        with patch('automation_script_agent.utils.logging.setup_logging'):
            agent = AutomationAgent(config)
            
            with pytest.raises(ValidationError) as exc_info:
                agent.validate_configuration()
            
            assert "No tasks configured" in str(exc_info.value)

    def test_validate_configuration_invalid_task(self):
        """Test configuration validation with invalid task."""
        invalid_task = TaskConfig(
            name="",  # Empty name
            command="echo test",
            enabled=True,
        )
        config = Config(tasks=[invalid_task])
        
        with patch('automation_script_agent.utils.logging.setup_logging'):
            agent = AutomationAgent(config)
            
            with pytest.raises(ValidationError) as exc_info:
                agent.validate_configuration()
            
            assert "Task name cannot be empty" in str(exc_info.value)

    def test_get_status(self, sample_config):
        """Test get_status method."""
        with patch('automation_script_agent.utils.logging.setup_logging'):
            agent = AutomationAgent(sample_config)
            
            status = agent.get_status()
            
            assert status["agent_version"] == "1.0.0"
            assert status["environment"] == sample_config.environment
            assert status["total_tasks"] == len(sample_config.tasks)
            assert status["enabled_tasks"] == len(sample_config.get_enabled_tasks())
            assert status["parallel_execution"] == sample_config.parallel_execution
            assert status["max_workers"] == sample_config.max_workers
            assert status["running"] is True

    def test_health_check_healthy(self, sample_config):
        """Test health check when agent is healthy."""
        with patch('automation_script_agent.utils.logging.setup_logging'):
            agent = AutomationAgent(sample_config)
            
            health = agent.health_check()
            
            assert health["status"] == "healthy"
            assert "timestamp" in health
            assert "checks" in health
            assert health["checks"]["configuration"] == "ok"
            assert health["checks"]["agent_running"] == "ok"

    def test_health_check_unhealthy(self):
        """Test health check when agent is unhealthy."""
        config = Config(tasks=[])  # Invalid configuration
        
        with patch('automation_script_agent.utils.logging.setup_logging'):
            agent = AutomationAgent(config)
            
            health = agent.health_check()
            
            assert health["status"] == "unhealthy"
            assert "error" in health["checks"]["configuration"]

    def test_run_single_task_success(self, sample_config):
        """Test running a single task successfully."""
        with patch('automation_script_agent.utils.logging.setup_logging'):
            with patch('automation_script_agent.services.automation.AutomationService') as mock_service:
                mock_service_instance = Mock()
                mock_service.return_value = mock_service_instance
                mock_service_instance.execute_task.return_value = {
                    "success": True,
                    "execution_time": 1.0,
                }
                
                agent = AutomationAgent(sample_config)
                result = agent.run_single_task("test_task")
                
                assert result["success"] is True
                mock_service_instance.execute_task.assert_called_once()

    def test_run_single_task_not_found(self, sample_config):
        """Test running a non-existent task."""
        with patch('automation_script_agent.utils.logging.setup_logging'):
            agent = AutomationAgent(sample_config)
            
            with pytest.raises(ExecutionError) as exc_info:
                agent.run_single_task("non_existent_task")
            
            assert "Task not found" in str(exc_info.value)

    def test_run_single_task_disabled(self, sample_config):
        """Test running a disabled task."""
        with patch('automation_script_agent.utils.logging.setup_logging'):
            agent = AutomationAgent(sample_config)
            
            with pytest.raises(ExecutionError) as exc_info:
                agent.run_single_task("disabled_task")
            
            assert "Task is disabled" in str(exc_info.value)

    def test_run_sequential_execution(self, sample_config):
        """Test running tasks sequentially."""
        sample_config.parallel_execution = False
        
        with patch('automation_script_agent.utils.logging.setup_logging'):
            with patch('automation_script_agent.services.automation.AutomationService') as mock_service:
                mock_service_instance = Mock()
                mock_service.return_value = mock_service_instance
                mock_service_instance.execute_task.return_value = {
                    "success": True,
                    "execution_time": 1.0,
                }
                
                agent = AutomationAgent(sample_config)
                result = agent.run()
                
                assert result["status"] == "success"
                assert "summary" in result
                assert "results" in result
                
                # Should be called for each enabled task
                enabled_tasks = sample_config.get_enabled_tasks()
                assert mock_service_instance.execute_task.call_count == len(enabled_tasks)

    def test_run_parallel_execution(self, sample_config):
        """Test running tasks in parallel."""
        sample_config.parallel_execution = True
        sample_config.max_workers = 2
        
        with patch('automation_script_agent.utils.logging.setup_logging'):
            with patch('automation_script_agent.services.automation.AutomationService') as mock_service:
                mock_service_instance = Mock()
                mock_service.return_value = mock_service_instance
                mock_service_instance.execute_task.return_value = {
                    "success": True,
                    "execution_time": 1.0,
                }
                
                agent = AutomationAgent(sample_config)
                result = agent.run()
                
                assert result["status"] == "success"
                assert "summary" in result
                assert "results" in result
                
                # Should be called for each enabled task
                enabled_tasks = sample_config.get_enabled_tasks()
                assert mock_service_instance.execute_task.call_count == len(enabled_tasks)

    def test_context_manager(self, sample_config):
        """Test agent as context manager."""
        with patch('automation_script_agent.utils.logging.setup_logging'):
            with AutomationAgent(sample_config) as agent:
                assert isinstance(agent, AutomationAgent)
                assert agent.config == sample_config

    def test_shutdown(self, sample_config):
        """Test agent shutdown."""
        with patch('automation_script_agent.utils.logging.setup_logging'):
            agent = AutomationAgent(sample_config)
            
            # Should not raise any exception
            agent.shutdown()
            
            # Agent should be marked as shutdown
            assert agent._shutdown_event.is_set()

    def test_generate_execution_summary(self, sample_config):
        """Test execution summary generation."""
        with patch('automation_script_agent.utils.logging.setup_logging'):
            agent = AutomationAgent(sample_config)
            
            # Mock results
            results = {
                "task1": {"success": True},
                "task2": {"success": False},
                "task3": {"success": True},
            }
            
            summary = agent._generate_execution_summary(results)
            
            assert summary["total_tasks"] == 3
            assert summary["successful_tasks"] == 2
            assert summary["failed_tasks"] == 1
            assert round(summary["success_rate"], 1) == 66.7  # 2/3 * 100
            assert "failed_task_names" in summary
            assert "task2" in summary["failed_task_names"]
