"""Base analyzer interface."""

from abc import ABC, abstractmethod
from typing import List
from models.analysis import CodeIssue, ModuleMetrics


class BaseAnalyzer(ABC):
    """Base class for all code analyzers."""

    @abstractmethod
    def analyze(
        self, file_path: str, source_code: str, module_metrics: ModuleMetrics
    ) -> List[CodeIssue]:
        """
        Analyze source code and return detected issues.

        Args:
            file_path: Path to the source file
            source_code: Source code content
            module_metrics: Pre-computed module metrics

        Returns:
            List of detected code issues
        """
        pass

    @abstractmethod
    def get_name(self) -> str:
        """Get the name of this analyzer."""
        pass

