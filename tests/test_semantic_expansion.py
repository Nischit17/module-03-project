"""
Tests for Module 5 — Semantic Expansion.

Covers:
  - EmbeddingService: encode, find_similar_skills
  - SemanticExpander: merge, dedup, scoring
  - API endpoint: POST /api/v1/query/expand

Uses mocked embedding service for fast API tests,
real model for unit tests of the service itself.
"""

import pytest
from unittest.mock import MagicMock, patch
from httpx import ASGITransport, AsyncClient

from app.main import app
from models.expansion import SimilarSkill
from services.embedding_service import EmbeddingService
from services.semantic_expander import SemanticExpander


# ═══════════════════════════════════════════════════════════════
#  1. EmbeddingService unit tests (uses real model)
# ═══════════════════════════════════════════════════════════════

class TestEmbeddingService:
    """Test the SBERT embedding service with the real model."""

    @pytest.fixture(autouse=True, scope="class")
    def setup_service(self):
        """Load the model once for all tests in this class."""
        TestEmbeddingService._service = EmbeddingService()
        TestEmbeddingService._service.initialize()

    def test_encode_returns_vector(self):
        """encode() should return a numpy array."""
        vec = self._service.encode("Python programming")
        assert vec is not None
        assert len(vec.shape) == 1
        assert vec.shape[0] > 0

    def test_encode_different_texts_different_vectors(self):
        """Different texts should produce different vectors."""
        import numpy as np
        v1 = self._service.encode("Python")
        v2 = self._service.encode("Cooking recipes")
        # They should not be identical
        assert not np.allclose(v1, v2, atol=0.1)

    def test_find_similar_skills_returns_list(self):
        """find_similar_skills should return a list of tuples."""
        results = self._service.find_similar_skills("Python programming", top_k=5)
        assert isinstance(results, list)
        assert len(results) > 0
        # Each item is (skill_name, score)
        for name, score in results:
            assert isinstance(name, str)
            assert isinstance(score, float)
            assert 0 <= score <= 1

    def test_find_similar_skills_ranked(self):
        """Results should be sorted by score descending."""
        results = self._service.find_similar_skills("machine learning", top_k=10)
        scores = [score for _, score in results]
        assert scores == sorted(scores, reverse=True)

    def test_find_similar_skills_top_k(self):
        """Should respect the top_k limit."""
        results = self._service.find_similar_skills("data", top_k=3)
        assert len(results) <= 3

    def test_find_similar_skills_threshold(self):
        """High threshold should return fewer results."""
        low = self._service.find_similar_skills("Python", top_k=20, threshold=0.1)
        high = self._service.find_similar_skills("Python", top_k=20, threshold=0.7)
        assert len(high) <= len(low)

    def test_not_initialized_raises(self):
        """Calling methods before initialize() should raise."""
        svc = EmbeddingService()
        with pytest.raises(RuntimeError, match="not initialized"):
            svc.encode("test")

    def test_get_all_skill_names(self):
        """Should return the list of known skills."""
        names = self._service.get_all_skill_names()
        assert isinstance(names, list)
        assert len(names) > 0
        assert "Python" in names


# ═══════════════════════════════════════════════════════════════
#  2. SemanticExpander unit tests (mocked services)
# ═══════════════════════════════════════════════════════════════

