"""Neo4j database client for dependency graph storage."""

from typing import List, Dict, Any, Optional
from neo4j import GraphDatabase, Driver, Session
from models.dependency import DependencyNode, DependencyEdge, NodeType, DependencyType
from utils.logger import get_logger

logger = get_logger(__name__)


class Neo4jClient:
    """Client for interacting with Neo4j graph database."""

    def __init__(
        self,
        uri: str = "bolt://localhost:7687",
        user: str = "neo4j",
        password: str = "password",
    ):
        """
        Initialize Neo4j client.

        Args:
            uri: Neo4j connection URI
            user: Username
            password: Password
        """
        self.uri = uri
        self.user = user
        self.password = password
        self.driver: Optional[Driver] = None

    def connect(self) -> bool:
        """
        Connect to Neo4j database.

        Returns:
            True if connection successful
        """
        try:
            self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
            # Verify connection
            with self.driver.session() as session:
                session.run("RETURN 1")
            logger.info(f"Connected to Neo4j at {self.uri}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to Neo4j: {e}")
            return False

    def close(self) -> None:
        """Close Neo4j connection."""
        if self.driver:
            self.driver.close()
            logger.info("Closed Neo4j connection")

    def initialize_schema(self) -> bool:
        """
        Initialize database schema (constraints and indexes).

        Returns:
            True if successful
        """
        if not self.driver:
            logger.error("Not connected to Neo4j")
            return False

        try:
            with self.driver.session() as session:
                # Create constraints
                session.run(
                    """
                    CREATE CONSTRAINT node_id IF NOT EXISTS
                    FOR (n:Node) REQUIRE n.id IS UNIQUE
                    """
                )

                # Create indexes
                session.run(
                    """
                    CREATE INDEX node_type IF NOT EXISTS
                    FOR (n:Node) ON (n.type)
                    """
                )

                session.run(
                    """
                    CREATE INDEX node_name IF NOT EXISTS
                    FOR (n:Node) ON (n.name)
                    """
                )

                logger.info("Neo4j schema initialized")
                return True
        except Exception as e:
            logger.error(f"Failed to initialize schema: {e}")
            return False

    def upsert_node(self, node: DependencyNode) -> bool:
        """
        Upsert a node in the graph.

        Args:
            node: Dependency node

        Returns:
            True if successful
        """
        if not self.driver:
            return False

        try:
            with self.driver.session() as session:
                query = """
                MERGE (n:Node {id: $id})
                SET n.name = $name,
                    n.type = $type,
                    n.file_path = $file_path,
                    n.metadata = $metadata
                RETURN n
                """
                session.run(
                    query,
                    id=node.id,
                    name=node.name,
                    type=node.node_type.value,
                    file_path=node.file_path,
                    metadata=node.metadata,
                )
                return True
        except Exception as e:
            logger.error(f"Failed to upsert node {node.id}: {e}")
            return False

    def upsert_edge(self, edge: DependencyEdge) -> bool:
        """
        Upsert an edge in the graph.

        Args:
            edge: Dependency edge

        Returns:
            True if successful
        """
        if not self.driver:
            return False

        try:
            with self.driver.session() as session:
                query = """
                MATCH (source:Node {id: $source_id})
                MATCH (target:Node {id: $target_id})
                MERGE (source)-[r:DEPENDS_ON {
                    type: $dep_type
                }]->(target)
                SET r.weight = $weight,
                    r.metadata = $metadata
                RETURN r
                """
                session.run(
                    query,
                    source_id=edge.source_id,
                    target_id=edge.target_id,
                    dep_type=edge.dependency_type.value,
                    weight=edge.weight,
                    metadata=edge.metadata,
                )
                return True
        except Exception as e:
            logger.error(f"Failed to upsert edge {edge.source_id}->{edge.target_id}: {e}")
            return False

    def upsert_nodes_batch(self, nodes: List[DependencyNode]) -> int:
        """
        Upsert multiple nodes in batch.

        Args:
            nodes: List of nodes

        Returns:
            Number of nodes successfully upserted
        """
        if not self.driver:
            return 0

        count = 0
        try:
            with self.driver.session() as session:
                query = """
                UNWIND $nodes AS node
                MERGE (n:Node {id: node.id})
                SET n.name = node.name,
                    n.type = node.type,
                    n.file_path = node.file_path,
                    n.metadata = node.metadata
                """
                node_data = [
                    {
                        "id": n.id,
                        "name": n.name,
                        "type": n.node_type.value,
                        "file_path": n.file_path,
                        "metadata": n.metadata,
                    }
                    for n in nodes
                ]
                result = session.run(query, nodes=node_data)
                count = len(nodes)
                logger.info(f"Upserted {count} nodes")
        except Exception as e:
            logger.error(f"Failed to upsert nodes batch: {e}")

        return count

    def upsert_edges_batch(self, edges: List[DependencyEdge]) -> int:
        """
        Upsert multiple edges in batch.

        Args:
            edges: List of edges

        Returns:
            Number of edges successfully upserted
        """
        if not self.driver:
            return 0

        count = 0
        try:
            with self.driver.session() as session:
                query = """
                UNWIND $edges AS edge
                MATCH (source:Node {id: edge.source_id})
                MATCH (target:Node {id: edge.target_id})
                MERGE (source)-[r:DEPENDS_ON {
                    type: edge.dep_type
                }]->(target)
                SET r.weight = edge.weight,
                    r.metadata = edge.metadata
                """
                edge_data = [
                    {
                        "source_id": e.source_id,
                        "target_id": e.target_id,
                        "dep_type": e.dependency_type.value,
                        "weight": e.weight,
                        "metadata": e.metadata,
                    }
                    for e in edges
                ]
                result = session.run(query, edges=edge_data)
                count = len(edges)
                logger.info(f"Upserted {count} edges")
        except Exception as e:
            logger.error(f"Failed to upsert edges batch: {e}")

        return count

    def get_top_coupled_modules(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get modules with the most dependencies.

        Args:
            limit: Maximum number of results

        Returns:
            List of module dictionaries with dependency counts
        """
        if not self.driver:
            return []

        try:
            with self.driver.session() as session:
                query = """
                MATCH (n:Node {type: 'module'})-[r:DEPENDS_ON]->()
                WITH n, count(r) AS dependency_count
                ORDER BY dependency_count DESC
                LIMIT $limit
                RETURN n.id AS id, n.name AS name, n.file_path AS file_path, dependency_count
                """
                result = session.run(query, limit=limit)
                return [dict(record) for record in result]
        except Exception as e:
            logger.error(f"Failed to get top coupled modules: {e}")
            return []

    def detect_circular_dependencies(self) -> List[List[str]]:
        """
        Detect circular dependencies in the graph.

        Returns:
            List of cycles (each cycle is a list of node IDs)
        """
        if not self.driver:
            return []

        try:
            with self.driver.session() as session:
                query = """
                MATCH path = (n:Node)-[:DEPENDS_ON*2..10]->(n)
                WHERE ALL(r IN relationships(path) WHERE r.type = 'imports')
                RETURN [node IN nodes(path) | node.id] AS cycle
                LIMIT 50
                """
                result = session.run(query)
                cycles = [record["cycle"] for record in result]
                # Deduplicate cycles
                unique_cycles = []
                seen = set()
                for cycle in cycles:
                    cycle_tuple = tuple(sorted(cycle))
                    if cycle_tuple not in seen:
                        seen.add(cycle_tuple)
                        unique_cycles.append(cycle)
                return unique_cycles
        except Exception as e:
            logger.error(f"Failed to detect circular dependencies: {e}")
            return []

    def get_high_impact_nodes(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get nodes with high impact (many incoming and outgoing dependencies).

        Args:
            limit: Maximum number of results

        Returns:
            List of high-impact nodes
        """
        if not self.driver:
            return []

        try:
            with self.driver.session() as session:
                query = """
                MATCH (n:Node)
                OPTIONAL MATCH (n)-[out:DEPENDS_ON]->()
                OPTIONAL MATCH ()-[in:DEPENDS_ON]->(n)
                WITH n, count(DISTINCT out) AS out_degree, count(DISTINCT in) AS in_degree
                WHERE out_degree > 0 OR in_degree > 0
                WITH n, out_degree, in_degree, (out_degree + in_degree) AS total_degree
                ORDER BY total_degree DESC
                LIMIT $limit
                RETURN n.id AS id, n.name AS name, n.type AS type, 
                       n.file_path AS file_path, out_degree, in_degree, total_degree
                """
                result = session.run(query, limit=limit)
                return [dict(record) for record in result]
        except Exception as e:
            logger.error(f"Failed to get high impact nodes: {e}")
            return []

    def get_graph_summary(self) -> Dict[str, Any]:
        """
        Get summary statistics of the dependency graph.

        Returns:
            Dictionary with graph statistics
        """
        if not self.driver:
            return {}

        try:
            with self.driver.session() as session:
                # Node count
                node_count_query = "MATCH (n:Node) RETURN count(n) AS count"
                node_result = session.run(node_count_query)
                node_count = node_result.single()["count"]

                # Edge count
                edge_count_query = "MATCH ()-[r:DEPENDS_ON]->() RETURN count(r) AS count"
                edge_result = session.run(edge_count_query)
                edge_count = edge_result.single()["count"]

                # Node types
                node_types_query = """
                MATCH (n:Node)
                RETURN n.type AS type, count(n) AS count
                """
                node_types_result = session.run(node_types_query)
                node_types = {record["type"]: record["count"] for record in node_types_result}

                return {
                    "total_nodes": node_count,
                    "total_edges": edge_count,
                    "node_types": node_types,
                }
        except Exception as e:
            logger.error(f"Failed to get graph summary: {e}")
            return {}

    def clear_graph(self) -> bool:
        """
        Clear all nodes and edges from the graph.

        Returns:
            True if successful
        """
        if not self.driver:
            return False

        try:
            with self.driver.session() as session:
                session.run("MATCH (n) DETACH DELETE n")
                logger.info("Cleared Neo4j graph")
                return True
        except Exception as e:
            logger.error(f"Failed to clear graph: {e}")
            return False

