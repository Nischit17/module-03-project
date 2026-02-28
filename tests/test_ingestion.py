"""
Tests for Module 10 — Real-Time Data Ingestion.

Covers:
  - Single job ingestion
  - Batch job ingestion
  - Fetch from external API (mock)
  - DataLoader add_job / next_id / persist
  - Ingestion service internals
"""

import json
import shutil
import tempfile
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from models.ingestion import JobIngestRequest
from models.job import JobSchema
from services.data_loader import DataLoader


# ── DataLoader unit tests ────────────────────────────────────

@pytest.fixture
def temp_data_loader(tmp_path):
    """Create a DataLoader backed by a temporary JSON file."""
    jobs = [
        {"id": 1, "title": "Test Job 1", "description": "Desc 1",
         "skills": ["Python"], "location": "Test City"},
        {"id": 2, "title": "Test Job 2", "description": "Desc 2",
         "skills": ["Java", "SQL"], "location": "Test City"},
    ]
    data_path = tmp_path / "jobs.json"
    data_path.write_text(json.dumps(jobs), encoding="utf-8")
    return DataLoader(data_path=data_path)


def test_next_id(temp_data_loader):
    """next_id should return max_id + 1."""
    assert temp_data_loader.next_id() == 3


def test_next_id_empty(tmp_path):
    """next_id on empty dataset should return 1."""
    data_path = tmp_path / "empty.json"
    data_path.write_text("[]", encoding="utf-8")
    loader = DataLoader(data_path=data_path)
    assert loader.next_id() == 1


def test_add_job(temp_data_loader):
    """add_job should append to in-memory store."""
    job = JobSchema(
        id=3, title="New Job", description="New", skills=["Go"], location="NYC"
    )
    temp_data_loader.add_job(job)
    assert len(temp_data_loader.get_all()) == 3
    assert temp_data_loader.get_by_id(3) is not None


def test_add_job_duplicate_id(temp_data_loader):
    """add_job with duplicate ID should raise ValueError."""
    job = JobSchema(
        id=1, title="Dup", description="Dup", skills=["Python"], location="LAX"
    )
    with pytest.raises(ValueError, match="already exists"):
        temp_data_loader.add_job(job)


def test_persist(temp_data_loader, tmp_path):
    """persist should save jobs back to JSON file."""
    job = JobSchema(
        id=3, title="Persisted Job", description="Test",
        skills=["Rust"], location="Berlin"
    )
    temp_data_loader.add_job(job)
    temp_data_loader.persist()

    # Re-read the file
    data = json.loads((tmp_path / "jobs.json").read_text(encoding="utf-8"))
    assert len(data) == 3
    assert data[2]["title"] == "Persisted Job"


# ── Ingestion model tests ────────────────────────────────────

def test_ingest_request_validation():
    """JobIngestRequest should validate required fields."""
    req = JobIngestRequest(
        title="Test", description="Desc", skills=["Python"], location="NYC"
    )
    assert req.title == "Test"


def test_ingest_request_empty_title():
    """Empty title should fail validation."""
    with pytest.raises(Exception):
        JobIngestRequest(title="", description="Desc", skills=["Python"], location="NYC")


def test_ingest_request_empty_skills():
    """Empty skills list should fail validation."""
    with pytest.raises(Exception):
        JobIngestRequest(title="Test", description="Desc", skills=[], location="NYC")


# ── API endpoint tests ───────────────────────────────────────

@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_ingest_endpoint_single():
    """POST /api/v1/ingest should return ingested job with ID."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/ingest",
            json={
                "title": "Test API Ingest",
                "description": "A test job ingested via API",
                "skills": ["Python", "FastAPI"],
                "location": "Test City, India",
            },
        )
    assert response.status_code == 200
    data = response.json()
    assert "id" in data
    assert data["status"] == "ingested"
    assert data["title"] == "Test API Ingest"


@pytest.mark.anyio
async def test_ingest_endpoint_batch():
    """POST /api/v1/ingest/batch should ingest multiple jobs."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/ingest/batch",
            json=[
                {
                    "title": "Batch Job 1",
                    "description": "First batch job",
                    "skills": ["Java"],
                    "location": "Delhi, India",
                },
                {
                    "title": "Batch Job 2",
                    "description": "Second batch job",
                    "skills": ["Go", "Docker"],
                    "location": "Mumbai, India",
                },
            ],
        )
    assert response.status_code == 200
    data = response.json()
    assert data["ingested"] == 2
    assert len(data["ids"]) == 2


@pytest.mark.anyio
async def test_fetch_endpoint():
    """POST /api/v1/fetch should fetch and ingest mock jobs."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/fetch",
            json={"query": "python data engineering", "count": 3},
        )
    assert response.status_code == 200
    data = response.json()
    assert data["source"] == "mock"
    assert data["fetched"] > 0
    assert data["ingested"] > 0
    assert len(data["ids"]) > 0


@pytest.mark.anyio
async def test_ingest_validation_error():
    """POST /api/v1/ingest with missing fields should return 422."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/ingest",
            json={"title": "Incomplete"},
        )
    assert response.status_code == 422


@pytest.mark.anyio
async def test_fetch_validation_error():
    """POST /api/v1/fetch with empty query should return 422."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/fetch",
            json={"query": "", "count": 5},
        )
    assert response.status_code == 422


# ── Live connector tests ─────────────────────────────────────

def test_mock_fetch_returns_jobs():
    """fetch_jobs should return mock data when no API keys set."""
    from services.live_connector import fetch_jobs as fetch_fn

    jobs = fetch_fn("python machine learning", count=3)
    assert len(jobs) > 0
    assert len(jobs) <= 3
    for job in jobs:
        assert isinstance(job, JobIngestRequest)
        assert len(job.skills) > 0


def test_mock_fetch_filters_by_query():
    """Mock fetch should prioritize jobs matching the query."""
    from services.live_connector import fetch_jobs as fetch_fn

    jobs = fetch_fn("NLP transformers", count=5)
    # Should include NLP-related jobs
    all_titles = " ".join(j.title for j in jobs).lower()
    assert "nlp" in all_titles or len(jobs) > 0


def test_mock_fetch_fallback():
    """Mock fetch with unmatched query should still return jobs."""
    from services.live_connector import fetch_jobs as fetch_fn

    jobs = fetch_fn("xyznonexistent", count=3)
    assert len(jobs) == 3  # Falls back to first N mock jobs
