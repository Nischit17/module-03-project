"""
Tests for Module 4 — Query → Graph Conversion.

Covers:
  - EntityExtractor: skill matching, location matching,
    aliases, multi-word entities, case insensitivity
  - QueryGenerator: all four Cypher patterns
  - API endpoint: POST /api/v1/query/parse
"""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from models.query import ExtractedEntities
from services.entity_extractor import EntityExtractor
from services.query_generator import QueryGenerator


# ═══════════════════════════════════════════════════════════════
#  1. EntityExtractor unit tests
# ═══════════════════════════════════════════════════════════════

class TestEntityExtractor:
    """Test entity extraction from natural-language queries."""

    @pytest.fixture(autouse=True)
    def setup(self):
        """Create an extractor using the real jobs.json dataset."""
        self.extractor = EntityExtractor()

    def test_single_skill(self):
        """Should extract a single known skill."""
        result = self.extractor.extract("python")
        assert "Python" in result.skills

    def test_multiple_skills(self):
        """Should extract multiple skills."""
        result = self.extractor.extract("python and docker")
        assert "Python" in result.skills
        assert "Docker" in result.skills

    def test_case_insensitive(self):
        """Matching should be case-insensitive."""
        result = self.extractor.extract("PYTHON tensorflow")
        assert "Python" in result.skills
        assert "TensorFlow" in result.skills

    def test_location_extraction(self):
        """Should extract city names."""
        result = self.extractor.extract("jobs in bangalore")
        assert len(result.locations) > 0
        assert any("Bangalore" in loc for loc in result.locations)

    def test_skill_alias(self):
        """Should resolve aliases (ml → Machine Learning)."""
        result = self.extractor.extract("ml jobs")
        assert "Machine Learning" in result.skills

    def test_combined_skills_and_location(self):
        """Should extract both skills and locations."""
        result = self.extractor.extract("python docker jobs in mumbai")
        assert "Python" in result.skills
        assert "Docker" in result.skills
        assert any("Mumbai" in loc for loc in result.locations)

    def test_no_matches(self):
        """Nonsense query should return empty lists."""
        result = self.extractor.extract("zzzznothing here")
        assert len(result.skills) == 0
        assert len(result.locations) == 0

    def test_stop_words_filtered(self):
        """Stop words like 'jobs', 'find', 'show' should not match."""
        result = self.extractor.extract("find me jobs")
        assert len(result.skills) == 0

    def test_raw_query_preserved(self):
        """The raw query string should be passed through."""
        result = self.extractor.extract("python ml")
        assert result.raw_query == "python ml"

    def test_multi_word_skill(self):
        """Should match multi-word skills like 'Apache Spark'."""
        result = self.extractor.extract("apache spark and python")
        assert "Apache Spark" in result.skills
        assert "Python" in result.skills


# ═══════════════════════════════════════════════════════════════
#  2. QueryGenerator unit tests
# ═══════════════════════════════════════════════════════════════

class TestQueryGenerator:
    """Test Cypher query generation from extracted entities."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.generator = QueryGenerator()

    def test_skills_only(self):
        """Skills without location → skills-only pattern."""
        entities = ExtractedEntities(
            skills=["Python", "Docker"], locations=[], raw_query="python docker"
        )
        result = self.generator.generate(entities)
        assert "$skills" in result.cypher or "skills" in result.parameters
        assert "Python" in result.parameters["skills"]
        assert "location" not in result.parameters

    def test_location_only(self):
        """Location without skills → location-only pattern."""
        entities = ExtractedEntities(
            skills=[], locations=["Bangalore, India"], raw_query="jobs in bangalore"
        )
        result = self.generator.generate(entities)
        assert result.parameters["location"] == "Bangalore, India"
        assert "skills" not in result.parameters

    def test_skills_and_location(self):
        """Both skills and location → combined pattern."""
        entities = ExtractedEntities(
            skills=["Python"], locations=["Mumbai, India"],
            raw_query="python in mumbai",
        )
        result = self.generator.generate(entities)
        assert "skills" in result.parameters
        assert "location" in result.parameters
        assert result.parameters["location"] == "Mumbai, India"

    def test_fallback_no_entities(self):
        """No entities → fallback pattern returning all jobs."""
        entities = ExtractedEntities(
            skills=[], locations=[], raw_query="something random"
        )
        result = self.generator.generate(entities)
        assert result.parameters == {}
        assert "all jobs" in result.explanation.lower()

    def test_explanation_is_readable(self):
        """Explanation should be a human-readable string."""
        entities = ExtractedEntities(
            skills=["Python"], locations=[], raw_query="python"
        )
        result = self.generator.generate(entities)
        assert len(result.explanation) > 10
        assert "Python" in result.explanation


# ═══════════════════════════════════════════════════════════════
#  3. API endpoint tests
# ═══════════════════════════════════════════════════════════════

@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_parse_query_endpoint():
    """POST /api/v1/query/parse should return parsed results."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/query/parse",
            json={"query": "python docker jobs in bangalore"},
        )
    assert response.status_code == 200
    data = response.json()
    assert data["query"] == "python docker jobs in bangalore"
    assert "entities" in data
    assert "cypher" in data
    assert "Python" in data["entities"]["skills"]
    assert "Docker" in data["entities"]["skills"]


@pytest.mark.anyio
async def test_parse_query_empty_string():
    """Empty query should return 422 (validation error)."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/query/parse",
            json={"query": ""},
        )
    assert response.status_code == 422


@pytest.mark.anyio
async def test_parse_query_no_matches():
    """Query with no known entities should still return 200 with fallback."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/query/parse",
            json={"query": "zzzznothing"},
        )
    assert response.status_code == 200
    data = response.json()
    assert data["entities"]["skills"] == []
    assert data["entities"]["locations"] == []
    assert "all jobs" in data["cypher"]["explanation"].lower()


@pytest.mark.anyio
async def test_parse_query_with_alias():
    """Aliases should be resolved (ml → Machine Learning)."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/query/parse",
            json={"query": "ml jobs in pune"},
        )
    assert response.status_code == 200
    data = response.json()
    assert "Machine Learning" in data["entities"]["skills"]
    assert any("Pune" in loc for loc in data["entities"]["locations"])
