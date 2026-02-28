"""
Cypher query generator — converts extracted entities
into a parameterised Cypher query for Neo4j.

Supports three query patterns:
  1. Skills only
  2. Location only
  3. Skills + Location (combined)
"""

import logging

from models.query import CypherQuery, ExtractedEntities

logger = logging.getLogger(__name__)


class QueryGenerator:
    """Generates Cypher queries from extracted entities."""

    def generate(self, entities: ExtractedEntities) -> CypherQuery:
        """
        Build a Cypher query based on the extracted entities.

        Returns a CypherQuery with the query string, parameters,
        and a human-readable explanation.
        """
        has_skills = len(entities.skills) > 0
        has_location = len(entities.locations) > 0

        if has_skills and has_location:
            return self._skills_and_location(entities)
        elif has_skills:
            return self._skills_only(entities)
        elif has_location:
            return self._location_only(entities)
        else:
            return self._fallback(entities)

    # ── Query patterns ───────────────────────────────────────

    def _skills_only(self, entities: ExtractedEntities) -> CypherQuery:
        """Find jobs that require any of the given skills."""
        cypher = (
            "MATCH (j:Job)-[:REQUIRES]->(s:Skill) "
            "WHERE s.name IN $skills "
            "OPTIONAL MATCH (j)-[:LOCATED_IN]->(l:Location) "
            "RETURN DISTINCT j.id AS id, j.title AS title, "
            "j.description AS description, l.name AS location, "
            "collect(DISTINCT s.name) AS matched_skills "
            "ORDER BY size(collect(DISTINCT s.name)) DESC, j.title"
        )
        params = {"skills": entities.skills}
        explanation = f"Finding jobs that require any of {entities.skills}"

        logger.info("Generated skills-only query: %s", entities.skills)
        return CypherQuery(cypher=cypher, parameters=params, explanation=explanation)

    def _location_only(self, entities: ExtractedEntities) -> CypherQuery:
        """Find jobs in the given location."""
        location = entities.locations[0]  # use first matched location
        cypher = (
            "MATCH (j:Job)-[:LOCATED_IN]->(l:Location {name: $location}) "
            "OPTIONAL MATCH (j)-[:REQUIRES]->(s:Skill) "
            "RETURN j.id AS id, j.title AS title, "
            "j.description AS description, l.name AS location, "
            "collect(DISTINCT s.name) AS skills "
            "ORDER BY j.title"
        )
        params = {"location": location}
        explanation = f"Finding jobs located in {location}"

        logger.info("Generated location-only query: %s", location)
        return CypherQuery(cypher=cypher, parameters=params, explanation=explanation)

    def _skills_and_location(self, entities: ExtractedEntities) -> CypherQuery:
        """Find jobs matching both skills and location."""
        location = entities.locations[0]
        cypher = (
            "MATCH (j:Job)-[:REQUIRES]->(s:Skill), "
            "(j)-[:LOCATED_IN]->(l:Location {name: $location}) "
            "WHERE s.name IN $skills "
            "RETURN DISTINCT j.id AS id, j.title AS title, "
            "j.description AS description, l.name AS location, "
            "collect(DISTINCT s.name) AS matched_skills "
            "ORDER BY size(collect(DISTINCT s.name)) DESC, j.title"
        )
        params = {"skills": entities.skills, "location": location}
        explanation = (
            f"Finding jobs that require {entities.skills} in {location}"
        )

        logger.info("Generated combined query: skills=%s, location=%s",
                     entities.skills, location)
        return CypherQuery(cypher=cypher, parameters=params, explanation=explanation)

    def _fallback(self, entities: ExtractedEntities) -> CypherQuery:
        """No entities extracted — return all jobs."""
        cypher = (
            "MATCH (j:Job) "
            "OPTIONAL MATCH (j)-[:LOCATED_IN]->(l:Location) "
            "OPTIONAL MATCH (j)-[:REQUIRES]->(s:Skill) "
            "RETURN j.id AS id, j.title AS title, "
            "j.description AS description, l.name AS location, "
            "collect(DISTINCT s.name) AS skills "
            "ORDER BY j.title LIMIT 20"
        )
        explanation = (
            f"No specific skills or locations found in query "
            f"'{entities.raw_query}' — returning all jobs"
        )

        logger.info("Fallback query: no entities extracted")
        return CypherQuery(cypher=cypher, parameters={}, explanation=explanation)


# ── Module-level singleton ───────────────────────────────────
_generator_instance = QueryGenerator()


def get_query_generator() -> QueryGenerator:
    """Return the singleton QueryGenerator."""
    return _generator_instance
