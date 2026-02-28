"""
Ingestion service — handles real-time job ingestion.

Adds new jobs to the in-memory DataLoader, optionally
updates the Neo4j knowledge graph and SBERT embeddings,
and persists changes to disk.
"""

import logging
from typing import Optional

from models.job import JobSchema
from models.ingestion import JobIngestRequest
from services.data_loader import get_data_loader
from services.embedding_service import get_embedding_service

logger = logging.getLogger(__name__)


def ingest_job(
    request: JobIngestRequest,
    update_graph: bool = True,
    update_embeddings: bool = True,
    persist: bool = True,
) -> dict:
    """
    Ingest a single job into the system.

    Steps:
        1. Assign next available ID
        2. Add to in-memory DataLoader
        3. Optionally update Neo4j graph
        4. Optionally update SBERT embedding index
        5. Optionally persist to disk

    Returns:
        Dict with id, graph_updated, embeddings_updated status.
    """
    loader = get_data_loader()

    # 1. Assign ID
    new_id = loader.next_id()

    # 2. Create JobSchema and add
    job = JobSchema(
        id=new_id,
        title=request.title,
        description=request.description,
        skills=request.skills,
        location=request.location,
    )
    loader.add_job(job)
    logger.info("Ingested job id=%d: %s", new_id, request.title)

    # 3. Update Neo4j graph (if available)
    graph_updated = False
    if update_graph:
        graph_updated = _update_graph(job)

    # 4. Update SBERT embeddings
    embeddings_updated = False
    if update_embeddings:
        embeddings_updated = _update_embeddings(job.skills)

    # 5. Persist
    if persist:
        try:
            loader.persist()
        except Exception as exc:
            logger.warning("Failed to persist jobs: %s", exc)

    return {
        "id": new_id,
        "graph_updated": graph_updated,
        "embeddings_updated": embeddings_updated,
    }


def ingest_batch(
    requests: list[JobIngestRequest],
    update_graph: bool = True,
    update_embeddings: bool = True,
    persist: bool = True,
) -> dict:
    """
    Ingest multiple jobs at once.

    Returns:
        Dict with list of IDs (assigned), graph_updated,
        and embeddings_updated status.
    """
    loader = get_data_loader()
    ids: list[int] = []
    all_skills: list[str] = []

    for req in requests:
        new_id = loader.next_id()
        job = JobSchema(
            id=new_id,
            title=req.title,
            description=req.description,
            skills=req.skills,
            location=req.location,
        )
        loader.add_job(job)
        ids.append(new_id)
        all_skills.extend(req.skills)

    logger.info("Batch ingested %d jobs: ids=%s", len(ids), ids)

    # Update graph for all new jobs
    graph_updated = False
    if update_graph:
        for job_id in ids:
            job = loader.get_by_id(job_id)
            if job:
                graph_updated = _update_graph(job) or graph_updated

    # Update embeddings once for all new skills
    embeddings_updated = False
    if update_embeddings:
        embeddings_updated = _update_embeddings(all_skills)

    # Persist once
    if persist:
        try:
            loader.persist()
        except Exception as exc:
            logger.warning("Failed to persist jobs: %s", exc)

    return {
        "ids": ids,
        "graph_updated": graph_updated,
        "embeddings_updated": embeddings_updated,
    }


def _update_graph(job: JobSchema) -> bool:
    """Try to add a single job to the Neo4j graph."""
    try:
        from services.graph_service import get_graph_service

        svc = get_graph_service()
        if svc is None:
            logger.debug("Graph service not available — skipping graph update")
            return False

        with svc._driver.session() as session:
            # Create job node
            session.run(
                "MERGE (j:Job {id: $id}) "
                "SET j.title = $title, j.description = $desc",
                id=job.id,
                title=job.title,
                desc=job.description,
            )
            # Create location + relationship
            session.run(
                "MERGE (l:Location {name: $loc})",
                loc=job.location,
            )
            session.run(
                "MATCH (j:Job {id: $id}), (l:Location {name: $loc}) "
                "MERGE (j)-[:LOCATED_IN]->(l)",
                id=job.id,
                loc=job.location,
            )
            # Create skills + relationships
            for skill in job.skills:
                session.run("MERGE (s:Skill {name: $name})", name=skill.strip())
                session.run(
                    "MATCH (j:Job {id: $id}), (s:Skill {name: $skill}) "
                    "MERGE (j)-[:REQUIRES]->(s)",
                    id=job.id,
                    skill=skill.strip(),
                )

        logger.info("Graph updated with job id=%d", job.id)
        return True

    except Exception as exc:
        logger.warning("Failed to update graph for job id=%d: %s", job.id, exc)
        return False


def _update_embeddings(skills: list[str]) -> bool:
    """Try to add new skills to the SBERT embedding index."""
    try:
        svc = get_embedding_service()
        if svc is None:
            logger.debug("Embedding service not available — skipping")
            return False

        added = svc.add_skills(skills)
        if added > 0:
            logger.info("Added %d new skills to embedding index", added)
        return True

    except Exception as exc:
        logger.warning("Failed to update embeddings: %s", exc)
        return False