class TestSemanticExpander:
    """Test the expansion logic with mocked services."""

    def test_direct_skills_get_score_1(self):
        """Direct matches should have score=1.0 and source='direct'."""
        with patch("services.semantic_expander.get_embedding_service", return_value=None), \
             patch("services.semantic_expander.get_graph_service", return_value=None):
            expander = SemanticExpander()
            result = expander.expand("python", direct_skills=["Python"])
            direct = [s for s in result if s.source == "direct"]
            assert len(direct) == 1
            assert direct[0].skill == "Python"
            assert direct[0].score == 1.0

    def test_semantic_skills_included(self):
        """Semantic matches should be added when embedding service is available."""
        mock_emb = MagicMock()
        mock_emb.find_similar_skills.return_value = [
            ("TensorFlow", 0.85),
            ("PyTorch", 0.80),
        ]

        with patch("services.semantic_expander.get_embedding_service", return_value=mock_emb), \
             patch("services.semantic_expander.get_graph_service", return_value=None):
            expander = SemanticExpander()
            result = expander.expand("python", direct_skills=["Python"])
            semantic = [s for s in result if s.source == "semantic"]
            assert len(semantic) >= 1

    def test_deduplication(self):
        """Same skill from multiple sources should not be duplicated."""
        mock_emb = MagicMock()
        mock_emb.find_similar_skills.return_value = [
            ("Python", 0.99),  # same as direct
            ("Docker", 0.75),
        ]

        with patch("services.semantic_expander.get_embedding_service", return_value=mock_emb), \
             patch("services.semantic_expander.get_graph_service", return_value=None):
            expander = SemanticExpander()
            result = expander.expand("python docker", direct_skills=["Python"])
            python_entries = [s for s in result if s.skill == "Python"]
            assert len(python_entries) == 1
            # Direct source takes priority
            assert python_entries[0].source == "direct"

    def test_sorted_by_score(self):
        """Results should be sorted by score descending."""
        mock_emb = MagicMock()
        mock_emb.find_similar_skills.return_value = [
            ("Docker", 0.6),
            ("SQL", 0.8),
        ]

        with patch("services.semantic_expander.get_embedding_service", return_value=mock_emb), \
             patch("services.semantic_expander.get_graph_service", return_value=None):
            expander = SemanticExpander()
            result = expander.expand("python", direct_skills=["Python"])
            scores = [s.score for s in result]
            assert scores == sorted(scores, reverse=True)

    def test_no_services_returns_direct_only(self):
        """Without any services, should still return direct matches."""
        with patch("services.semantic_expander.get_embedding_service", return_value=None), \
             patch("services.semantic_expander.get_graph_service", return_value=None):
            expander = SemanticExpander()
            result = expander.expand("python", direct_skills=["Python", "Docker"])
            assert len(result) == 2
            assert all(s.source == "direct" for s in result)


# ═══════════════════════════════════════════════════════════════
#  3. API endpoint tests (mocked embedding service)
# ═══════════════════════════════════════════════════════════════

@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_expand_endpoint_returns_200():
    """POST /api/v1/query/expand should return 200."""
    mock_emb = MagicMock()
    mock_emb.find_similar_skills.return_value = [
        ("TensorFlow", 0.85),
        ("PyTorch", 0.80),
    ]

    with patch("services.semantic_expander.get_embedding_service", return_value=mock_emb):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/v1/query/expand",
                json={"query": "python machine learning"},
            )
    assert response.status_code == 200


@pytest.mark.anyio
async def test_expand_endpoint_structure():
    """Response should contain original_skills, expanded_skills, cypher."""
    mock_emb = MagicMock()
    mock_emb.find_similar_skills.return_value = [("Docker", 0.7)]

    with patch("services.semantic_expander.get_embedding_service", return_value=mock_emb):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/v1/query/expand",
                json={"query": "python"},
            )
    data = response.json()
    assert "query" in data
    assert "original_skills" in data
    assert "expanded_skills" in data
    assert "cypher" in data
    assert isinstance(data["expanded_skills"], list)


@pytest.mark.anyio
async def test_expand_endpoint_with_top_k():
    """top_k query parameter should be accepted."""
    mock_emb = MagicMock()
    mock_emb.find_similar_skills.return_value = [("SQL", 0.6)]

    with patch("services.semantic_expander.get_embedding_service", return_value=mock_emb):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/v1/query/expand?top_k=3",
                json={"query": "python"},
            )
    assert response.status_code == 200


@pytest.mark.anyio
async def test_expand_empty_query_returns_422():
    """Empty query should return validation error."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/query/expand",
            json={"query": ""},
        )
    assert response.status_code == 422
