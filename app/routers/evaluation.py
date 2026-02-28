"""
Evaluation router — IR metrics endpoint.

POST /api/v1/evaluate  — run evaluation benchmark with ground-truth
"""

import logging

from fastapi import APIRouter

from models.evaluation import (
    EvalQuery,
    EvalQueryResult,
    EvalRequest,
    EvalResponse,
)
from services.evaluation_service import evaluate_single
from services.retrieval_engine import get_retrieval_engine

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["Evaluation"])


@router.post(
    "/evaluate",
    response_model=EvalResponse,
    summary="Run IR evaluation with ground-truth labels",
    responses={
        200: {
            "description": "Evaluation completed",
            "content": {
                "application/json": {
                    "example": {
                        "k": 5,
                        "num_queries": 2,
                        "mean_precision": 0.6,
                        "mean_recall": 0.75,
                        "mean_ndcg": 0.72,
                        "per_query": [
                            {
                                "query": "python machine learning",
                                "precision_at_k": 0.6,
                                "recall_at_k": 0.75,
                                "ndcg_at_k": 0.72,
                                "retrieved_ids": [1, 6, 9, 13, 18],
                                "relevant_found": 3,
                            }
                        ],
                    }
                }
            },
        },
        422: {"description": "Validation error"},
    },
)
async def evaluate(request: EvalRequest):
    """
    Evaluate the search system using ground-truth relevance labels.

    Provide a set of queries with known relevant job IDs, and
    the system will compute Precision@K, Recall@K, and nDCG@K
    for each query plus aggregated mean metrics.

    This is useful for measuring how well the semantic expansion
    and hybrid retrieval perform compared to plain keyword search.
    """
    logger.info("Evaluation request: %d queries, k=%d", len(request.queries), request.k)
    engine = get_retrieval_engine()

    per_query_results: list[EvalQueryResult] = []
    total_p = 0.0
    total_r = 0.0
    total_ndcg = 0.0

    for eq in request.queries:
        # Run the hybrid search
        search_result = engine.search(query=eq.query, top_k=request.k)

        # Extract retrieved IDs (SearchResponse is a Pydantic model)
        retrieved_ids = [r.id for r in search_result.results]
        relevant_set = set(eq.relevant_ids)

        # Compute metrics
        metrics = evaluate_single(retrieved_ids, relevant_set, request.k)

        per_query_results.append(EvalQueryResult(
            query=eq.query,
            precision_at_k=metrics["precision_at_k"],
            recall_at_k=metrics["recall_at_k"],
            ndcg_at_k=metrics["ndcg_at_k"],
            retrieved_ids=metrics["retrieved_ids"],
            relevant_found=metrics["relevant_found"],
        ))
        total_p += metrics["precision_at_k"]
        total_r += metrics["recall_at_k"]
        total_ndcg += metrics["ndcg_at_k"]

    n = len(request.queries)
    return EvalResponse(
        k=request.k,
        num_queries=n,
        mean_precision=round(total_p / n, 4) if n > 0 else 0.0,
        mean_recall=round(total_r / n, 4) if n > 0 else 0.0,
        mean_ndcg=round(total_ndcg / n, 4) if n > 0 else 0.0,
        per_query=per_query_results,
    )
