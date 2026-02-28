"""
Tests for the data ingestion module.

Covers:
  - GET /api/v1/jobs       (list all)
  - GET /api/v1/jobs/{id}  (single job)
  - GET /api/v1/jobs?q=... (keyword search)
  - 404 for missing job
"""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture
def anyio_backend():
    return "asyncio"


# ── List all jobs ────────────────────────────────────────────

@pytest.mark.anyio
async def test_list_jobs_returns_200():
    """GET /api/v1/jobs should return HTTP 200."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/jobs")
    assert response.status_code == 200


@pytest.mark.anyio
async def test_list_jobs_returns_all_records():
    """Response should include count and a non-empty jobs list."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/jobs")
    data = response.json()
    assert "count" in data
    assert "jobs" in data
    assert data["count"] >= 20
    assert len(data["jobs"]) >= 20


# ── Get job by ID ────────────────────────────────────────────

@pytest.mark.anyio
async def test_get_job_by_id():
    """GET /api/v1/jobs/1 should return the first job."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/jobs/1")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == 1
    assert "title" in data
    assert "skills" in data


@pytest.mark.anyio
async def test_get_job_not_found():
    """GET /api/v1/jobs/999 should return 404."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/jobs/999")
    assert response.status_code == 404


# ── Keyword search ───────────────────────────────────────────

@pytest.mark.anyio
async def test_search_jobs_with_keyword():
    """GET /api/v1/jobs?q=python should return matching jobs."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/jobs", params={"q": "python"})
    assert response.status_code == 200
    data = response.json()
    assert data["count"] > 0
    # Every returned job should mention 'python' somewhere
    for job in data["jobs"]:
        searchable = " ".join([
            job["title"],
            job["description"],
            " ".join(job["skills"]),
            job["location"],
        ]).lower()
        assert "python" in searchable


@pytest.mark.anyio
async def test_search_jobs_no_results():
    """A nonsense keyword should return zero results."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/jobs", params={"q": "zzzznotexist"})
    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 0
    assert data["jobs"] == []
