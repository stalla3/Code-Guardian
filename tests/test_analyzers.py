"""Tests for code analyzers."""

import pytest
from models.analysis import ModuleMetrics, FunctionMetrics, ComplexityMetrics
from analyzers.complexity import ComplexityAnalyzer
from analyzers.architecture import ArchitectureAnalyzer
from analyzers.maintainability import MaintainabilityAnalyzer


class TestComplexityAnalyzer:
    """Tests for ComplexityAnalyzer."""

    def test_high_complexity_detection(self):
        """Test detection of high cyclomatic complexity."""
        analyzer = ComplexityAnalyzer(high_complexity_threshold=10, very_high_complexity_threshold=20)

        # Create a function with high complexity
        func_metrics = FunctionMetrics(
            name="complex_function",
            file_path="test.py",
            line_number=1,
            line_count=50,
            complexity=ComplexityMetrics(
                cyclomatic_complexity=15,
                max_nesting_depth=3,
                number_of_parameters=2,
            ),
        )

        module_metrics = ModuleMetrics(
            file_path="test.py",
            line_count=100,
            function_count=1,
            class_count=0,
            import_count=0,
            functions=[func_metrics],
        )

        source_code = "def complex_function():\n    pass"
        issues = analyzer.analyze("test.py", source_code, module_metrics)

        assert len(issues) > 0
        assert any(i.severity.value == "high" for i in issues)

    def test_long_function_detection(self):
        """Test detection of long functions."""
        analyzer = ComplexityAnalyzer()

        func_metrics = FunctionMetrics(
            name="long_function",
            file_path="test.py",
            line_number=1,
            line_count=150,
            complexity=ComplexityMetrics(cyclomatic_complexity=5),
        )

        module_metrics = ModuleMetrics(
            file_path="test.py",
            line_count=200,
            function_count=1,
            class_count=0,
            import_count=0,
            functions=[func_metrics],
        )

        source_code = "def long_function():\n    " + "\n    ".join(["pass"] * 150)
        issues = analyzer.analyze("test.py", source_code, module_metrics)

        assert len(issues) > 0
        assert any("long" in i.title.lower() for i in issues)


class TestArchitectureAnalyzer:
    """Tests for ArchitectureAnalyzer."""

    def test_god_class_detection(self):
        """Test detection of god classes."""
        analyzer = ArchitectureAnalyzer()

        from models.analysis import ClassMetrics

        class_metrics = ClassMetrics(
            name="GodClass",
            file_path="test.py",
            line_number=1,
            line_count=500,
            method_count=20,
            attribute_count=15,
        )

        module_metrics = ModuleMetrics(
            file_path="test.py",
            line_count=600,
            function_count=0,
            class_count=1,
            import_count=5,
            classes=[class_metrics],
        )

        source_code = "class GodClass:\n    pass"
        issues = analyzer.analyze("test.py", source_code, module_metrics)

        assert len(issues) > 0
        assert any("god" in i.title.lower() for i in issues)

    def test_tight_coupling_detection(self):
        """Test detection of tight coupling."""
        analyzer = ArchitectureAnalyzer()

        imports = [f"import module{i}" for i in range(20)]
        module_metrics = ModuleMetrics(
            file_path="test.py",
            line_count=100,
            function_count=0,
            class_count=0,
            import_count=20,
            imports=imports,
        )

        source_code = "\n".join(imports)
        issues = analyzer.analyze("test.py", source_code, module_metrics)

        assert len(issues) > 0
        assert any("coupling" in i.title.lower() for i in issues)


class TestMaintainabilityAnalyzer:
    """Tests for MaintainabilityAnalyzer."""

    def test_missing_docstring_detection(self):
        """Test detection of missing docstrings."""
        analyzer = MaintainabilityAnalyzer()

        func_metrics = FunctionMetrics(
            name="undocumented_function",
            file_path="test.py",
            line_number=1,
            line_count=15,
            complexity=ComplexityMetrics(cyclomatic_complexity=3),
            docstring_present=False,
        )

        module_metrics = ModuleMetrics(
            file_path="test.py",
            line_count=50,
            function_count=1,
            class_count=0,
            import_count=0,
            functions=[func_metrics],
        )

        source_code = "def undocumented_function():\n    pass"
        issues = analyzer.analyze("test.py", source_code, module_metrics)

        assert len(issues) > 0
        assert any("docstring" in i.title.lower() for i in issues)

