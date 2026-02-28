"""
Graph seeder — populates the Neo4j knowledge graph
from the static jobs dataset.

Creates:
  - Skill nodes  (unique by name)
  - Job nodes    (unique by id)
  - Location nodes (unique by name)
  - (Job)-[:REQUIRES]->(Skill) relationships
  - (Job)-[:LOCATED_IN]->(Location) relationships
  - (Skill)-[:RELATED_TO]->(Skill) for co-occurring skills

Run standalone:
    python3 -m services.graph_seeder
"""

import json
import logging
from collections import defaultdict
from itertools import combinations
from pathlib import Path

from app.config import get_settings
from services.graph_service import GraphService

logger = logging.getLogger(__name__)

# ── Dataset path ─────────────────────────────────────────────
_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "jobs.json"


def _load_jobs(path: Path = _DATA_PATH) -> list[dict]:
    """Read the raw job dataset."""
    logger.info("Reading dataset from %s", path)
    return json.loads(path.read_text(encoding="utf-8"))


def _build_cooccurrence(jobs: list[dict], min_count: int = 2) -> list[tuple[str, str, int]]:
    """
    Find skill pairs that appear together in >= min_count jobs.

    Returns:
        List of (skill_a, skill_b, count) tuples.
    """
    pair_counts: dict[tuple[str, str], int] = defaultdict(int)
    for job in jobs:
        skills = sorted(set(s.strip() for s in job["skills"]))
        for a, b in combinations(skills, 2):
            pair_counts[(a, b)] += 1

    return [
        (a, b, count)
        for (a, b), count in pair_counts.items()
        if count >= min_count
    ]


def seed_graph(service: GraphService, data_path: Path = _DATA_PATH) -> dict[str, int]:
    """
    Populate the Neo4j graph from the jobs dataset.

    Steps:
        1. Clear existing data
        2. Create constraints (idempotent)
        3. Create Skill, Job, Location nodes
        4. Create REQUIRES and LOCATED_IN relationships
        5. Create RELATED_TO relationships from co-occurrence

    Returns:
        Dict with counts of created entities.
    """
    jobs = _load_jobs(data_path)
    stats = {"skills": 0, "jobs": 0, "locations": 0, "requires": 0, "located_in": 0, "related_to": 0}

    with service._driver.session() as session:
        # 1. Clear
        logger.info("Clearing existing graph data")
        session.run("MATCH (n) DETACH DELETE n")

        # 2. Constraints (idempotent)
        logger.info("Creating constraints")
        session.run(
            "CREATE CONSTRAINT IF NOT EXISTS "
            "FOR (s:Skill) REQUIRE s.name IS UNIQUE"
        )
        session.run(
            "CREATE CONSTRAINT IF NOT EXISTS "
            "FOR (j:Job) REQUIRE j.id IS UNIQUE"
        )
        session.run(
            "CREATE CONSTRAINT IF NOT EXISTS "
            "FOR (l:Location) REQUIRE l.name IS UNIQUE"
        )

        # 3 & 4. Nodes + relationships
        all_skills: set[str] = set()
        all_locations: set[str] = set()

        for job in jobs:
            # Job node
            session.run(
                "MERGE (j:Job {id: $id}) "
                "SET j.title = $title, j.description = $description",
                id=job["id"],
                title=job["title"],
                description=job["description"],
            )
            stats["jobs"] += 1

            # Location
            location = job["location"].strip()
            if location and location not in all_locations:
                session.run("MERGE (l:Location {name: $name})", name=location)
                all_locations.add(location)
                stats["locations"] += 1

            # LOCATED_IN
            session.run(
                "MATCH (j:Job {id: $id}), (l:Location {name: $loc}) "
                "MERGE (j)-[:LOCATED_IN]->(l)",
                id=job["id"],
                loc=location,
            )
            stats["located_in"] += 1

            # Skills + REQUIRES
            for skill in job["skills"]:
                skill = skill.strip()
                if skill not in all_skills:
                    session.run("MERGE (s:Skill {name: $name})", name=skill)
                    all_skills.add(skill)
                    stats["skills"] += 1

                session.run(
                    "MATCH (j:Job {id: $id}), (s:Skill {name: $skill}) "
                    "MERGE (j)-[:REQUIRES]->(s)",
                    id=job["id"],
                    skill=skill,
                )
                stats["requires"] += 1

        # 5. RELATED_TO from co-occurrence
        cooccurrences = _build_cooccurrence(jobs)
        logger.info("Creating %d RELATED_TO edges", len(cooccurrences))
        for skill_a, skill_b, weight in cooccurrences:
            session.run(
                "MATCH (a:Skill {name: $a}), (b:Skill {name: $b}) "
                "MERGE (a)-[r:RELATED_TO]-(b) "
                "SET r.weight = $weight",
                a=skill_a,
                b=skill_b,
                weight=weight,
            )
            stats["related_to"] += 1

    logger.info("Seeding complete: %s", stats)
    return stats


# ── CLI entry-point ──────────────────────────────────────────
if __name__ == "__main__":
    logging.basicConfig(
        level="INFO",
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    )

    settings = get_settings()
    svc = GraphService(settings.NEO4J_URI, settings.NEO4J_USER, settings.NEO4J_PASSWORD)
    svc.connect()

    try:
        result = seed_graph(svc)
        print("\n✅  Graph seeded successfully!")
        print(f"   Skills:      {result['skills']}")
        print(f"   Jobs:        {result['jobs']}")
        print(f"   Locations:   {result['locations']}")
        print(f"   REQUIRES:    {result['requires']}")
        print(f"   LOCATED_IN:  {result['located_in']}")
        print(f"   RELATED_TO:  {result['related_to']}")
    finally:
        svc.close()
