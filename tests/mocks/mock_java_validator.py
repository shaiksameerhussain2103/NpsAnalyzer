"""
Mock Java validator for testing purposes.
"""

from dataclasses import dataclass
from typing import List, Dict, Any
from pathlib import Path


@dataclass
class MockValidationResult:
    """Mock validation result for testing."""
    is_valid: bool
    missing_classes: List[str]
    missing_methods: List[str]
    parameter_mismatches: List[str]
    warnings: List[str]
    discovered_methods: int


class MockJavaSourceValidator:
    """Mock Java source validator for testing without real Java files."""
    
    def __init__(self, auto_src_path: str):
        """Initialize mock validator."""
        self.auto_src_path = Path(auto_src_path)
        self.mock_classes = {
            "ButtonHandler": {
                "clickButton": ["elementId"],
                "doubleClickButton": ["elementId"],
                "isButtonEnabled": ["elementId"]
            },
            "TextInputHandler": {
                "enterText": ["elementId", "text"],
                "clearText": ["elementId"],
                "getText": ["elementId"]
            },
            "ValidationUtilities": {
                "validateElement": ["elementId"],
                "waitForElement": ["elementId", "timeout"],
                "isElementVisible": ["elementId"]
            }
        }
    
    def validate_csv_script(self, script_content: str) -> MockValidationResult:
        """Mock validation of CSV script content."""
        # Simulate basic validation
        lines = script_content.strip().split('\n')
        missing_methods = []
        missing_classes = []
        warnings = []
        
        # Basic mock validation - just check if common patterns exist
        valid_patterns = ["clickButton", "enterText", "validateElement"]
        found_methods = 0
        
        for line in lines:
            if any(pattern in line for pattern in valid_patterns):
                found_methods += 1
            elif line.strip() and not line.startswith('#'):
                # Mock finding missing method
                if "unknownMethod" in line:
                    missing_methods.append("unknownMethod")
        
        # Mock discovered methods count
        discovered_methods = len(self.mock_classes) * 3  # 3 methods per class
        
        return MockValidationResult(
            is_valid=len(missing_methods) == 0,
            missing_classes=missing_classes,
            missing_methods=missing_methods,
            parameter_mismatches=[],
            warnings=warnings + ["Using mock Java validator for testing"],
            discovered_methods=discovered_methods
        )
    
    def is_valid_configuration(self) -> bool:
        """Mock configuration validation."""
        return True
    
    def get_available_methods(self) -> Dict[str, List[str]]:
        """Get mock available methods."""
        return self.mock_classes


def create_mock_validator(auto_src_path: str = "mock_auto_src") -> MockJavaSourceValidator:
    """Create a mock Java validator for testing."""
    return MockJavaSourceValidator(auto_src_path)
