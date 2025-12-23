"""Dependency graph models."""

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Dict, Any


class DependencyType(str, Enum):
    """Types of dependencies."""

    IMPORTS = "imports"
    CALLS = "calls"
    INHERITS = "inherits"
    DEPENDS_ON = "depends_on"


class NodeType(str, Enum):
    """Types of nodes in the dependency graph."""

    MODULE = "module"
    CLASS = "class"
    FUNCTION = "function"
    SERVICE = "service"


@dataclass
class DependencyNode:
    """A node in the dependency graph."""

    id: str
    name: str
    node_type: NodeType
    file_path: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "node_type": self.node_type.value,
            "file_path": self.file_path,
            "metadata": self.metadata,
        }


@dataclass
class DependencyEdge:
    """An edge in the dependency graph."""

    source_id: str
    target_id: str
    dependency_type: DependencyType
    weight: float = 1.0  # Strength of dependency
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "source_id": self.source_id,
            "target_id": self.target_id,
            "dependency_type": self.dependency_type.value,
            "weight": self.weight,
            "metadata": self.metadata,
        }


@dataclass
class DependencyGraph:
    """Complete dependency graph representation."""

    nodes: List[DependencyNode] = field(default_factory=list)
    edges: List[DependencyEdge] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "nodes": [n.to_dict() for n in self.nodes],
            "edges": [e.to_dict() for e in self.edges],
            "statistics": {
                "total_nodes": len(self.nodes),
                "total_edges": len(self.edges),
                "node_types": self._count_node_types(),
                "edge_types": self._count_edge_types(),
            },
        }

    def _count_node_types(self) -> Dict[str, int]:
        """Count nodes by type."""
        counts: Dict[str, int] = {}
        for node in self.nodes:
            node_type = node.node_type.value
            counts[node_type] = counts.get(node_type, 0) + 1
        return counts

    def _count_edge_types(self) -> Dict[str, int]:
        """Count edges by type."""
        counts: Dict[str, int] = {}
        for edge in self.edges:
            edge_type = edge.dependency_type.value
            counts[edge_type] = counts.get(edge_type, 0) + 1
        return counts

