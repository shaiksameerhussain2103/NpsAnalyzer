"""
Java source validation utilities for automation script agent.
"""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from automation_script_agent.core.exceptions import AutomationAgentError


@dataclass
class JavaMethod:
    """Represents a Java method with its signature."""

    name: str
    parameter_count: int
    return_type: str
    is_public: bool
    is_static: bool


@dataclass
class JavaClass:
    """Represents a Java class with its methods."""

    name: str
    package: str
    methods: List[JavaMethod]
    file_path: str


@dataclass
class ValidationResult:
    """Result of CSV validation against Java sources."""

    is_valid: bool
    missing_classes: List[str]
    missing_methods: List[str]
    parameter_mismatches: List[str]
    warnings: List[str]
    discovered_methods: int


class JavaSourceValidator:
    """Validates CSV automation scripts against Java source code."""

    def __init__(self, auto_src_path: str):
        """
        Initialize validator with auto_src directory path.

        Args:
            auto_src_path: Path to the auto_src directory containing Java files
        """
        self.auto_src_path = Path(auto_src_path)
        self.classes: Dict[str, JavaClass] = {}
        self._load_java_classes()

    def _load_java_classes(self) -> None:
        """Load and parse all Java classes from auto_src directory."""
        if not self.auto_src_path.exists():
            raise AutomationAgentError(
                f"auto_src path does not exist: {self.auto_src_path}"
            )

        if not self.auto_src_path.is_dir():
            raise AutomationAgentError(
                f"auto_src path is not a directory: {self.auto_src_path}"
            )

        # Find all Java files
        java_files = list(self.auto_src_path.rglob("*.java"))

        for java_file in java_files:
            try:
                java_class = self._parse_java_file(java_file)
                if java_class:
                    class_key = f"{java_class.package}.{java_class.name}"
                    self.classes[class_key] = java_class
            except Exception as e:
                # Log warning but continue processing other files
                print(f"Warning: Could not parse {java_file}: {e}")

    def _parse_java_file(self, java_file: Path) -> Optional[JavaClass]:
        """
        Parse a Java file to extract class and method information.

        Args:
            java_file: Path to the Java file

        Returns:
            JavaClass object or None if parsing fails
        """
        try:
            with open(java_file, "r", encoding="utf-8") as f:
                content = f.read()
        except UnicodeDecodeError:
            # Try with different encoding
            with open(java_file, "r", encoding="latin-1") as f:
                content = f.read()

        # Extract package name
        package_match = re.search(r"package\s+([\w\.]+)\s*;", content)
        package = package_match.group(1) if package_match else ""

        # Extract class name
        class_match = re.search(r"(?:public\s+)?(?:final\s+)?class\s+(\w+)", content)
        if not class_match:
            return None

        class_name = class_match.group(1)

        # Extract methods
        methods = self._extract_methods(content)

        return JavaClass(
            name=class_name, package=package, methods=methods, file_path=str(java_file)
        )

    def _extract_methods(self, content: str) -> List[JavaMethod]:
        """
        Extract method signatures from Java class content.

        Args:
            content: Java file content

        Returns:
            List of JavaMethod objects
        """
        methods = []

        # Pattern to match method signatures
        # This is a simplified pattern - a full Java parser would be more accurate
        method_pattern = r"(public|private|protected)?\s*(static)?\s*(\w+(?:\[\])?)\s+(\w+)\s*\(([^)]*)\)"

        for match in re.finditer(method_pattern, content):
            visibility = match.group(1) or "package"
            is_static = bool(match.group(2))
            return_type = match.group(3)
            method_name = match.group(4)
            params = match.group(5).strip()

            # Skip constructors and common non-automation methods
            if method_name == return_type or method_name in [
                "main",
                "toString",
                "equals",
                "hashCode",
            ]:
                continue

            # Count parameters
            if not params:
                param_count = 0
            else:
                # Simple parameter counting - split by comma and filter empty strings
                param_count = len([p for p in params.split(",") if p.strip()])

            methods.append(
                JavaMethod(
                    name=method_name,
                    parameter_count=param_count,
                    return_type=return_type,
                    is_public=(visibility == "public"),
                    is_static=is_static,
                )
            )

        return methods

    def validate_csv_script(self, csv_content: str) -> ValidationResult:
        """
        Validate a CSV automation script against Java sources.

        Args:
            csv_content: CSV script content to validate

        Returns:
            ValidationResult with validation details
        """
        missing_classes = []
        missing_methods = []
        parameter_mismatches = []
        warnings = []

        lines = csv_content.strip().split("\n")

        for line_num, line in enumerate(lines, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            # Parse CSV line
            try:
                parts = self._parse_csv_line(line)
                if len(parts) < 5:
                    warnings.append(f"Line {line_num}: Invalid CSV format")
                    continue

                entry_type = parts[0]
                package_path = parts[1]
                class_name = parts[2]
                method_name = parts[3]
                param_count_str = parts[4]

                # Skip comments and headers
                if entry_type.upper() in ["C", "H"]:
                    continue

                if entry_type.upper() != "R":
                    warnings.append(
                        f"Line {line_num}: Unknown entry type '{entry_type}'"
                    )
                    continue

                try:
                    expected_param_count = int(param_count_str)
                except ValueError:
                    warnings.append(
                        f"Line {line_num}: Invalid parameter count '{param_count_str}'"
                    )
                    continue

                # Validate class exists
                full_class_name = f"{package_path}.{class_name}"
                if full_class_name not in self.classes:
                    missing_classes.append(
                        f"Line {line_num}: Class '{full_class_name}' not found"
                    )
                    continue

                java_class = self.classes[full_class_name]

                # Validate method exists
                matching_methods = [
                    m for m in java_class.methods if m.name == method_name
                ]
                if not matching_methods:
                    missing_methods.append(
                        f"Line {line_num}: Method '{method_name}' not found in class '{full_class_name}'"
                    )
                    continue

                # Validate parameter count
                param_count_matches = [
                    m
                    for m in matching_methods
                    if m.parameter_count == expected_param_count
                ]
                if not param_count_matches:
                    available_counts = [
                        str(m.parameter_count) for m in matching_methods
                    ]
                    parameter_mismatches.append(
                        f"Line {line_num}: Method '{method_name}' parameter count mismatch. "
                        f"Expected: {expected_param_count}, Available: {', '.join(available_counts)}"
                    )

            except Exception as e:
                warnings.append(f"Line {line_num}: Error parsing line - {e}")

        is_valid = (
            not missing_classes and not missing_methods and not parameter_mismatches
        )

        return ValidationResult(
            is_valid=is_valid,
            missing_classes=missing_classes,
            missing_methods=missing_methods,
            parameter_mismatches=parameter_mismatches,
            warnings=warnings,
            discovered_methods=sum(len(cls.methods) for cls in self.classes.values()),
        )

    def _parse_csv_line(self, line: str) -> List[str]:
        """
        Parse a CSV line handling quoted fields.

        Args:
            line: CSV line to parse

        Returns:
            List of field values
        """
        # Simple CSV parser - handles quoted fields
        parts = []
        current_part = ""
        in_quotes = False

        i = 0
        while i < len(line):
            char = line[i]

            if char == '"' and (i == 0 or line[i - 1] == ","):
                in_quotes = True
            elif (
                char == '"' and in_quotes and (i == len(line) - 1 or line[i + 1] == ",")
            ):
                in_quotes = False
            elif char == "," and not in_quotes:
                parts.append(current_part.strip('"'))
                current_part = ""
                i += 1
                continue
            else:
                current_part += char

            i += 1

        if current_part:
            parts.append(current_part.strip('"'))

        return parts

    def get_available_methods(
        self, package_filter: Optional[str] = None
    ) -> Dict[str, List[str]]:
        """
        Get all available methods, optionally filtered by package.

        Args:
            package_filter: Optional package filter

        Returns:
            Dictionary mapping class names to method names
        """
        result = {}

        for class_key, java_class in self.classes.items():
            if package_filter and not java_class.package.startswith(package_filter):
                continue

            method_names = [
                f"{m.name}({m.parameter_count})"
                for m in java_class.methods
                if m.is_public
            ]
            if method_names:
                result[class_key] = method_names

        return result

    def is_valid_path(self) -> bool:
        """
        Check if the auto_src path is valid and contains Java files.

        Returns:
            True if path is valid and contains Java files
        """
        return (
            self.auto_src_path.exists()
            and self.auto_src_path.is_dir()
            and len(self.classes) > 0
        )

    def get_status(self) -> Dict[str, Any]:
        """
        Get status information about the Java source validation.

        Returns:
            Dictionary with status information
        """
        return {
            "path": str(self.auto_src_path),
            "exists": self.auto_src_path.exists(),
            "is_directory": self.auto_src_path.is_dir(),
            "classes_found": len(self.classes),
            "total_methods": sum(len(cls.methods) for cls in self.classes.values()),
            "packages": list(set(cls.package for cls in self.classes.values())),
            "is_valid": self.is_valid_path(),
        }
