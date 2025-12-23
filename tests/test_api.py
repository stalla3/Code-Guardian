"""Tests for Flask API."""

import pytest
import tempfile
import os
from api.routes import create_app
from ai.llm_provider import MockLLMProvider
from graph.neo4j_client import Neo4jClient


@pytest.fixture
def app():
    """Create Flask app for testing."""
    llm_provider = MockLLMProvider()
    neo4j_client = Neo4jClient()  # Will not connect in tests
    app = create_app(llm_provider=llm_provider, neo4j_client=neo4j_client)
    app.config["TESTING"] = True
    return app


@pytest.fixture
def client(app):
    """Create test client."""
    return app.test_client()


class TestHealthEndpoint:
    """Tests for health endpoint."""

    def test_health_check(self, client):
        """Test health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "healthy"
        assert data["service"] == "CodeGuardian"


class TestAnalyzeRepoEndpoint:
    """Tests for analyze/repo endpoint."""

    def test_analyze_repo_missing_path(self, client):
        """Test analyze endpoint with missing repo_path."""
        response = client.post("/analyze/repo", json={})
        assert response.status_code == 400
        data = response.get_json()
        assert "error" in data

    def test_analyze_repo_local_path(self, client):
        """Test analyze endpoint with local repository path."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create a test Python file
            test_file = os.path.join(temp_dir, "test.py")
            with open(test_file, "w") as f:
                f.write("""
def hello():
    return "world"
""")

            response = client.post(
                "/analyze/repo", json={"repo_path": temp_dir}
            )

            assert response.status_code == 200
            data = response.get_json()
            assert "analysis" in data
            assert "recommendations" in data
            assert "dependency_graph" in data
            assert data["analysis"]["total_files_analyzed"] == 1

    def test_analyze_repo_invalid_path(self, client):
        """Test analyze endpoint with invalid path."""
        response = client.post(
            "/analyze/repo", json={"repo_path": "/nonexistent/path"}
        )
        assert response.status_code == 400
        data = response.get_json()
        assert "error" in data


class TestGraphEndpoints:
    """Tests for graph endpoints."""

    def test_get_dependencies_no_neo4j(self, client):
        """Test dependencies endpoint without Neo4j."""
        response = client.get("/graph/dependencies")
        assert response.status_code == 503
        data = response.get_json()
        assert "error" in data

    def test_clear_graph_no_neo4j(self, client):
        """Test clear graph endpoint without Neo4j."""
        response = client.post("/graph/clear")
        assert response.status_code == 503
        data = response.get_json()
        assert "error" in data

