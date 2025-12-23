"""Architecture and design pattern analyzer."""

import ast
import re
from typing import List, Set, Dict
from models.analysis import (
    CodeIssue,
    IssueSeverity,
    IssueCategory,
    ModuleMetrics,
    ClassMetrics,
)
from analyzers.base import BaseAnalyzer
from utils.logger import get_logger

logger = get_logger(__name__)


class ArchitectureAnalyzer(BaseAnalyzer):
    """Analyzer for architectural issues and design violations."""

    # Thresholds
    GOD_CLASS_METHOD_THRESHOLD = 15
    GOD_CLASS_ATTRIBUTE_THRESHOLD = 10
    TIGHT_COUPLING_IMPORT_THRESHOLD = 15
    CIRCULAR_DEPENDENCY_DETECTION = True

    def __init__(self):
        """Initialize architecture analyzer."""
        self.import_graph: Dict[str, Set[str]] = {}

    def get_name(self) -> str:
        """Get analyzer name."""
        return "architecture"

    def analyze(
        self, file_path: str, source_code: str, module_metrics: ModuleMetrics
    ) -> List[CodeIssue]:
        """
        Analyze code for architectural issues.

        Args:
            file_path: Path to source file
            source_code: Source code content
            module_metrics: Module metrics

        Returns:
            List of architectural issues
        """
        issues: List[CodeIssue] = []

        # Track imports for dependency analysis
        self._track_imports(file_path, module_metrics.imports)

        # Analyze classes
        for class_metrics in module_metrics.classes:
            issues.extend(self._analyze_class(file_path, class_metrics))

        # Analyze module-level issues
        issues.extend(self._analyze_module(file_path, source_code, module_metrics))

        return issues

    def _track_imports(self, file_path: str, imports: List[str]) -> None:
        """
        Track imports for dependency graph analysis.

        Args:
            file_path: Current file path
            imports: List of imported modules
        """
        module_name = self._normalize_module_name(file_path)
        self.import_graph[module_name] = set()

        for imp in imports:
            # Extract module name from import statement
            normalized = self._normalize_import(imp)
            if normalized:
                self.import_graph[module_name].add(normalized)

    def _normalize_module_name(self, file_path: str) -> str:
        """Normalize file path to module name."""
        # Remove .py extension and convert path separators
        name = file_path.replace(".py", "").replace("/", ".").replace("\\", ".")
        # Remove leading dots and common prefixes
        parts = [p for p in name.split(".") if p and p != "__init__"]
        return ".".join(parts)

    def _normalize_import(self, import_stmt: str) -> str:
        """Normalize import statement to module name."""
        # Remove 'from' and 'import' keywords, extract module name
        import_stmt = import_stmt.strip()
        if import_stmt.startswith("from "):
            match = re.match(r"from\s+([^\s]+)\s+import", import_stmt)
            if match:
                return match.group(1)
        elif import_stmt.startswith("import "):
            match = re.match(r"import\s+([^\s,]+)", import_stmt)
            if match:
                return match.group(1).split(".")[0]
        return ""

    def _analyze_class(
        self, file_path: str, class_metrics: ClassMetrics
    ) -> List[CodeIssue]:
        """
        Analyze a class for architectural issues.

        Args:
            file_path: File path
            class_metrics: Class metrics

        Returns:
            List of issues
        """
        issues: List[CodeIssue] = []

        # God Class detection
        if (
            class_metrics.method_count >= self.GOD_CLASS_METHOD_THRESHOLD
            or class_metrics.attribute_count >= self.GOD_CLASS_ATTRIBUTE_THRESHOLD
        ):
            issues.append(
                CodeIssue(
                    id=f"architecture-god-class-{class_metrics.name}",
                    category=IssueCategory.ARCHITECTURE,
                    severity=IssueSeverity.HIGH,
                    title=f"God Class: {class_metrics.name}",
                    description=(
                        f"Class '{class_metrics.name}' has {class_metrics.method_count} methods "
                        f"and {class_metrics.attribute_count} attributes, indicating it may be "
                        f"violating the Single Responsibility Principle. Consider splitting it "
                        f"into smaller, focused classes."
                    ),
                    file_path=file_path,
                    line_number=class_metrics.line_number,
                    class_name=class_metrics.name,
                    metrics={
                        "method_count": class_metrics.method_count,
                        "attribute_count": class_metrics.attribute_count,
                    },
                )
            )

        # Deep inheritance
        if class_metrics.inheritance_depth >= 4:
            issues.append(
                CodeIssue(
                    id=f"architecture-deep-inheritance-{class_metrics.name}",
                    category=IssueCategory.ARCHITECTURE,
                    severity=IssueSeverity.MEDIUM,
                    title=f"Deep Inheritance Hierarchy: {class_metrics.name}",
                    description=(
                        f"Class '{class_metrics.name}' has an inheritance depth of "
                        f"{class_metrics.inheritance_depth}. Deep inheritance hierarchies can "
                        f"make code harder to understand and maintain. Consider using composition "
                        f"over inheritance."
                    ),
                    file_path=file_path,
                    line_number=class_metrics.line_number,
                    class_name=class_metrics.name,
                    metrics={"inheritance_depth": class_metrics.inheritance_depth},
                )
            )

        return issues

    def _analyze_module(
        self, file_path: str, source_code: str, module_metrics: ModuleMetrics
    ) -> List[CodeIssue]:
        """
        Analyze module-level architectural issues.

        Args:
            file_path: File path
            source_code: Source code
            module_metrics: Module metrics

        Returns:
            List of issues
        """
        issues: List[CodeIssue] = []

        # Tight coupling (too many imports)
        if len(module_metrics.imports) >= self.TIGHT_COUPLING_IMPORT_THRESHOLD:
            issues.append(
                CodeIssue(
                    id=f"architecture-tight-coupling-{file_path}",
                    category=IssueCategory.ARCHITECTURE,
                    severity=IssueSeverity.MEDIUM,
                    title=f"Tight Coupling: {len(module_metrics.imports)} imports",
                    description=(
                        f"Module has {len(module_metrics.imports)} imports, indicating tight "
                        f"coupling with other modules. This makes the module harder to test and "
                        f"maintain. Consider using dependency injection or reducing dependencies."
                    ),
                    file_path=file_path,
                    metrics={"import_count": len(module_metrics.imports)},
                )
            )

        # Large module
        if module_metrics.line_count > 1000:
            issues.append(
                CodeIssue(
                    id=f"architecture-large-module-{file_path}",
                    category=IssueCategory.ARCHITECTURE,
                    severity=IssueSeverity.MEDIUM,
                    title=f"Large Module: {module_metrics.line_count} lines",
                    description=(
                        f"Module has {module_metrics.line_count} lines. Large modules are harder "
                        f"to maintain and understand. Consider splitting into smaller modules."
                    ),
                    file_path=file_path,
                    metrics={"line_count": module_metrics.line_count},
                )
            )

        return issues

    def get_import_graph(self) -> Dict[str, Set[str]]:
        """
        Get the import dependency graph.

        Returns:
            Dictionary mapping module names to sets of imported modules
        """
        return self.import_graph.copy()

