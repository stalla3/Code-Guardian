"""Tests for service layer."""

import pytest
import tempfile
import os
from services.code_analyzer_service import CodeAnalyzerService
from services.metrics_collector import MetricsCollector


class TestMetricsCollector:
    """Tests for MetricsCollector."""

    def test_collect_metrics_from_simple_file(self):
        """Test metrics collection from a simple Python file."""
        collector = MetricsCollector()

        source_code = """
def hello(name: str) -> str:
    \"\"\"Say hello.\"\"\"
    return f"Hello, {name}"

class Greeter:
    \"\"\"A greeter class.\"\"\"
    def greet(self):
        return "Hello"
"""

        metrics = collector.collect_metrics_from_code("test.py", source_code)

        assert metrics is not None
        assert metrics.function_count == 2
        assert metrics.class_count == 1
        assert len(metrics.functions) == 2
        assert len(metrics.classes) == 1

    def test_collect_metrics_from_file(self):
        """Test metrics collection from actual file."""
        collector = MetricsCollector()

        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write("""
def test_function():
    return 42
""")
            temp_path = f.name

        try:
            metrics = collector.collect_metrics(temp_path)
            assert metrics is not None
            assert metrics.function_count == 1
        finally:
            os.unlink(temp_path)


class TestCodeAnalyzerService:
    """Tests for CodeAnalyzerService."""

    def test_analyze_simple_repository(self):
        """Test analysis of a simple repository."""
        service = CodeAnalyzerService()

        with tempfile.TemporaryDirectory() as temp_dir:
            # Create a test Python file
            test_file = os.path.join(temp_dir, "test.py")
            with open(test_file, "w") as f:
                f.write("""
def complex_function(x):
    if x > 0:
        if x > 10:
            if x > 20:
                if x > 30:
                    return x * 2
                return x
            return x
        return x
    return x
""")

            result = service.analyze_repository(temp_dir)

            assert result.total_files_analyzed == 1
            assert result.total_issues > 0
            assert len(result.modules) == 1

