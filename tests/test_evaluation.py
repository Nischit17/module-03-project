"""
Tests for Module 10 — IR Evaluation Metrics.

Covers:
  - Precision@K correctness
  - Recall@K correctness
  - DCG@K and nDCG@K correctness
  - Edge cases (empty, k=0, perfect ranking)
  - Evaluation API endpoint
"""

import math

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from services.evaluation_service import (
    dcg_at_k,
    evaluate_single,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
)


# ── Precision@K tests ────────────────────────────────────────

class TestPrecisionAtK:
    def test_all_relevant(self):
        """All top-K are relevant → P@K = 1.0."""
        retrieved = [1, 2, 3, 4, 5]
        relevant = {1, 2, 3, 4, 5}
        assert precision_at_k(retrieved, relevant, 5) == 1.0

    def test_none_relevant(self):
        """No top-K are relevant → P@K = 0.0."""
        retrieved = [10, 20, 30]
        relevant = {1, 2, 3}
        assert precision_at_k(retrieved, relevant, 3) == 0.0

    def test_partial_relevant(self):
        """2 of 5 relevant → P@5 = 0.4."""
        retrieved = [1, 10, 2, 20, 30]
        relevant = {1, 2, 3}
        assert precision_at_k(retrieved, relevant, 5) == pytest.approx(0.4)

    def test_k_less_than_retrieved(self):
        """P@3 on a longer list."""
        retrieved = [1, 2, 10, 20, 30]  # 1,2 relevant in top-3
        relevant = {1, 2, 3}
        assert precision_at_k(retrieved, relevant, 3) == pytest.approx(2 / 3)

    def test_k_zero(self):
        """K=0 should return 0."""
        assert precision_at_k([1, 2], {1}, 0) == 0.0


# ── Recall@K tests ───────────────────────────────────────────

class TestRecallAtK:
    def test_all_found(self):
        """All relevant docs in top-K → R@K = 1.0."""
        retrieved = [1, 2, 3, 10, 20]
        relevant = {1, 2, 3}
        assert recall_at_k(retrieved, relevant, 5) == 1.0

    def test_none_found(self):
        """No relevant docs in top-K → R@K = 0.0."""
        retrieved = [10, 20, 30]
        relevant = {1, 2, 3}
        assert recall_at_k(retrieved, relevant, 3) == 0.0

    def test_partial_found(self):
        """2 of 4 relevant found → R@K = 0.5."""
        retrieved = [1, 10, 2, 20, 30]
        relevant = {1, 2, 3, 4}
        assert recall_at_k(retrieved, relevant, 5) == 0.5

    def test_empty_relevant(self):
        """No relevant docs → R@K = 0.0."""
        assert recall_at_k([1, 2], set(), 2) == 0.0


# ── nDCG@K tests ─────────────────────────────────────────────

class TestNDCGAtK:
    def test_perfect_ranking(self):
        """Perfect ranking should give nDCG@K = 1.0."""
        retrieved = [1, 2, 3]
        relevant = {1, 2, 3}
        assert ndcg_at_k(retrieved, relevant, 3) == pytest.approx(1.0)

    def test_worst_ranking(self):
        """No relevant docs → nDCG@K = 0.0."""
        retrieved = [10, 20, 30]
        relevant = {1, 2, 3}
        assert ndcg_at_k(retrieved, relevant, 3) == 0.0

    def test_partial_ranking(self):
        """One relevant doc at position 1 of 3."""
        retrieved = [1, 10, 20]
        relevant = {1}
        # DCG = 1/log2(2) = 1.0, IDCG = 1/log2(2) = 1.0
        assert ndcg_at_k(retrieved, relevant, 3) == pytest.approx(1.0)

    def test_relevant_at_end(self):
        """Relevant doc at position 3 → lower nDCG."""
        retrieved = [10, 20, 1]
        relevant = {1}
        # DCG = 1/log2(4) = 0.5, IDCG = 1/log2(2) = 1.0
        expected = (1 / math.log2(4)) / (1 / math.log2(2))
        assert ndcg_at_k(retrieved, relevant, 3) == pytest.approx(expected)

    def test_empty_relevant(self):
        """No relevant docs → nDCG@K = 0.0."""
        assert ndcg_at_k([1, 2], set(), 2) == 0.0

    def test_k_zero(self):
        """K=0 should return 0."""
        assert ndcg_at_k([1, 2], {1}, 0) == 0.0


