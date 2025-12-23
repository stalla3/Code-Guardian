"""Tests for AI recommendation engine."""

import pytest
from datetime import datetime
from models.analysis import AnalysisResult, CodeIssue, IssueSeverity, IssueCategory
from ai.recommendation_engine import RecommendationEngine
from ai.llm_provider import MockLLMProvider


class TestRecommendationEngine:
    """Tests for RecommendationEngine."""

    def test_generate_recommendations(self):
        """Test recommendation generation."""
        llm_provider = MockLLMProvider()
        engine = RecommendationEngine(llm_provider)

        # Create a simple analysis result
        analysis_result = AnalysisResult(
            repository_path="/test/repo",
            timestamp=datetime.now(),
            total_files_analyzed=1,
            total_issues=1,
            issues=[
                CodeIssue(
                    id="test-issue-1",
                    category=IssueCategory.COMPLEXITY,
                    severity=IssueSeverity.HIGH,
                    title="High Complexity",
                    description="Function has high cyclomatic complexity",
                    file_path="test.py",
                    line_number=10,
                )
            ],
        )

        recommendations = engine.generate_recommendations(analysis_result)

        assert len(recommendations) > 0
        assert all(r.issue_id == "test-issue-1" for r in recommendations)
        assert all(len(r.refactoring_suggestions) > 0 for r in recommendations)

    def test_generate_recommendations_empty_issues(self):
        """Test recommendation generation with no issues."""
        llm_provider = MockLLMProvider()
        engine = RecommendationEngine(llm_provider)

        analysis_result = AnalysisResult(
            repository_path="/test/repo",
            timestamp=datetime.now(),
            total_files_analyzed=1,
            total_issues=0,
        )

        recommendations = engine.generate_recommendations(analysis_result)
        assert len(recommendations) == 0

