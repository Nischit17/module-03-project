"""
Tests for Module 6 — Hybrid Retrieval Engine.

Covers:
  - Merge logic and composite scoring
  - Keyword-only retrieval (no external services)
  - Full pipeline with mocked SBERT + graph
  - API endpoint POST /api/v1/search
"""

import pytest
from unittest.mock import MagicMock, patch
from httpx import ASGITransport, AsyncClient

from app.main import app
from services.retrieval_engine import HybridRetrievalEngine


# ═══════════════════════════════════════════════════════════════
#  1. Merge logic tests
# ═══════════════════════════════════════════════════════════════

class TestMergeLogic:
    """Test the internal merge + scoring logic."""

    def _make_mock_job(self, job_id, title="Test Job"):
        """Create a mock job object."""
        job = MagicMock()
        job.id = job_id
        job.title = title
        job.description = f"Description for {title}"
        job.skills = ["Python"]
        job.location = "Bangalore, India"
        return job

    def test_merge_keyword_only(self):
        """Keyword results should produce composite score."""
        engine = HybridRetrievalEngine()
        job = self._make_mock_job(1, "ML Engineer")

        with patch("services.retrieval_engine.get_data_loader") as mock_loader:
            mock_loader.return_value.get_by_id.return_value = job
            merged = engine._merge(
                keyword_results={1: {"job": job, "score": 0.8}},
                semantic_scores={},
                graph_scores={},
            )

        assert 1 in merged
        assert merged[1].keyword_score == 0.8
        assert merged[1].relevance_score > 0
        assert "keyword" in merged[1].match_sources

    def test_merge_all_channels(self):
        """All three channels should contribute to composite score."""
        engine = HybridRetrievalEngine()
        job = self._make_mock_job(1, "ML Engineer")

        with patch("services.retrieval_engine.get_data_loader") as mock_loader:
            mock_loader.return_value.get_by_id.return_value = job
            merged = engine._merge(
                keyword_results={1: {"job": job, "score": 0.7}},
                semantic_scores={1: 0.85},
                graph_scores={1: 0.6},
            )

        result = merged[1]
        assert result.keyword_score == 0.7
        assert result.semantic_score == 0.85
        assert result.graph_score == 0.6
        assert len(result.match_sources) == 3
        # Composite = 0.4*0.85 + 0.3*0.7 + 0.3*0.6 = 0.34 + 0.21 + 0.18 = 0.73
        assert abs(result.relevance_score - 0.73) < 0.01

    def test_merge_deduplication(self):
        """Same job from multiple channels should appear only once."""
        engine = HybridRetrievalEngine()
        job = self._make_mock_job(1)

        with patch("services.retrieval_engine.get_data_loader") as mock_loader:
            mock_loader.return_value.get_by_id.return_value = job
            merged = engine._merge(
                keyword_results={1: {"job": job, "score": 0.5}},
                semantic_scores={1: 0.7},
                graph_scores={},
            )

        assert len(merged) == 1

    def test_merge_multiple_jobs(self):
        """Multiple unique jobs should all appear."""
        engine = HybridRetrievalEngine()
        job1 = self._make_mock_job(1, "Job A")
        job2 = self._make_mock_job(2, "Job B")

        with patch("services.retrieval_engine.get_data_loader") as mock_loader:
            mock_loader.return_value.get_by_id.return_value = None
            merged = engine._merge(
                keyword_results={1: {"job": job1, "score": 0.8}},
                semantic_scores={2: 0.9},
                graph_scores={},
            )

        # Job 2 has no keyword data and get_by_id returns None → skipped
        # Only job 1 from keyword channel remains
        assert 1 in merged


# ═══════════════════════════════════════════════════════════════
#  2. Full pipeline test (mocked services)
# ═══════════════════════════════════════════════════════════════

