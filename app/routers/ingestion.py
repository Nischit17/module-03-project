"""
Ingestion router — real-time job data endpoints.

POST /api/v1/ingest        — ingest a single job
POST /api/v1/ingest/batch  — ingest multiple jobs
POST /api/v1/fetch         — pull live data from external API
"""

import logging

from fastapi import APIRouter

from models.ingestion import (
    BatchIngestResponse,
    FetchRequest,
    FetchResponse,
    JobIngestRequest,
    JobIngestResponse,
)
from services.ingestion_service import ingest_batch, ingest_job
from services.live_connector import fetch_jobs

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["Ingestion"])


@router.post(
    "/ingest",
    response_model=JobIngestResponse,
    summary="Ingest a single job posting in real-time",
    responses={
        200: {
            "description": "Job ingested successfully",
            "content": {
                "application/json": {
                    "example": {
                        "id": 21,
                        "title": "AI Research Engineer",
                        "status": "ingested",
                        "graph_updated": True,
                        "embeddings_updated": True,
                    }
                }
            },
        },
        422: {"description": "Validation error"},
    },
)
async def ingest_single(request: JobIngestRequest):
    """
    Ingest a single job posting into the system.

    The job is:
    1. Assigned a unique ID
    2. Added to the in-memory datastore
    3. Knowledge graph updated (if Neo4j is available)
    4. SBERT embeddings refreshed with any new skills
    5. Persisted to disk
    """
    logger.info("Ingest request: title=%s", request.title)
    result = ingest_job(request)
    return JobIngestResponse(
        id=result["id"],
        title=request.title,
        status="ingested",
        graph_updated=result["graph_updated"],
        embeddings_updated=result["embeddings_updated"],
    )


@router.post(
    "/ingest/batch",
    response_model=BatchIngestResponse,
    summary="Ingest multiple job postings at once",
)
async def ingest_multiple(requests: list[JobIngestRequest]):
    """
    Batch ingest multiple job postings.

    All jobs are ingested atomically and the knowledge graph
    and embeddings are updated once for the entire batch.
    """
    logger.info("Batch ingest request: %d jobs", len(requests))
    result = ingest_batch(requests)
    return BatchIngestResponse(
        ingested=len(result["ids"]),
        ids=result["ids"],
        graph_updated=result["graph_updated"],
        embeddings_updated=result["embeddings_updated"],
    )


@router.post(
    "/fetch",
    response_model=FetchResponse,
    summary="Fetch and ingest live data from external API",
    responses={
        200: {
            "description": "Jobs fetched and ingested",
            "content": {
                "application/json": {
                    "example": {
                        "source": "adzuna",
                        "fetched": 5,
                        "ingested": 5,
                        "ids": [21, 22, 23, 24, 25],
                    }
                }
            },
        },
    },
)
async def fetch_and_ingest(request: FetchRequest):
    """
    Pull live job data from an external API and ingest it.

    Uses the Adzuna Jobs API if API keys are configured
    (ADZUNA_APP_ID, ADZUNA_APP_KEY), otherwise returns
    realistic mock data.
    """
    logger.info("Fetch request: query=%s, count=%d", request.query, request.count)

    # Fetch from external source
    jobs = fetch_jobs(request.query, request.count)

    if not jobs:
        return FetchResponse(source="none", fetched=0, ingested=0, ids=[])

    # Ingest all fetched jobs
    result = ingest_batch(jobs)
    source = "adzuna" if __import__("os").environ.get("ADZUNA_APP_ID") else "mock"

    return FetchResponse(
        source=source,
        fetched=len(jobs),
        ingested=len(result["ids"]),
        ids=result["ids"],
    )
