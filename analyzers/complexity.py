"""Cyclomatic complexity analyzer."""

import ast
from typing import List, Set
from models.analysis import (
    CodeIssue,
    IssueSeverity,
    IssueCategory,
    ComplexityMetrics,
    FunctionMetrics,
)
from analyzers.base import BaseAnalyzer
from utils.logger import get_logger

logger = get_logger(__name__)


class ComplexityVisitor(ast.NodeVisitor):
    """AST visitor for computing cyclomatic complexity."""

    def __init__(self):
        self.complexity = 1  # Base complexity
        self.max_nesting = 0
        self.current_nesting = 0

    def visit_If(self, node: ast.If) -> None:
        """Visit if statement (adds 1 to complexity)."""
        self.complexity += 1
        self.current_nesting += 1
        self.max_nesting = max(self.max_nesting, self.current_nesting)
        self.generic_visit(node)
        self.current_nesting -= 1

    def visit_For(self, node: ast.For) -> None:
        """Visit for loop (adds 1 to complexity)."""
        self.complexity += 1
        self.current_nesting += 1
        self.max_nesting = max(self.max_nesting, self.current_nesting)
        self.generic_visit(node)
        self.current_nesting -= 1

    def visit_While(self, node: ast.While) -> None:
        """Visit while loop (adds 1 to complexity)."""
        self.complexity += 1
        self.current_nesting += 1
        self.max_nesting = max(self.max_nesting, self.current_nesting)
        self.generic_visit(node)
        self.current_nesting -= 1

    def visit_Try(self, node: ast.Try) -> None:
        """Visit try statement (adds 1 for each except)."""
        self.complexity += len(node.handlers)
        self.current_nesting += 1
        self.max_nesting = max(self.max_nesting, self.current_nesting)
        self.generic_visit(node)
        self.current_nesting -= 1

    def visit_With(self, node: ast.With) -> None:
        """Visit with statement."""
        self.current_nesting += 1
        self.max_nesting = max(self.max_nesting, self.current_nesting)
        self.generic_visit(node)
        self.current_nesting -= 1

    def visit_BoolOp(self, node: ast.BoolOp) -> None:
        """Visit boolean operation (and/or adds complexity)."""
        self.complexity += len(node.values) - 1
        self.generic_visit(node)

    def visit_Compare(self, node: ast.Compare) -> None:
        """Visit comparison (multiple comparisons add complexity)."""
        if len(node.comparators) > 1:
            self.complexity += len(node.comparators) - 1
        self.generic_visit(node)


def compute_complexity(node: ast.FunctionDef | ast.AsyncFunctionDef) -> ComplexityMetrics:
    """
    Compute complexity metrics for a function.

    Args:
        node: Function AST node

    Returns:
        Complexity metrics
    """
    visitor = ComplexityVisitor()
    visitor.visit(node)

    return ComplexityMetrics(
        cyclomatic_complexity=visitor.complexity,
        max_nesting_depth=visitor.max_nesting,
        number_of_parameters=len(node.args.args),
    )


