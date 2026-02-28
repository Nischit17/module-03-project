"""
Graph service — wraps the Neo4j driver and provides
query methods for the knowledge graph.

Usage:
    service = GraphService(uri, user, password)
    service.connect()
    related = service.get_related_skills("Python")
    service.close()
"""

import logging
from typing import Any, Optional

from neo4j import GraphDatabase

logger = logging.getLogger(__name__)


class GraphService:
    """
    Manages Neo4j connectivity and exposes knowledge-graph
    query helpers.
    """

    def __init__(self, uri: str, user: str, password: str) -> None:
        self._uri = uri
        self._user = user
        self._password = password
        self._driver = None

    # ── Connection lifecycle ─────────────────────────────────

    def connect(self) -> None:
        """Open a driver connection to Neo4j."""
        logger.info("Connecting to Neo4j at %s", self._uri)
        self._driver = GraphDatabase.driver(
            self._uri, auth=(self._user, self._password)
        )
        # Verify connectivity
        self._driver.verify_connectivity()
        logger.info("Neo4j connection established")

    def close(self) -> None:
        """Close the driver connection."""
        if self._driver:
            self._driver.close()
            logger.info("Neo4j connection closed")

    # ── Query helpers ────────────────────────────────────────

    def get_related_skills(self, skill_name: str) -> list[dict[str, Any]]:
        """
        Find skills related to the given skill via
        RELATED_TO relationships.

        Returns:
            List of dicts: [{"name": "...", "score": N}, ...]
            where score = number of co-occurrence links.
        """
        query = """
        MATCH (s:Skill {name: $skill_name})-[r:RELATED_TO]-(related:Skill)
        RETURN related.name AS name, r.weight AS score
        ORDER BY r.weight DESC
        """
        return self._run_read_query(query, skill_name=skill_name)

    def get_jobs_for_skill(self, skill_name: str) -> list[dict[str, Any]]:
        """
        Find jobs that require the given skill.

        Returns:
            List of dicts: [{"id": N, "title": "...", "location": "..."}, ...]
        """
        query = """
        MATCH (j:Job)-[:REQUIRES]->(s:Skill {name: $skill_name})
        OPTIONAL MATCH (j)-[:LOCATED_IN]->(l:Location)
        RETURN j.id AS id, j.title AS title, l.name AS location
        ORDER BY j.title
        """
        return self._run_read_query(query, skill_name=skill_name)

    def get_skill_graph(self, skill_name: str) -> dict[str, Any]:
        """
        Return a full neighbourhood view for a skill:
          - related skills
          - jobs requiring this skill
        """
        return {
            "skill": skill_name,
            "related_skills": self.get_related_skills(skill_name),
            "jobs": self.get_jobs_for_skill(skill_name),
        }

    def get_all_skills(self) -> list[str]:
        """Return all skill names in the graph."""
        query = "MATCH (s:Skill) RETURN s.name AS name ORDER BY s.name"
        records = self._run_read_query(query)
        return [r["name"] for r in records]

    def get_graph_stats(self) -> dict[str, int]:
        """Return node and relationship counts."""
        query = """
        MATCH (n)
        WITH labels(n) AS lbls, count(*) AS cnt
        UNWIND lbls AS label
        RETURN label, sum(cnt) AS count
        """
        records = self._run_read_query(query)
        stats = {r["label"]: r["count"] for r in records}

        # Count relationships
        rel_query = "MATCH ()-[r]->() RETURN type(r) AS type, count(r) AS count"
        rel_records = self._run_read_query(rel_query)
        for r in rel_records:
            stats[f"rel_{r['type']}"] = r["count"]

        return stats

    # ── Internal ─────────────────────────────────────────────

    def _run_read_query(
        self, query: str, **params: Any
    ) -> list[dict[str, Any]]:
        """Execute a read transaction and return results as dicts."""
        if not self._driver:
            raise RuntimeError("GraphService is not connected. Call connect() first.")

        with self._driver.session() as session:
            result = session.run(query, **params)
            return [record.data() for record in result]


# ── Module-level singleton ───────────────────────────────────
_graph_service_instance: Optional[GraphService] = None


def get_graph_service() -> Optional[GraphService]:
    """Return the singleton GraphService (may be None if not initialised)."""
    return _graph_service_instance


def init_graph_service(uri: str, user: str, password: str) -> GraphService:
    """Create, connect, and cache the singleton GraphService."""
    global _graph_service_instance
    service = GraphService(uri, user, password)
    service.connect()
    _graph_service_instance = service
    return service


def close_graph_service() -> None:
    """Close and discard the singleton GraphService."""
    global _graph_service_instance
    if _graph_service_instance:
        _graph_service_instance.close()
        _graph_service_instance = None
