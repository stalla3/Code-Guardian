"""Main service for code analysis orchestration."""

from typing import List, Optional
from datetime import datetime
from pathlib import Path

from models.analysis import AnalysisResult, CodeIssue, ModuleMetrics
from services.metrics_collector import MetricsCollector
from analyzers.complexity import ComplexityAnalyzer
from analyzers.architecture import ArchitectureAnalyzer
from analyzers.maintainability import MaintainabilityAnalyzer
from utils.file_utils import find_python_files, read_file_safe
from utils.logger import get_logger

logger = get_logger(__name__)


class CodeAnalyzerService:
    """Main service for analyzing code repositories."""

    def __init__(self):
        """Initialize the code analyzer service."""
        self.metrics_collector = MetricsCollector()
        self.analyzers = [
            ComplexityAnalyzer(),
            ArchitectureAnalyzer(),
            MaintainabilityAnalyzer(),
        ]

    def analyze_repository(
        self, repository_path: str, exclude_dirs: Optional[List[str]] = None
    ) -> AnalysisResult:
        """
        Analyze an entire repository.

        Args:
            repository_path: Path to repository root
            exclude_dirs: Optional list of directories to exclude

        Returns:
            AnalysisResult with all detected issues
        """
        logger.info(f"Starting analysis of repository: {repository_path}")

        # Find all Python files
        python_files = find_python_files(repository_path, exclude_dirs)
        if not python_files:
            logger.warning(f"No Python files found in {repository_path}")
            return AnalysisResult(
                repository_path=repository_path,
                timestamp=datetime.now(),
                total_files_analyzed=0,
                total_issues=0,
            )

        # Analyze each file
        all_modules: List[ModuleMetrics] = []
        all_issues: List[CodeIssue] = []

        for file_path in python_files:
            logger.debug(f"Analyzing file: {file_path}")
            module_result = self._analyze_file(file_path)
            if module_result:
                all_modules.append(module_result["metrics"])
                all_issues.extend(module_result["issues"])

        # Generate summary
        summary = self._generate_summary(all_modules, all_issues)

        result = AnalysisResult(
            repository_path=repository_path,
            timestamp=datetime.now(),
            total_files_analyzed=len(python_files),
            total_issues=len(all_issues),
            modules=all_modules,
            issues=all_issues,
            summary=summary,
        )

        logger.info(
            f"Analysis complete: {len(python_files)} files, {len(all_issues)} issues found"
        )
        return result

    def _analyze_file(
        self, file_path: str
    ) -> Optional[dict]:
        """
        Analyze a single Python file.

        Args:
            file_path: Path to Python file

        Returns:
            Dictionary with metrics and issues, or None if error
        """
        source_code = read_file_safe(file_path)
        if source_code is None:
            return None

        # Collect metrics
        metrics = self.metrics_collector.collect_metrics_from_code(file_path, source_code)
        if metrics is None:
            return None

        # Run all analyzers
        issues: List[CodeIssue] = []
        for analyzer in self.analyzers:
            try:
                analyzer_issues = analyzer.analyze(file_path, source_code, metrics)
                issues.extend(analyzer_issues)
            except Exception as e:
                logger.error(f"Error in analyzer {analyzer.get_name()}: {e}")

        return {"metrics": metrics, "issues": issues}

    def _generate_summary(
        self, modules: List[ModuleMetrics], issues: List[CodeIssue]
    ) -> dict:
        """
        Generate analysis summary statistics.

        Args:
            modules: List of module metrics
            issues: List of code issues

        Returns:
            Summary dictionary
        """
        # Count issues by category and severity
        issues_by_category: dict = {}
        issues_by_severity: dict = {}

        for issue in issues:
            category = issue.category.value
            severity = issue.severity.value

            issues_by_category[category] = issues_by_category.get(category, 0) + 1
            issues_by_severity[severity] = issues_by_severity.get(severity, 0) + 1

        # Compute aggregate metrics
        total_lines = sum(m.line_count for m in modules)
        total_functions = sum(m.function_count for m in modules)
        total_classes = sum(m.class_count for m in modules)

        # Average complexity
        all_complexities = [
            f.complexity.cyclomatic_complexity
            for m in modules
            for f in m.functions
        ]
        avg_complexity = (
            sum(all_complexities) / len(all_complexities) if all_complexities else 0
        )
        max_complexity = max(all_complexities) if all_complexities else 0

        return {
            "total_lines": total_lines,
            "total_functions": total_functions,
            "total_classes": total_classes,
            "average_complexity": round(avg_complexity, 2),
            "max_complexity": max_complexity,
            "issues_by_category": issues_by_category,
            "issues_by_severity": issues_by_severity,
        }

