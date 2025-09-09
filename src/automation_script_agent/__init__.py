"""
Automation Script Agent

A production-grade automation script agent for streamlined task execution.
"""

__version__ = "1.0.0"
__author__ = "Your Name"
__email__ = "your.email@example.com"

from automation_script_agent.core.agent import AutomationAgent
from automation_script_agent.core.config import Config
from automation_script_agent.core.exceptions import (
    AutomationAgentError,
    ConfigurationError,
    ExecutionError,
)

__all__ = [
    "AutomationAgent",
    "Config",
    "AutomationAgentError",
    "ConfigurationError",
    "ExecutionError",
]
