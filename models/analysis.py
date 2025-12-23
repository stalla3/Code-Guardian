"""Analysis result models."""

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Dict, Any
from datetime import datetime


class IssueSeverity(str, Enum):
    """Severity levels for code issues."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class IssueCategory(str, Enum):
    """Categories of code issues."""

    COMPLEXITY = "complexity"
    ARCHITECTURE = "architecture"
    MAINTAINABILITY = "maintainability"
    PERFORMANCE = "performance"
    SECURITY = "security"
    CODE_SMELL = "code_smell"


@dataclass
class ComplexityMetrics:
    """Cyclomatic complexity metrics for a function or method."""

    cyclomatic_complexity: int
    cognitive_complexity: Optional[int] = None
    max_nesting_depth: int = 0
    number_of_parameters: int = 0


@dataclass
class FunctionMetrics:
    """Metrics for a single function or method."""

    name: str
    file_path: str
    line_number: int
    line_count: int
    complexity: ComplexityMetrics
    is_async: bool = False
    is_generator: bool = False
    docstring_present: bool = False
    has_type_hints: bool = False


@dataclass
class ClassMetrics:
    """Metrics for a class."""

    name: str
    file_path: str
    line_number: int
    line_count: int
    method_count: int
    attribute_count: int
    inheritance_depth: int = 0
    children_count: int = 0
    methods: List[FunctionMetrics] = field(default_factory=list)
    docstring_present: bool = False


@dataclass
class ModuleMetrics:
    """Metrics for a Python module."""

    file_path: str
    line_count: int
    function_count: int
    class_count: int
    import_count: int
    functions: List[FunctionMetrics] = field(default_factory=list)
    classes: List[ClassMetrics] = field(default_factory=list)
    imports: List[str] = field(default_factory=list)


@dataclass
class CodeIssue:
    """Represents a detected code issue."""

    id: str
    category: IssueCategory
    severity: IssueSeverity
    title: str
    description: str
    file_path: str
    line_number: Optional[int] = None
    function_name: Optional[str] = None
    class_name: Optional[str] = None
    metrics: Optional[Dict[str, Any]] = None
    code_snippet: Optional[str] = None


@dataclass
class AnalysisResult:
    """Complete analysis result for a repository."""

    repository_path: str
    timestamp: datetime
    total_files_analyzed: int
    total_issues: int
    modules: List[ModuleMetrics] = field(default_factory=list)
    issues: List[CodeIssue] = field(default_factory=list)
    summary: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "repository_path": self.repository_path,
            "timestamp": self.timestamp.isoformat(),
            "total_files_analyzed": self.total_files_analyzed,
            "total_issues": self.total_issues,
            "modules": [
                {
                    "file_path": m.file_path,
                    "line_count": m.line_count,
                    "function_count": m.function_count,
                    "class_count": m.class_count,
                    "import_count": m.import_count,
                }
                for m in self.modules
            ],
            "issues": [
                {
                    "id": i.id,
                    "category": i.category.value,
                    "severity": i.severity.value,
                    "title": i.title,
                    "description": i.description,
                    "file_path": i.file_path,
                    "line_number": i.line_number,
                    "function_name": i.function_name,
                    "class_name": i.class_name,
                    "metrics": i.metrics,
                    "code_snippet": i.code_snippet,
                }
                for i in self.issues
            ],
            "summary": self.summary,
        }

