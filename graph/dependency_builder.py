"""Builder for constructing dependency graphs from code analysis."""

import hashlib
from typing import List, Dict, Set, Optional
from models.analysis import ModuleMetrics, AnalysisResult
from models.dependency import (
    DependencyNode,
    DependencyEdge,
    DependencyGraph,
    NodeType,
    DependencyType,
)
from utils.logger import get_logger

logger = get_logger(__name__)


class DependencyGraphBuilder:
    """Builds dependency graphs from code analysis results."""

    def build_from_analysis(
        self, analysis_result: AnalysisResult
    ) -> DependencyGraph:
        """
        Build dependency graph from analysis result.

        Args:
            analysis_result: Analysis result containing modules and imports

        Returns:
            DependencyGraph
        """
        logger.info("Building dependency graph from analysis")

        nodes: List[DependencyNode] = []
        edges: List[DependencyEdge] = []

        # Create nodes for modules
        module_nodes: Dict[str, DependencyNode] = {}
        for module_metrics in analysis_result.modules:
            node = self._create_module_node(module_metrics)
            nodes.append(node)
            module_nodes[module_metrics.file_path] = node

        # Create nodes for classes and functions
        class_nodes: Dict[str, DependencyNode] = {}
        function_nodes: Dict[str, DependencyNode] = {}

        for module_metrics in analysis_result.modules:
            module_node = module_nodes[module_metrics.file_path]

            # Create class nodes
            for class_metrics in module_metrics.classes:
                class_node = self._create_class_node(class_metrics, module_node.id)
                nodes.append(class_node)
                class_nodes[class_node.id] = class_node

                # Create edge from module to class
                edges.append(
                    DependencyEdge(
                        source_id=module_node.id,
                        target_id=class_node.id,
                        dependency_type=DependencyType.DEPENDS_ON,
                        weight=1.0,
                    )
                )

            # Create function nodes
            for func_metrics in module_metrics.functions:
                func_node = self._create_function_node(func_metrics, module_node.id)
                nodes.append(func_node)
                function_nodes[func_node.id] = func_node

                # Create edge from module to function
                edges.append(
                    DependencyEdge(
                        source_id=module_node.id,
                        target_id=func_node.id,
                        dependency_type=DependencyType.DEPENDS_ON,
                        weight=1.0,
                    )
                )

        # Create edges for imports
        for module_metrics in analysis_result.modules:
            source_node = module_nodes.get(module_metrics.file_path)
            if not source_node:
                continue

            for import_stmt in module_metrics.imports:
                target_module_path = self._resolve_import_path(
                    import_stmt, analysis_result.modules
                )
                if target_module_path and target_module_path in module_nodes:
                    target_node = module_nodes[target_module_path]
                    edges.append(
                        DependencyEdge(
                            source_id=source_node.id,
                            target_id=target_node.id,
                            dependency_type=DependencyType.IMPORTS,
                            weight=1.0,
                        )
                    )

        logger.info(f"Built graph with {len(nodes)} nodes and {len(edges)} edges")
        return DependencyGraph(nodes=nodes, edges=edges)

    def _create_module_node(self, module_metrics: ModuleMetrics) -> DependencyNode:
        """
        Create a node for a module.

        Args:
            module_metrics: Module metrics

        Returns:
            DependencyNode
        """
        node_id = self._generate_node_id("module", module_metrics.file_path)
        return DependencyNode(
            id=node_id,
            name=self._extract_module_name(module_metrics.file_path),
            node_type=NodeType.MODULE,
            file_path=module_metrics.file_path,
            metadata={
                "line_count": module_metrics.line_count,
                "function_count": module_metrics.function_count,
                "class_count": module_metrics.class_count,
            },
        )

    def _create_class_node(
        self, class_metrics: "ClassMetrics", module_id: str
    ) -> DependencyNode:
        """
        Create a node for a class.

        Args:
            class_metrics: Class metrics
            module_id: Parent module node ID

        Returns:
            DependencyNode
        """
        node_id = self._generate_node_id(
            "class", f"{class_metrics.file_path}:{class_metrics.name}"
        )
        return DependencyNode(
            id=node_id,
            name=class_metrics.name,
            node_type=NodeType.CLASS,
            file_path=class_metrics.file_path,
            metadata={
                "line_number": class_metrics.line_number,
                "method_count": class_metrics.method_count,
                "attribute_count": class_metrics.attribute_count,
                "module_id": module_id,
            },
        )

    def _create_function_node(
        self, func_metrics: "FunctionMetrics", module_id: str
    ) -> DependencyNode:
        """
        Create a node for a function.

        Args:
            func_metrics: Function metrics
            module_id: Parent module node ID

        Returns:
            DependencyNode
        """
        node_id = self._generate_node_id(
            "function", f"{func_metrics.file_path}:{func_metrics.name}"
        )
        return DependencyNode(
            id=node_id,
            name=func_metrics.name,
            node_type=NodeType.FUNCTION,
            file_path=func_metrics.file_path,
            metadata={
                "line_number": func_metrics.line_number,
                "complexity": func_metrics.complexity.cyclomatic_complexity,
                "module_id": module_id,
            },
        )

    def _generate_node_id(self, node_type: str, identifier: str) -> str:
        """
        Generate a unique node ID.

        Args:
            node_type: Type of node
            identifier: Unique identifier

        Returns:
            Node ID
        """
        hash_input = f"{node_type}:{identifier}"
        hash_value = hashlib.md5(hash_input.encode()).hexdigest()[:12]
        return f"{node_type}_{hash_value}"

    def _extract_module_name(self, file_path: str) -> str:
        """
        Extract module name from file path.

        Args:
            file_path: File path

        Returns:
            Module name
        """
        import os
        name = os.path.basename(file_path)
        if name.endswith(".py"):
            name = name[:-3]
        return name

    def _resolve_import_path(
        self, import_stmt: str, modules: List[ModuleMetrics]
    ) -> Optional[str]:
        """
        Resolve import statement to module file path.

        Args:
            import_stmt: Import statement
            modules: List of available modules

        Returns:
            Resolved file path or None
        """
        # Simplified resolution - extract module name and find matching file
        import re
        match = re.match(r"(?:from\s+)?([^\s]+)\s+import", import_stmt)
        if not match:
            return None

        module_name = match.group(1)
        module_parts = module_name.split(".")

        # Try to find matching module
        for module in modules:
            file_name = self._extract_module_name(module.file_path)
            if file_name == module_parts[-1] or file_name == module_parts[0]:
                return module.file_path

        return None