class ComplexityAnalyzer(BaseAnalyzer):
    """Analyzer for cyclomatic complexity issues."""

    # Thresholds
    HIGH_COMPLEXITY_THRESHOLD = 15
    VERY_HIGH_COMPLEXITY_THRESHOLD = 25
    LONG_FUNCTION_THRESHOLD = 100
    VERY_LONG_FUNCTION_THRESHOLD = 200
    HIGH_NESTING_THRESHOLD = 5

    def __init__(
        self,
        high_complexity_threshold: int = HIGH_COMPLEXITY_THRESHOLD,
        very_high_complexity_threshold: int = VERY_HIGH_COMPLEXITY_THRESHOLD,
    ):
        """
        Initialize complexity analyzer.

        Args:
            high_complexity_threshold: Threshold for high complexity warning
            very_high_complexity_threshold: Threshold for very high complexity error
        """
        self.high_complexity_threshold = high_complexity_threshold
        self.very_high_complexity_threshold = very_high_complexity_threshold

    def get_name(self) -> str:
        """Get analyzer name."""
        return "complexity"

    def analyze(
        self, file_path: str, source_code: str, module_metrics: "ModuleMetrics"
    ) -> List[CodeIssue]:
        """
        Analyze code for complexity issues.

        Args:
            file_path: Path to source file
            source_code: Source code content
            module_metrics: Module metrics

        Returns:
            List of complexity issues
        """
        issues: List[CodeIssue] = []

        try:
            tree = ast.parse(source_code, filename=file_path)
        except SyntaxError as e:
            logger.warning(f"Syntax error in {file_path}: {e}")
            return issues

        # Analyze each function
        for func_metrics in module_metrics.functions:
            issues.extend(self._analyze_function(file_path, source_code, func_metrics))

        return issues

    def _analyze_function(
        self, file_path: str, source_code: str, func_metrics: FunctionMetrics
    ) -> List[CodeIssue]:
        """
        Analyze a single function for complexity issues.

        Args:
            file_path: File path
            source_code: Source code
            func_metrics: Function metrics

        Returns:
            List of issues
        """
        issues: List[CodeIssue] = []
        complexity = func_metrics.complexity.cyclomatic_complexity

        # High cyclomatic complexity
        if complexity >= self.very_high_complexity_threshold:
            issues.append(
                CodeIssue(
                    id=f"complexity-very-high-{func_metrics.name}",
                    category=IssueCategory.COMPLEXITY,
                    severity=IssueSeverity.CRITICAL,
                    title=f"Very High Cyclomatic Complexity: {complexity}",
                    description=(
                        f"Function '{func_metrics.name}' has a cyclomatic complexity of {complexity}, "
                        f"which is extremely high. This makes the function difficult to understand, "
                        f"test, and maintain. Consider breaking it into smaller functions."
                    ),
                    file_path=file_path,
                    line_number=func_metrics.line_number,
                    function_name=func_metrics.name,
                    metrics={"cyclomatic_complexity": complexity},
                    code_snippet=self._extract_code_snippet(
                        source_code, func_metrics.line_number
                    ),
                )
            )
        elif complexity >= self.high_complexity_threshold:
            issues.append(
                CodeIssue(
                    id=f"complexity-high-{func_metrics.name}",
                    category=IssueCategory.COMPLEXITY,
                    severity=IssueSeverity.HIGH,
                    title=f"High Cyclomatic Complexity: {complexity}",
                    description=(
                        f"Function '{func_metrics.name}' has a cyclomatic complexity of {complexity}. "
                        f"Consider refactoring to reduce complexity."
                    ),
                    file_path=file_path,
                    line_number=func_metrics.line_number,
                    function_name=func_metrics.name,
                    metrics={"cyclomatic_complexity": complexity},
                )
            )

        # Long function
        if func_metrics.line_count >= self.VERY_LONG_FUNCTION_THRESHOLD:
            issues.append(
                CodeIssue(
                    id=f"complexity-very-long-{func_metrics.name}",
                    category=IssueCategory.COMPLEXITY,
                    severity=IssueSeverity.HIGH,
                    title=f"Very Long Function: {func_metrics.line_count} lines",
                    description=(
                        f"Function '{func_metrics.name}' is {func_metrics.line_count} lines long. "
                        f"Functions should typically be under {self.LONG_FUNCTION_THRESHOLD} lines. "
                        f"Consider breaking it into smaller, focused functions."
                    ),
                    file_path=file_path,
                    line_number=func_metrics.line_number,
                    function_name=func_metrics.name,
                    metrics={"line_count": func_metrics.line_count},
                )
            )
        elif func_metrics.line_count >= self.LONG_FUNCTION_THRESHOLD:
            issues.append(
                CodeIssue(
                    id=f"complexity-long-{func_metrics.name}",
                    category=IssueCategory.COMPLEXITY,
                    severity=IssueSeverity.MEDIUM,
                    title=f"Long Function: {func_metrics.line_count} lines",
                    description=(
                        f"Function '{func_metrics.name}' is {func_metrics.line_count} lines long. "
                        f"Consider refactoring to improve readability."
                    ),
                    file_path=file_path,
                    line_number=func_metrics.line_number,
                    function_name=func_metrics.name,
                    metrics={"line_count": func_metrics.line_count},
                )
            )

        # High nesting depth
        if func_metrics.complexity.max_nesting_depth >= self.HIGH_NESTING_THRESHOLD:
            issues.append(
                CodeIssue(
                    id=f"complexity-nesting-{func_metrics.name}",
                    category=IssueCategory.COMPLEXITY,
                    severity=IssueSeverity.MEDIUM,
                    title=f"High Nesting Depth: {func_metrics.complexity.max_nesting_depth}",
                    description=(
                        f"Function '{func_metrics.name}' has a nesting depth of "
                        f"{func_metrics.complexity.max_nesting_depth}. Deep nesting makes code "
                        f"harder to read and understand. Consider using early returns or extracting "
                        f"nested logic into separate functions."
                    ),
                    file_path=file_path,
                    line_number=func_metrics.line_number,
                    function_name=func_metrics.name,
                    metrics={"max_nesting_depth": func_metrics.complexity.max_nesting_depth},
                )
            )

        return issues

    def _extract_code_snippet(self, source_code: str, line_number: int, context: int = 5) -> str:
        """
        Extract code snippet around a line number.

        Args:
            source_code: Full source code
            line_number: Target line number
            context: Number of lines before and after

        Returns:
            Code snippet
        """
        lines = source_code.split("\n")
        start = max(0, line_number - context - 1)
        end = min(len(lines), line_number + context)
        snippet_lines = lines[start:end]
        return "\n".join(snippet_lines)

