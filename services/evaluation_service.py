"""
Evaluation service — computes Information Retrieval metrics.

Metrics:
  - Precision@K: fraction of top-K results that are relevant
  - Recall@K: fraction of relevant docs found in top-K
  - nDCG@K: normalized discounted cumulative gain

All metrics require ground-truth relevant document IDs.
"""

import logging
import math
from typing import Any

logger = logging.getLogger(__name__)


def precision_at_k(
    retrieved_ids: list[int],
    relevant_ids: set[int],
    k: int,
) -> float:
    """
    Compute Precision@K.

    P@K = (# relevant in top-K) / K
    """
    if k <= 0:
        return 0.0
    top_k = retrieved_ids[:k]
    relevant_found = sum(1 for doc_id in top_k if doc_id in relevant_ids)
    return relevant_found / k


def recall_at_k(
    retrieved_ids: list[int],
    relevant_ids: set[int],
    k: int,
) -> float:
    """
    Compute Recall@K.

    R@K = (# relevant in top-K) / (# total relevant)
    """
    if not relevant_ids or k <= 0:
        return 0.0
    top_k = retrieved_ids[:k]
    relevant_found = sum(1 for doc_id in top_k if doc_id in relevant_ids)
    return relevant_found / len(relevant_ids)


def dcg_at_k(
    retrieved_ids: list[int],
    relevant_ids: set[int],
    k: int,
) -> float:
    """
    Compute Discounted Cumulative Gain@K.

    DCG@K = Σ (rel_i / log2(i + 2))  for i in 0..K-1
    where rel_i = 1 if doc is relevant, 0 otherwise.
    """
    if k <= 0:
        return 0.0
    top_k = retrieved_ids[:k]
    dcg = 0.0
    for i, doc_id in enumerate(top_k):
        if doc_id in relevant_ids:
            dcg += 1.0 / math.log2(i + 2)  # i+2 because log2(1)=0
    return dcg


def ndcg_at_k(
    retrieved_ids: list[int],
    relevant_ids: set[int],
    k: int,
) -> float:
    """
    Compute Normalized DCG@K.

    nDCG@K = DCG@K / IDCG@K
    where IDCG@K is the DCG of the ideal ranking.
    """
    if not relevant_ids or k <= 0:
        return 0.0

    actual_dcg = dcg_at_k(retrieved_ids, relevant_ids, k)

    # Ideal DCG: all relevant docs at the top
    ideal_k = min(k, len(relevant_ids))
    ideal_dcg = sum(1.0 / math.log2(i + 2) for i in range(ideal_k))

    if ideal_dcg == 0:
        return 0.0

    return actual_dcg / ideal_dcg


def evaluate_single(
    retrieved_ids: list[int],
    relevant_ids: set[int],
    k: int,
) -> dict[str, Any]:
    """Compute all metrics for a single query."""
    pak = precision_at_k(retrieved_ids, relevant_ids, k)
    rak = recall_at_k(retrieved_ids, relevant_ids, k)
    ndcg = ndcg_at_k(retrieved_ids, relevant_ids, k)
    relevant_found = sum(1 for doc_id in retrieved_ids[:k] if doc_id in relevant_ids)

    return {
        "precision_at_k": round(pak, 4),
        "recall_at_k": round(rak, 4),
        "ndcg_at_k": round(ndcg, 4),
        "retrieved_ids": retrieved_ids[:k],
        "relevant_found": relevant_found,
    }


def evaluate_batch(
    queries_with_ground_truth: list[dict],
    search_fn,
    k: int = 10,
) -> dict[str, Any]:
    """
    Run evaluation across multiple queries.

    Args:
        queries_with_ground_truth: List of dicts with 'query' and 'relevant_ids'.
        search_fn: Callable that takes (query, top_k) and returns search results.
        k: Cutoff for @K metrics.

    Returns:
        Dict with per-query results and mean metrics.
    """
    per_query_results = []
    total_p = 0.0
    total_r = 0.0
    total_ndcg = 0.0

    for item in queries_with_ground_truth:
        query = item["query"]
        relevant = set(item["relevant_ids"])

        # Run search
        search_result = search_fn(query, k)

        # Extract IDs from search results
        retrieved_ids = [r["id"] for r in search_result.get("results", [])]

        # Compute metrics
        metrics = evaluate_single(retrieved_ids, relevant, k)
        metrics["query"] = query

        per_query_results.append(metrics)
        total_p += metrics["precision_at_k"]
        total_r += metrics["recall_at_k"]
        total_ndcg += metrics["ndcg_at_k"]

    n = len(queries_with_ground_truth)
    return {
        "k": k,
        "num_queries": n,
        "mean_precision": round(total_p / n, 4) if n > 0 else 0.0,
        "mean_recall": round(total_r / n, 4) if n > 0 else 0.0,
        "mean_ndcg": round(total_ndcg / n, 4) if n > 0 else 0.0,
        "per_query": per_query_results,
    }
