"""Recommendation models for AI-generated refactoring suggestions."""

from dataclasses import dataclass
from enum import Enum
from typing import List, Optional, Dict, Any


class RecommendationImpact(str, Enum):
    """Impact categories for recommendations."""

    PERFORMANCE = "performance"
    READABILITY = "readability"
    SCALABILITY = "scalability"
    MAINTAINABILITY = "maintainability"
    SECURITY = "security"
    TESTABILITY = "testability"


@dataclass
class RefactoringSuggestion:
    """A specific refactoring suggestion."""

    action: str
    description: str
    code_example: Optional[str] = None
    before_code: Optional[str] = None
    after_code: Optional[str] = None
    estimated_effort: Optional[str] = None  # e.g., "low", "medium", "high"


@dataclass
class Recommendation:
    """AI-generated recommendation for code improvement."""

    id: str
    issue_id: str  # Links to CodeIssue
    title: str
    description: str
    impact: List[RecommendationImpact]
    priority: int  # 1-10, higher is more important
    refactoring_suggestions: List[RefactoringSuggestion]
    related_files: List[str] = None
    estimated_benefit: Optional[str] = None
    risk_level: Optional[str] = None  # "low", "medium", "high"

    def __post_init__(self):
        """Initialize default values."""
        if self.related_files is None:
            self.related_files = []

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "id": self.id,
            "issue_id": self.issue_id,
            "title": self.title,
            "description": self.description,
            "impact": [i.value for i in self.impact],
            "priority": self.priority,
            "refactoring_suggestions": [
                {
                    "action": s.action,
                    "description": s.description,
                    "code_example": s.code_example,
                    "before_code": s.before_code,
                    "after_code": s.after_code,
                    "estimated_effort": s.estimated_effort,
                }
                for s in self.refactoring_suggestions
            ],
            "related_files": self.related_files,
            "estimated_benefit": self.estimated_benefit,
            "risk_level": self.risk_level,
        }