# ── DCG@K tests ──────────────────────────────────────────────

class TestDCGAtK:
    def test_basic_dcg(self):
        """DCG with all relevant: sum of 1/log2(i+2)."""
        retrieved = [1, 2, 3]
        relevant = {1, 2, 3}
        expected = 1/math.log2(2) + 1/math.log2(3) + 1/math.log2(4)
        assert dcg_at_k(retrieved, relevant, 3) == pytest.approx(expected)

    def test_dcg_with_gaps(self):
        """DCG with non-relevant docs in between."""
        retrieved = [1, 10, 2]
        relevant = {1, 2}
        expected = 1/math.log2(2) + 1/math.log2(4)  # positions 0 and 2
        assert dcg_at_k(retrieved, relevant, 3) == pytest.approx(expected)


# ── evaluate_single tests ────────────────────────────────────

class TestEvaluateSingle:
    def test_returns_all_metrics(self):
        """evaluate_single should return all metrics."""
        result = evaluate_single([1, 2, 3], {1, 2}, 3)
        assert "precision_at_k" in result
        assert "recall_at_k" in result
        assert "ndcg_at_k" in result
        assert "retrieved_ids" in result
        assert "relevant_found" in result

    def test_relevant_found_count(self):
        """relevant_found should count correctly."""
        result = evaluate_single([1, 10, 2, 20, 30], {1, 2, 3}, 5)
        assert result["relevant_found"] == 2


# ── API endpoint tests ───────────────────────────────────────

@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_evaluate_endpoint():
    """POST /api/v1/evaluate should return metrics."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/evaluate",
            json={
                "queries": [
                    {
                        "query": "python machine learning",
                        "relevant_ids": [1, 6, 9, 18],
                    },
                ],
                "k": 5,
            },
        )
    assert response.status_code == 200
    data = response.json()
    assert data["k"] == 5
    assert data["num_queries"] == 1
    assert "mean_precision" in data
    assert "mean_recall" in data
    assert "mean_ndcg" in data
    assert len(data["per_query"]) == 1


@pytest.mark.anyio
async def test_evaluate_endpoint_multiple_queries():
    """Evaluate should handle multiple queries."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/evaluate",
            json={
                "queries": [
                    {
                        "query": "python machine learning",
                        "relevant_ids": [1, 6, 9, 18],
                    },
                    {
                        "query": "data engineering spark",
                        "relevant_ids": [2, 12, 19],
                    },
                ],
                "k": 10,
            },
        )
    assert response.status_code == 200
    data = response.json()
    assert data["num_queries"] == 2
    assert len(data["per_query"]) == 2


@pytest.mark.anyio
async def test_evaluate_validation_error():
    """Empty queries should return 422."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/evaluate",
            json={"queries": [], "k": 5},
        )
    assert response.status_code == 422


@pytest.mark.anyio
async def test_evaluate_response_structure():
    """per_query results should have all required fields."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/evaluate",
            json={
                "queries": [
                    {
                        "query": "devops kubernetes",
                        "relevant_ids": [7, 11],
                    },
                ],
                "k": 5,
            },
        )
    data = response.json()
    pq = data["per_query"][0]
    assert "query" in pq
    assert "precision_at_k" in pq
    assert "recall_at_k" in pq
    assert "ndcg_at_k" in pq
    assert "retrieved_ids" in pq
    assert "relevant_found" in pq
    assert 0.0 <= pq["precision_at_k"] <= 1.0
    assert 0.0 <= pq["recall_at_k"] <= 1.0
    assert 0.0 <= pq["ndcg_at_k"] <= 1.0
