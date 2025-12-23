"""AI-powered recommendation engine for code refactoring."""

import json
import uuid
from typing import List, Dict, Any
from models.analysis import CodeIssue, AnalysisResult
from models.recommendation import (
    Recommendation,
    RecommendationImpact,
    RefactoringSuggestion,
)
from ai.llm_provider import LLMProvider, LLMResponse
from utils.logger import get_logger

logger = get_logger(__name__)


class RecommendationEngine:
    """Engine for generating AI-based refactoring recommendations."""

    SYSTEM_PROMPT = """You are an expert software engineer specializing in code refactoring and quality improvement.
Your task is to analyze code issues and provide actionable, specific refactoring recommendations.

For each issue, provide:
1. A clear title and description
2. Impact categories (performance, readability, scalability, maintainability, security, testability)
3. Priority (1-10, where 10 is critical)
4. Specific refactoring suggestions with code examples
5. Estimated benefit and risk level

Format your response as JSON with the following structure:
{
  "recommendations": [
    {
      "title": "Short title",
      "description": "Detailed description",
      "impact": ["readability", "maintainability"],
      "priority": 8,
      "refactoring_suggestions": [
        {
          "action": "Extract Method",
          "description": "What to do",
          "before_code": "Code before",
          "after_code": "Code after",
          "estimated_effort": "low|medium|high"
        }
      ],
      "estimated_benefit": "Description of benefits",
      "risk_level": "low|medium|high"
    }
  ]
}"""

    def __init__(self, llm_provider: LLMProvider):
        """
        Initialize recommendation engine.

        Args:
            llm_provider: LLM provider instance
        """
        self.llm_provider = llm_provider

    def generate_recommendations(
        self, analysis_result: AnalysisResult, max_recommendations: int = 100
    ) -> List[Recommendation]:
        """
        Generate AI recommendations from analysis results.

        Args:
            analysis_result: Analysis result containing issues
            max_recommendations: Maximum number of recommendations to generate

        Returns:
            List of recommendations
        """
        logger.info(
            f"Generating recommendations for {len(analysis_result.issues)} issues"
        )

        # Group issues by category for batch processing
        issues_by_category: Dict[str, List[CodeIssue]] = {}
        for issue in analysis_result.issues[:max_recommendations]:
            category = issue.category.value
            if category not in issues_by_category:
                issues_by_category[category] = []
            issues_by_category[category].append(issue)

        all_recommendations: List[Recommendation] = []

        # Process issues in batches
        for category, issues in issues_by_category.items():
            logger.debug(f"Processing {len(issues)} issues in category {category}")
            recommendations = self._process_issues_batch(issues, analysis_result)
            all_recommendations.extend(recommendations)

        logger.info(f"Generated {len(all_recommendations)} recommendations")
        return all_recommendations

    def _process_issues_batch(
        self, issues: List[CodeIssue], analysis_result: AnalysisResult
    ) -> List[Recommendation]:
        """
        Process a batch of issues and generate recommendations.

        Args:
            issues: List of code issues
            analysis_result: Full analysis result for context

        Returns:
            List of recommendations
        """
        recommendations: List[Recommendation] = []

        # Create prompts for batch processing
        prompts = [
            self._create_prompt_for_issue(issue, analysis_result) for issue in issues
        ]

        try:
            # Generate recommendations in batch
            responses = self.llm_provider.generate_batch(
                prompts, system_prompt=self.SYSTEM_PROMPT
            )

            # Parse responses
            for issue, response in zip(issues, responses):
                parsed = self._parse_recommendation_response(response, issue.id)
                recommendations.extend(parsed)

        except Exception as e:
            logger.error(f"Error generating recommendations: {e}")
            # Fallback: create basic recommendations
            for issue in issues:
                recommendations.append(self._create_fallback_recommendation(issue))

        return recommendations

    def _create_prompt_for_issue(
        self, issue: CodeIssue, analysis_result: AnalysisResult
    ) -> str:
        """
        Create a prompt for a specific issue.

        Args:
            issue: Code issue
            analysis_result: Analysis result for context

        Returns:
            Formatted prompt
        """
        prompt = f"""Analyze the following code issue and provide refactoring recommendations:

**Issue Details:**
- Category: {issue.category.value}
- Severity: {issue.severity.value}
- Title: {issue.title}
- Description: {issue.description}
- File: {issue.file_path}
- Line: {issue.line_number}
- Function: {issue.function_name or 'N/A'}
- Class: {issue.class_name or 'N/A'}

**Metrics:**
{json.dumps(issue.metrics or {}, indent=2)}

**Code Snippet:**
{issue.code_snippet or 'N/A'}

**Context:**
Repository: {analysis_result.repository_path}
Total Issues: {analysis_result.total_issues}
Files Analyzed: {analysis_result.total_files_analyzed}

Provide specific, actionable refactoring recommendations in JSON format as specified."""
        return prompt

    def _parse_recommendation_response(
        self, response: LLMResponse, issue_id: str
    ) -> List[Recommendation]:
        """
        Parse LLM response into Recommendation objects.

        Args:
            response: LLM response
            issue_id: Associated issue ID

        Returns:
            List of recommendations
        """
        recommendations: List[Recommendation] = []

        try:
            # Try to extract JSON from response
            content = response.content.strip()

            # Remove markdown code blocks if present
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()

            data = json.loads(content)

            if "recommendations" in data:
                for rec_data in data["recommendations"]:
                    recommendation = self._create_recommendation_from_dict(
                        rec_data, issue_id
                    )
                    recommendations.append(recommendation)
            else:
                # Single recommendation
                recommendation = self._create_recommendation_from_dict(data, issue_id)
                recommendations.append(recommendation)

        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse JSON response: {e}")
            # Create fallback recommendation
            recommendations.append(
                self._create_fallback_recommendation_from_response(response, issue_id)
            )
        except Exception as e:
            logger.error(f"Error parsing recommendation: {e}")
            recommendations.append(self._create_fallback_recommendation_from_response(response, issue_id))

        return recommendations

    def _create_recommendation_from_dict(
        self, data: Dict[str, Any], issue_id: str
    ) -> Recommendation:
        """
        Create Recommendation from dictionary.

        Args:
            data: Recommendation data dictionary
            issue_id: Associated issue ID

        Returns:
            Recommendation object
        """
        # Parse impact
        impact_strs = data.get("impact", [])
        impacts = [
            RecommendationImpact(i) for i in impact_strs if i in RecommendationImpact.__members__.values()
        ]
        if not impacts:
            impacts = [RecommendationImpact.MAINTAINABILITY]

        # Parse refactoring suggestions
        suggestions_data = data.get("refactoring_suggestions", [])
        suggestions = [
            RefactoringSuggestion(
                action=s.get("action", "Refactor"),
                description=s.get("description", ""),
                before_code=s.get("before_code"),
                after_code=s.get("after_code"),
                code_example=s.get("code_example") or s.get("after_code"),
                estimated_effort=s.get("estimated_effort", "medium"),
            )
            for s in suggestions_data
        ]

        if not suggestions:
            suggestions.append(
                RefactoringSuggestion(
                    action="Review and Refactor",
                    description=data.get("description", "Review the code and apply refactoring"),
                )
            )

        return Recommendation(
            id=str(uuid.uuid4()),
            issue_id=issue_id,
            title=data.get("title", "Code Refactoring Recommendation"),
            description=data.get("description", ""),
            impact=impacts,
            priority=data.get("priority", 5),
            refactoring_suggestions=suggestions,
            estimated_benefit=data.get("estimated_benefit"),
            risk_level=data.get("risk_level", "medium"),
        )

    def _create_fallback_recommendation(self, issue: CodeIssue) -> Recommendation:
        """
        Create a fallback recommendation when LLM fails.

        Args:
            issue: Code issue

        Returns:
            Basic recommendation
        """
        return Recommendation(
            id=str(uuid.uuid4()),
            issue_id=issue.id,
            title=f"Refactor: {issue.title}",
            description=(
                f"Address the {issue.severity.value} severity issue: {issue.description}. "
                f"Review the code and apply appropriate refactoring techniques."
            ),
            impact=[RecommendationImpact.MAINTAINABILITY],
            priority=self._severity_to_priority(issue.severity),
            refactoring_suggestions=[
                RefactoringSuggestion(
                    action="Review and Refactor",
                    description=f"Review the code at {issue.file_path}:{issue.line_number} and apply refactoring",
                )
            ],
        )

    def _create_fallback_recommendation_from_response(
        self, response: LLMResponse, issue_id: str
    ) -> Recommendation:
        """
        Create recommendation from raw LLM response when JSON parsing fails.

        Args:
            response: LLM response
            issue_id: Issue ID

        Returns:
            Recommendation
        """
        return Recommendation(
            id=str(uuid.uuid4()),
            issue_id=issue_id,
            title="AI-Generated Refactoring Recommendation",
            description=response.content[:500],  # Truncate if too long
            impact=[RecommendationImpact.MAINTAINABILITY],
            priority=5,
            refactoring_suggestions=[
                RefactoringSuggestion(
                    action="Apply AI Recommendations",
                    description=response.content,
                )
            ],
        )

    def _severity_to_priority(self, severity) -> int:
        """Convert severity to priority (1-10)."""
        severity_map = {
            "critical": 10,
            "high": 8,
            "medium": 5,
            "low": 3,
            "info": 1,
        }
        return severity_map.get(severity.value, 5)

