"""
Search API router.

Endpoints:
  POST /api/v1/search — hybrid search across all retrieval channels
"""

import logging

from fastapi import APIRouter

from models.retrieval import SearchRequest, SearchResponse
from services.retrieval_engine import get_retrieval_engine

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1",
    tags=["Search"],
)


@router.post(
    "/search",
    response_model=SearchResponse,
    summary="Hybrid search for jobs",
    responses={
        200: {"description": "Ranked job results with relevance scores"},
        422: {"description": "Invalid request (empty query, bad parameters)"},
    },
)
async def search_jobs(request: SearchRequest) -> SearchResponse:
    """
    Execute a hybrid search combining:
      - Keyword matching
      - Semantic similarity (SBERT)
      - Knowledge graph traversal (if Neo4j available)

    Returns ranked jobs with composite relevance scores
    and per-channel score breakdowns.
    """
    logger.info("Search request: query='%s', top_k=%d", request.query, request.top_k)

    engine = get_retrieval_engine()
    response = engine.search(
        query=request.query,
        top_k=request.top_k,
        min_score=request.min_score,
    )

    logger.info(
        "Search completed: %d results in %.1fms",
        response.total_results,
        response.elapsed_ms,
    )
    return response
