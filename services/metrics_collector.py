"""Service for collecting code metrics from Python files."""

import ast
from typing import List, Optional
from models.analysis import (
    ModuleMetrics,
    FunctionMetrics,
    ClassMetrics,
    ComplexityMetrics,
)
from analyzers.complexity import compute_complexity
from utils.logger import get_logger
from utils.file_utils import read_file_safe

logger = get_logger(__name__)


class MetricsCollector:
    """Collects metrics from Python source files."""

    def collect_metrics(self, file_path: str) -> Optional[ModuleMetrics]:
        """
        Collect metrics from a Python file.

        Args:
            file_path: Path to Python file

        Returns:
            ModuleMetrics or None if error
        """
        source_code = read_file_safe(file_path)
        if source_code is None:
            return None

        try:
            tree = ast.parse(source_code, filename=file_path)
        except SyntaxError as e:
            logger.warning(f"Syntax error in {file_path}: {e}")
            return None

        visitor = MetricsVisitor(file_path, source_code)
        visitor.visit(tree)

        return visitor.get_metrics()

    def collect_metrics_from_code(
        self, file_path: str, source_code: str
    ) -> Optional[ModuleMetrics]:
        """
        Collect metrics from source code string.

        Args:
            file_path: File path (for reference)
            source_code: Source code content

        Returns:
            ModuleMetrics or None if error
        """
        try:
            tree = ast.parse(source_code, filename=file_path)
        except SyntaxError as e:
            logger.warning(f"Syntax error in {file_path}: {e}")
            return None

        visitor = MetricsVisitor(file_path, source_code)
        visitor.visit(tree)

        return visitor.get_metrics()


class MetricsVisitor(ast.NodeVisitor):
    """AST visitor for collecting code metrics."""

    def __init__(self, file_path: str, source_code: str):
        """
        Initialize metrics visitor.

        Args:
            file_path: File path
            source_code: Source code
        """
        self.file_path = file_path
        self.source_code = source_code
        self.lines = source_code.split("\n")
        self.functions: List[FunctionMetrics] = []
        self.classes: List[ClassMetrics] = []
        self.imports: List[str] = []
        self.current_class: Optional[ClassMetrics] = None

    def visit_Import(self, node: ast.Import) -> None:
        """Visit import statement."""
        for alias in node.names:
            self.imports.append(f"import {alias.name}")
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        """Visit from ... import statement."""
        module = node.module or ""
        names = ", ".join([alias.name for alias in node.names])
        self.imports.append(f"from {module} import {names}")
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        """Visit function definition."""
        func_metrics = self._extract_function_metrics(node, is_async=False)
        self.functions.append(func_metrics)

        if self.current_class:
            self.current_class.methods.append(func_metrics)

        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        """Visit async function definition."""
        func_metrics = self._extract_function_metrics(node, is_async=True)
        self.functions.append(func_metrics)

        if self.current_class:
            self.current_class.methods.append(func_metrics)

        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        """Visit class definition."""
        class_metrics = self._extract_class_metrics(node)
        self.classes.append(class_metrics)

        # Set current class for nested method tracking
        old_class = self.current_class
        self.current_class = class_metrics

        self.generic_visit(node)

        # Restore previous class context
        self.current_class = old_class

    def _extract_function_metrics(
        self, node: ast.FunctionDef | ast.AsyncFunctionDef, is_async: bool
    ) -> FunctionMetrics:
        """
        Extract metrics from a function node.

        Args:
            node: Function AST node
            is_async: Whether function is async

        Returns:
            FunctionMetrics
        """
        line_number = node.lineno
        end_line = node.end_lineno or line_number
        line_count = end_line - line_number + 1

        # Compute complexity
        complexity = compute_complexity(node)

        # Check for docstring
        docstring_present = (
            ast.get_docstring(node) is not None
            or (
                node.body
                and isinstance(node.body[0], ast.Expr)
                and isinstance(node.body[0].value, ast.Constant)
                and isinstance(node.body[0].value.value, str)
            )
        )

        # Check for type hints
        has_type_hints = (
            node.returns is not None
            or any(arg.annotation is not None for arg in node.args.args)
        )

        # Check if generator
        is_generator = isinstance(node, ast.FunctionDef) and any(
            isinstance(n, ast.Yield) or isinstance(n, ast.YieldFrom)
            for n in ast.walk(node)
        )

        return FunctionMetrics(
            name=node.name,
            file_path=self.file_path,
            line_number=line_number,
            line_count=line_count,
            complexity=complexity,
            is_async=is_async,
            is_generator=is_generator,
            docstring_present=docstring_present,
            has_type_hints=has_type_hints,
        )

    def _extract_class_metrics(self, node: ast.ClassDef) -> ClassMetrics:
        """
        Extract metrics from a class node.

        Args:
            node: Class AST node

        Returns:
            ClassMetrics
        """
        line_number = node.lineno
        end_line = node.end_lineno or line_number
        line_count = end_line - line_number + 1

        # Count methods and attributes
        method_count = sum(
            1
            for item in node.body
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
        )

        attribute_count = sum(
            1
            for item in node.body
            if isinstance(item, ast.Assign)
            and any(
                isinstance(target, ast.Name) and not target.id.startswith("_")
                for target in item.targets
            )
        )

        # Compute inheritance depth (simplified)
        inheritance_depth = len(node.bases)

        # Check for docstring
        docstring_present = (
            ast.get_docstring(node) is not None
            or (
                node.body
                and isinstance(node.body[0], ast.Expr)
                and isinstance(node.body[0].value, ast.Constant)
                and isinstance(node.body[0].value.value, str)
            )
        )

        return ClassMetrics(
            name=node.name,
            file_path=self.file_path,
            line_number=line_number,
            line_count=line_count,
            method_count=method_count,
            attribute_count=attribute_count,
            inheritance_depth=inheritance_depth,
            children_count=0,  # Would need full AST traversal to compute
            methods=[],
            docstring_present=docstring_present,
        )

    def get_metrics(self) -> ModuleMetrics:
        """
        Get collected metrics.

        Returns:
            ModuleMetrics
        """
        line_count = len(self.lines)

        return ModuleMetrics(
            file_path=self.file_path,
            line_count=line_count,
            function_count=len(self.functions),
            class_count=len(self.classes),
            import_count=len(self.imports),
            functions=self.functions,
            classes=self.classes,
            imports=self.imports,
        )

