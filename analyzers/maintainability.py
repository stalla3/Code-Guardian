"""Code maintainability analyzer."""

import ast
import re
from typing import List, Set
from models.analysis import (
    CodeIssue,
    IssueSeverity,
    IssueCategory,
    ModuleMetrics,
    FunctionMetrics,
)
from analyzers.base import BaseAnalyzer
from utils.logger import get_logger

logger = get_logger(__name__)


class MaintainabilityAnalyzer(BaseAnalyzer):
    """Analyzer for code maintainability issues."""

    # Thresholds
    MIN_FUNCTION_LENGTH_FOR_DOCSTRING = 10
    MIN_CLASS_LENGTH_FOR_DOCSTRING = 20

    def get_name(self) -> str:
        """Get analyzer name."""
        return "maintainability"

    def analyze(
        self, file_path: str, source_code: str, module_metrics: ModuleMetrics
    ) -> List[CodeIssue]:
        """
        Analyze code for maintainability issues.

        Args:
            file_path: Path to source file
            source_code: Source code content
            module_metrics: Module metrics

        Returns:
            List of maintainability issues
        """
        issues: List[CodeIssue] = []

        # Analyze functions
        for func_metrics in module_metrics.functions:
            issues.extend(self._analyze_function(file_path, func_metrics, source_code))

        # Analyze classes
        for class_metrics in module_metrics.classes:
            issues.extend(self._analyze_class(file_path, class_metrics))

        # Analyze module-level issues
        issues.extend(self._analyze_module(file_path, source_code, module_metrics))

        return issues

    def _analyze_function(
        self, file_path: str, func_metrics: FunctionMetrics, source_code: str
    ) -> List[CodeIssue]:
        """
        Analyze a function for maintainability issues.

        Args:
            file_path: File path
            func_metrics: Function metrics
            source_code: Source code

        Returns:
            List of issues
        """
        issues: List[CodeIssue] = []

        # Missing docstring
        if (
            not func_metrics.docstring_present
            and func_metrics.line_count >= self.MIN_FUNCTION_LENGTH_FOR_DOCSTRING
        ):
            issues.append(
                CodeIssue(
                    id=f"maintainability-no-docstring-{func_metrics.name}",
                    category=IssueCategory.MAINTAINABILITY,
                    severity=IssueSeverity.LOW,
                    title=f"Missing Docstring: {func_metrics.name}",
                    description=(
                        f"Function '{func_metrics.name}' does not have a docstring. "
                        f"Documentation helps maintainability and code understanding."
                    ),
                    file_path=file_path,
                    line_number=func_metrics.line_number,
                    function_name=func_metrics.name,
                )
            )

        # Missing type hints
        if not func_metrics.has_type_hints and func_metrics.line_count >= 5:
            issues.append(
                CodeIssue(
                    id=f"maintainability-no-type-hints-{func_metrics.name}",
                    category=IssueCategory.MAINTAINABILITY,
                    severity=IssueSeverity.LOW,
                    title=f"Missing Type Hints: {func_metrics.name}",
                    description=(
                        f"Function '{func_metrics.name}' does not have type hints. "
                        f"Type hints improve code readability and enable better tooling support."
                    ),
                    file_path=file_path,
                    line_number=func_metrics.line_number,
                    function_name=func_metrics.name,
                )
            )

        # Magic numbers (simplified detection)
        if self._has_magic_numbers(source_code, func_metrics.line_number):
            issues.append(
                CodeIssue(
                    id=f"maintainability-magic-numbers-{func_metrics.name}",
                    category=IssueCategory.MAINTAINABILITY,
                    severity=IssueSeverity.LOW,
                    title=f"Potential Magic Numbers: {func_metrics.name}",
                    description=(
                        f"Function '{func_metrics.name}' may contain magic numbers. "
                        f"Consider using named constants for better maintainability."
                    ),
                    file_path=file_path,
                    line_number=func_metrics.line_number,
                    function_name=func_metrics.name,
                )
            )

        return issues

    def _analyze_class(
        self, file_path: str, class_metrics: "ClassMetrics"
    ) -> List[CodeIssue]:
        """
        Analyze a class for maintainability issues.

        Args:
            file_path: File path
            class_metrics: Class metrics

        Returns:
            List of issues
        """
        issues: List[CodeIssue] = []

        # Missing docstring
        if (
            not class_metrics.docstring_present
            and class_metrics.line_count >= self.MIN_CLASS_LENGTH_FOR_DOCSTRING
        ):
            issues.append(
                CodeIssue(
                    id=f"maintainability-no-docstring-class-{class_metrics.name}",
                    category=IssueCategory.MAINTAINABILITY,
                    severity=IssueSeverity.LOW,
                    title=f"Missing Class Docstring: {class_metrics.name}",
                    description=(
                        f"Class '{class_metrics.name}' does not have a docstring. "
                        f"Class documentation is important for understanding purpose and usage."
                    ),
                    file_path=file_path,
                    line_number=class_metrics.line_number,
                    class_name=class_metrics.name,
                )
            )

        return issues

    def _analyze_module(
        self, file_path: str, source_code: str, module_metrics: ModuleMetrics
    ) -> List[CodeIssue]:
        """
        Analyze module-level maintainability issues.

        Args:
            file_path: File path
            source_code: Source code
            module_metrics: Module metrics

        Returns:
            List of issues
        """
        issues: List[CodeIssue] = []

        # Dead code detection (simplified - looks for unreachable code after return)
        dead_code_lines = self._detect_dead_code(source_code)
        if dead_code_lines:
            issues.append(
                CodeIssue(
                    id=f"maintainability-dead-code-{file_path}",
                    category=IssueCategory.MAINTAINABILITY,
                    severity=IssueSeverity.MEDIUM,
                    title="Potential Dead Code",
                    description=(
                        f"Found {len(dead_code_lines)} lines of potentially unreachable code "
                        f"after return statements. Dead code should be removed."
                    ),
                    file_path=file_path,
                    metrics={"dead_code_lines": dead_code_lines},
                )
            )

        return issues

    def _has_magic_numbers(self, source_code: str, start_line: int) -> bool:
        """
        Simple detection of magic numbers in function.

        Args:
            source_code: Source code
            start_line: Starting line number

        Returns:
            True if magic numbers detected
        """
        lines = source_code.split("\n")
        # Check a window around the function
        start = max(0, start_line - 1)
        end = min(len(lines), start_line + 50)

        for line in lines[start:end]:
            # Look for standalone numbers (not in variable names or strings)
            if re.search(r"\b\d{2,}\b", line):  # Numbers with 2+ digits
                # Exclude common patterns
                if not re.search(r"(version|port|timeout|limit|size|count)", line, re.I):
                    return True
        return False

    def _detect_dead_code(self, source_code: str) -> List[int]:
        """
        Detect dead code after return statements.

        Args:
            source_code: Source code

        Returns:
            List of line numbers with potential dead code
        """
        dead_lines: List[int] = []
        lines = source_code.split("\n")

        in_function = False
        found_return = False

        for i, line in enumerate(lines, 1):
            stripped = line.strip()

            # Detect function definition
            if stripped.startswith("def ") or stripped.startswith("async def "):
                in_function = True
                found_return = False
                continue

            # Detect class definition (reset)
            if stripped.startswith("class "):
                in_function = False
                found_return = False
                continue

            # Detect return statement
            if in_function and "return" in stripped and not stripped.startswith("#"):
                found_return = True
                continue

            # Code after return in same function
            if in_function and found_return and stripped and not stripped.startswith("#"):
                # Check if it's a new function/class (reset)
                if stripped.startswith("def ") or stripped.startswith("class "):
                    in_function = False
                    found_return = False
                else:
                    dead_lines.append(i)

        return dead_lines

