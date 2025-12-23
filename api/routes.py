"""Flask API routes."""

from flask import Flask, request, jsonify
from typing import Dict, Any, Optional
import os
import tempfile
import shutil

from services.code_analyzer_service import CodeAnalyzerService
from ai.recommendation_engine import RecommendationEngine
from ai.llm_provider import LLMProvider, MockLLMProvider, OpenAIProvider
from graph.dependency_builder import DependencyGraphBuilder
from graph.neo4j_client import Neo4jClient
from utils.github_utils import is_github_url, clone_repo
from utils.logger import get_logger

logger = get_logger(__name__)


def create_app(
    llm_provider: Optional[LLMProvider] = None,
    neo4j_client: Optional[Neo4jClient] = None,
) -> Flask:
    """
    Create and configure Flask application.

    Args:
        llm_provider: Optional LLM provider (uses MockLLMProvider if not provided)
        neo4j_client: Optional Neo4j client

    Returns:
        Configured Flask app
    """
    app = Flask(__name__)

    # Initialize services
    code_analyzer = CodeAnalyzerService()
    recommendation_engine = RecommendationEngine(
        llm_provider or MockLLMProvider()
    )
    dependency_builder = DependencyGraphBuilder()

    # Initialize Neo4j client if provided
    if neo4j_client:
        neo4j_client.connect()
        neo4j_client.initialize_schema()

    @app.route("/health", methods=["GET"])
    def health():
        """Health check endpoint."""
        return jsonify(
            {
                "status": "healthy",
                "service": "CodeGuardian",
                "version": "1.0.0",
            }
        ), 200

    @app.route("/analyze/repo", methods=["POST"])
    def analyze_repo():
        """
        Analyze a repository and generate recommendations.

        Request body:
        {
            "repo_path": "/path/to/repo" or "https://github.com/user/repo",
            "exclude_dirs": ["venv", ".git"] (optional)
        }

        Returns:
            Analysis result with recommendations
        """
        try:
            data = request.get_json()
            if not data or "repo_path" not in data:
                return jsonify({"error": "repo_path is required"}), 400

            repo_path = data["repo_path"]
            exclude_dirs = data.get("exclude_dirs", None)

            logger.info(f"Analyzing repository: {repo_path}")

            # Handle GitHub URLs
            temp_dir = None
            if is_github_url(repo_path):
                temp_dir = clone_repo(repo_path)
                if not temp_dir:
                    return (
                        jsonify({"error": "Failed to clone repository"}),
                        500,
                    )
                repo_path = temp_dir

            # Verify repository path exists
            if not os.path.exists(repo_path):
                return jsonify({"error": f"Repository path does not exist: {repo_path}"}), 400

            # Run analysis
            analysis_result = code_analyzer.analyze_repository(
                repo_path, exclude_dirs
            )

            # Generate recommendations
            recommendations = recommendation_engine.generate_recommendations(
                analysis_result, max_recommendations=100
            )

            # Build dependency graph
            dependency_graph = dependency_builder.build_from_analysis(
                analysis_result
            )

            # Store in Neo4j if client is available
            if neo4j_client and neo4j_client.driver:
                try:
                    neo4j_client.upsert_nodes_batch(dependency_graph.nodes)
                    neo4j_client.upsert_edges_batch(dependency_graph.edges)
                    logger.info("Stored dependency graph in Neo4j")
                except Exception as e:
                    logger.warning(f"Failed to store graph in Neo4j: {e}")

            # Clean up temporary directory
            if temp_dir and os.path.exists(temp_dir):
                shutil.rmtree(temp_dir, ignore_errors=True)

            # Prepare response
            response = {
                "analysis": analysis_result.to_dict(),
                "recommendations": [r.to_dict() for r in recommendations],
                "dependency_graph": dependency_graph.to_dict(),
            }

            return jsonify(response), 200

        except Exception as e:
            logger.error(f"Error analyzing repository: {e}", exc_info=True)
            return jsonify({"error": str(e)}), 500

    @app.route("/graph/dependencies", methods=["GET"])
    def get_dependencies():
        """
        Get dependency graph summary and statistics.

        Query parameters:
        - top_coupled: Number of top coupled modules (default: 10)
        - detect_cycles: Whether to detect circular dependencies (default: true)

        Returns:
            Dependency graph summary
        """
        if not neo4j_client or not neo4j_client.driver:
            return (
                jsonify(
                    {
                        "error": "Neo4j client not configured",
                        "message": "Neo4j connection is required for this endpoint",
                    }
                ),
                503,
            )

        try:
            top_coupled_limit = int(request.args.get("top_coupled", 10))
            detect_cycles = request.args.get("detect_cycles", "true").lower() == "true"

            # Get graph summary
            summary = neo4j_client.get_graph_summary()

            # Get top coupled modules
            top_coupled = neo4j_client.get_top_coupled_modules(
                limit=top_coupled_limit
            )

            # Get high impact nodes
            high_impact = neo4j_client.get_high_impact_nodes(limit=10)

            response: Dict[str, Any] = {
                "summary": summary,
                "top_coupled_modules": top_coupled,
                "high_impact_nodes": high_impact,
            }

            # Detect circular dependencies if requested
            if detect_cycles:
                cycles = neo4j_client.detect_circular_dependencies()
                response["circular_dependencies"] = cycles
                response["circular_dependency_count"] = len(cycles)

            return jsonify(response), 200

        except Exception as e:
            logger.error(f"Error getting dependencies: {e}", exc_info=True)
            return jsonify({"error": str(e)}), 500

    @app.route("/graph/clear", methods=["POST"])
    def clear_graph():
        """
        Clear the dependency graph in Neo4j.

        Returns:
            Success message
        """
        if not neo4j_client or not neo4j_client.driver:
            return jsonify({"error": "Neo4j client not configured"}), 503

        try:
            success = neo4j_client.clear_graph()
            if success:
                return jsonify({"message": "Graph cleared successfully"}), 200
            else:
                return jsonify({"error": "Failed to clear graph"}), 500
        except Exception as e:
            logger.error(f"Error clearing graph: {e}", exc_info=True)
            return jsonify({"error": str(e)}), 500

    @app.errorhandler(404)
    def not_found(error):
        """Handle 404 errors."""
        return jsonify({"error": "Endpoint not found"}), 404

    @app.errorhandler(500)
    def internal_error(error):
        """Handle 500 errors."""
        return jsonify({"error": "Internal server error"}), 500

    return app

