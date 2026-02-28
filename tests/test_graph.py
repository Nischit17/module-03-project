"""
Tests for Module 3 — Knowledge Graph.

These tests use mocked Neo4j responses so they run without
a live Neo4j instance.

Covers:
  - GraphService query methods (mocked driver)
  - Graph seeder co-occurrence logic (pure Python, no mock)
  - Graph API endpoints (mocked service)
"""

import pytest
from unittest.mock import MagicMock, patch
from httpx import ASGITransport, AsyncClient

from app.main import app
from services.graph_service import GraphService
from services.graph_seeder import _build_cooccurrence


# ═══════════════════════════════════════════════════════════════
#  1. Co-occurrence logic (pure unit test — no mocks needed)
# ═══════════════════════════════════════════════════════════════

class TestCooccurrence:
    """Test the skill co-occurrence builder used by the seeder."""

    def test_basic_cooccurrence(self):
        """Two jobs sharing (Python, SQL) → one RELATED_TO edge."""
        jobs = [
            {"skills": ["Python", "SQL", "Docker"]},
            {"skills": ["Python", "SQL", "AWS"]},
        ]
        pairs = _build_cooccurrence(jobs, min_count=2)
        names = [(a, b) for a, b, _ in pairs]
        assert ("Python", "SQL") in names

    def test_min_count_filtering(self):
        """Skills appearing together only once should be excluded."""
        jobs = [
            {"skills": ["Python", "SQL"]},
            {"skills": ["Java", "SQL"]},
        ]
        pairs = _build_cooccurrence(jobs, min_count=2)
        # Python-SQL appears once, Java-SQL appears once → nothing
        assert len(pairs) == 0

    def test_weight_value(self):
        """Weight should equal the number of co-occurrences."""
        jobs = [
            {"skills": ["A", "B"]},
            {"skills": ["A", "B"]},
            {"skills": ["A", "B"]},
        ]
        pairs = _build_cooccurrence(jobs, min_count=2)
        assert len(pairs) == 1
        assert pairs[0][2] == 3  # weight = 3

    def test_empty_jobs(self):
        """Empty job list should return no pairs."""
        assert _build_cooccurrence([], min_count=2) == []

    def test_single_skill_jobs(self):
        """Jobs with one skill can't form pairs."""
        jobs = [{"skills": ["Python"]}, {"skills": ["Python"]}]
        assert _build_cooccurrence(jobs, min_count=2) == []


# ═══════════════════════════════════════════════════════════════
#  2. GraphService methods (mocked Neo4j driver)
# ═══════════════════════════════════════════════════════════════

class TestGraphService:
    """Test GraphService query methods with a mocked driver."""

    def _make_service_with_mock(self, mock_records: list[dict]):
        """Create a GraphService with a mocked driver that returns given records."""
        service = GraphService("bolt://mock:7687", "neo4j", "test")

        # Build mock chain:  driver.session().run().data()
        mock_result = MagicMock()
        mock_result.__iter__ = MagicMock(return_value=iter([
            MagicMock(data=MagicMock(return_value=rec)) for rec in mock_records
        ]))

        mock_session = MagicMock()
        mock_session.__enter__ = MagicMock(return_value=mock_session)
        mock_session.__exit__ = MagicMock(return_value=False)
        mock_session.run.return_value = mock_result

        mock_driver = MagicMock()
        mock_driver.session.return_value = mock_session

        service._driver = mock_driver
        return service

    def test_get_related_skills(self):
        """Should return related skills from query results."""
        service = self._make_service_with_mock([
            {"name": "TensorFlow", "score": 5},
            {"name": "PyTorch", "score": 3},
        ])
        results = service.get_related_skills("Python")
        assert len(results) == 2
        assert results[0]["name"] == "TensorFlow"

    def test_get_jobs_for_skill(self):
        """Should return jobs from query results."""
        service = self._make_service_with_mock([
            {"id": 1, "title": "ML Engineer", "location": "Bangalore"},
        ])
        results = service.get_jobs_for_skill("Python")
        assert len(results) == 1
        assert results[0]["title"] == "ML Engineer"

    def test_get_skill_graph(self):
        """get_skill_graph should combine related_skills and jobs."""
        service = self._make_service_with_mock([
            {"name": "Docker", "score": 2},
        ])
        graph = service.get_skill_graph("Python")
        assert graph["skill"] == "Python"
        assert "related_skills" in graph
        assert "jobs" in graph

    def test_not_connected_raises(self):
        """Calling a query without connecting should raise RuntimeError."""
        service = GraphService("bolt://mock:7687", "neo4j", "test")
        with pytest.raises(RuntimeError, match="not connected"):
            service.get_all_skills()


# ═══════════════════════════════════════════════════════════════
#  3. Graph API endpoints (mocked graph service)
# ═══════════════════════════════════════════════════════════════

@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_graph_skills_endpoint_503_when_no_service():
    """Graph endpoints should return 503 when Neo4j is unavailable."""
    with patch("app.routers.graph.get_graph_service", return_value=None):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/graph/skills")
        assert response.status_code == 503


@pytest.mark.anyio
async def test_graph_skills_list():
    """Should return a list of skills when service is available."""
    mock_service = MagicMock()
    mock_service.get_all_skills.return_value = ["Python", "Docker", "SQL"]

    with patch("app.routers.graph.get_graph_service", return_value=mock_service):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/graph/skills")
        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 3
        assert "Python" in data["skills"]


@pytest.mark.anyio
async def test_graph_skill_neighbourhood():
    """Should return related skills and jobs for a valid skill."""
    mock_service = MagicMock()
    mock_service.get_skill_graph.return_value = {
        "skill": "Python",
        "related_skills": [{"name": "Docker", "score": 5}],
        "jobs": [{"id": 1, "title": "ML Engineer", "location": "Bangalore"}],
    }

    with patch("app.routers.graph.get_graph_service", return_value=mock_service):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/graph/skills/Python")
        assert response.status_code == 200
        data = response.json()
        assert data["skill"] == "Python"
        assert len(data["related_skills"]) == 1
        assert len(data["jobs"]) == 1


@pytest.mark.anyio
async def test_graph_skill_not_found():
    """Should return 404 for a skill not in the graph."""
    mock_service = MagicMock()
    mock_service.get_skill_graph.return_value = {
        "skill": "NonexistentSkill",
        "related_skills": [],
        "jobs": [],
    }

    with patch("app.routers.graph.get_graph_service", return_value=mock_service):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/graph/skills/NonexistentSkill")
        assert response.status_code == 404


@pytest.mark.anyio
async def test_graph_stats_endpoint():
    """Should return graph statistics."""
    mock_service = MagicMock()
    mock_service.get_graph_stats.return_value = {
        "Skill": 30, "Job": 20, "Location": 8,
        "rel_REQUIRES": 100, "rel_RELATED_TO": 45,
    }

    with patch("app.routers.graph.get_graph_service", return_value=mock_service):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/graph/stats")
        assert response.status_code == 200
        data = response.json()
        assert data["Skill"] == 30
        assert data["Job"] == 20