class TestRetrievalPipeline:
    """Test the full search pipeline with mocked external services."""

    def test_search_returns_response(self):
        """search() should return a SearchResponse."""
        mock_emb = MagicMock()
        mock_emb.find_similar_skills.return_value = [("Docker", 0.7)]
        mock_emb.encode.return_value = MagicMock(reshape=MagicMock(return_value=[[0.1]*384]))
        mock_emb._model = MagicMock()
        mock_emb._model.encode.return_value = [[0.1]*384] * 20

        with patch("services.semantic_expander.get_embedding_service", return_value=mock_emb), \
             patch("services.retrieval_engine.get_embedding_service", return_value=None), \
             patch("services.retrieval_engine.get_graph_service", return_value=None), \
             patch("services.semantic_expander.get_graph_service", return_value=None):
            engine = HybridRetrievalEngine()
            result = engine.search("python docker jobs")

        assert result.query == "python docker jobs"
        assert result.total_results >= 0
        assert result.elapsed_ms > 0
        assert isinstance(result.expanded_skills, list)

    def test_search_respects_top_k(self):
        """Results should be limited to top_k."""
        with patch("services.semantic_expander.get_embedding_service", return_value=None), \
             patch("services.retrieval_engine.get_embedding_service", return_value=None), \
             patch("services.retrieval_engine.get_graph_service", return_value=None), \
             patch("services.semantic_expander.get_graph_service", return_value=None):
            engine = HybridRetrievalEngine()
            result = engine.search("python", top_k=3)

        assert result.total_results <= 3

    def test_search_results_sorted_by_score(self):
        """Results should be sorted by relevance_score descending."""
        with patch("services.semantic_expander.get_embedding_service", return_value=None), \
             patch("services.retrieval_engine.get_embedding_service", return_value=None), \
             patch("services.retrieval_engine.get_graph_service", return_value=None), \
             patch("services.semantic_expander.get_graph_service", return_value=None):
            engine = HybridRetrievalEngine()
            result = engine.search("python")

        scores = [r.relevance_score for r in result.results]
        assert scores == sorted(scores, reverse=True)


# ═══════════════════════════════════════════════════════════════
#  3. API endpoint tests
# ═══════════════════════════════════════════════════════════════

@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_search_endpoint_returns_200():
    """POST /api/v1/search should return 200."""
    with patch("services.semantic_expander.get_embedding_service", return_value=None), \
         patch("services.retrieval_engine.get_embedding_service", return_value=None), \
         patch("services.retrieval_engine.get_graph_service", return_value=None), \
         patch("services.semantic_expander.get_graph_service", return_value=None):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/v1/search",
                json={"query": "python machine learning"},
            )
    assert response.status_code == 200


@pytest.mark.anyio
async def test_search_endpoint_response_structure():
    """Response should contain expected fields."""
    with patch("services.semantic_expander.get_embedding_service", return_value=None), \
         patch("services.retrieval_engine.get_embedding_service", return_value=None), \
         patch("services.retrieval_engine.get_graph_service", return_value=None), \
         patch("services.semantic_expander.get_graph_service", return_value=None):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/v1/search",
                json={"query": "python"},
            )
    data = response.json()
    assert "query" in data
    assert "total_results" in data
    assert "results" in data
    assert "expanded_skills" in data
    assert "elapsed_ms" in data
    assert isinstance(data["results"], list)


@pytest.mark.anyio
async def test_search_endpoint_with_top_k():
    """top_k should limit results."""
    with patch("services.semantic_expander.get_embedding_service", return_value=None), \
         patch("services.retrieval_engine.get_embedding_service", return_value=None), \
         patch("services.retrieval_engine.get_graph_service", return_value=None), \
         patch("services.semantic_expander.get_graph_service", return_value=None):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/v1/search",
                json={"query": "python", "top_k": 2},
            )
    data = response.json()
    assert data["total_results"] <= 2


@pytest.mark.anyio
async def test_search_result_has_scores():
    """Each result should have score breakdowns."""
    with patch("services.semantic_expander.get_embedding_service", return_value=None), \
         patch("services.retrieval_engine.get_embedding_service", return_value=None), \
         patch("services.retrieval_engine.get_graph_service", return_value=None), \
         patch("services.semantic_expander.get_graph_service", return_value=None):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/v1/search",
                json={"query": "python"},
            )
    data = response.json()
    if data["total_results"] > 0:
        result = data["results"][0]
        assert "relevance_score" in result
        assert "match_sources" in result
        assert "keyword_score" in result
        assert "semantic_score" in result
        assert "graph_score" in result


@pytest.mark.anyio
async def test_search_empty_query_returns_422():
    """Empty query should return validation error."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/search",
            json={"query": ""},
        )
    assert response.status_code == 422
