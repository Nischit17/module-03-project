"""
Tests for Module 7 — API Documentation & Swagger.

Covers:
  - Root redirect to /docs
  - /docs returns 200
  - /openapi.json is valid and contains tags
  - All endpoints listed in OpenAPI spec
  - Custom 404 handler
"""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_root_redirects_to_docs():
    """GET / should redirect (307) to /docs."""
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport, base_url="http://test", follow_redirects=False
    ) as client:
        response = await client.get("/")
    assert response.status_code == 307
    assert response.headers["location"] == "/docs"


@pytest.mark.anyio
async def test_docs_page_returns_200():
    """GET /docs should return the Swagger UI."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/docs")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


@pytest.mark.anyio
async def test_openapi_json_returns_200():
    """GET /openapi.json should return the OpenAPI schema."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/openapi.json")
    assert response.status_code == 200
    data = response.json()
    assert "openapi" in data
    assert "info" in data
    assert "paths" in data


@pytest.mark.anyio
async def test_openapi_has_tags():
    """OpenAPI spec should include all defined tag groups."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/openapi.json")
    data = response.json()
    tag_names = [t["name"] for t in data.get("tags", [])]
    assert "System" in tag_names
    assert "Jobs" in tag_names
    assert "Knowledge Graph" in tag_names
    assert "Query Conversion" in tag_names
    assert "Search" in tag_names


@pytest.mark.anyio
async def test_openapi_contains_key_endpoints():
    """OpenAPI spec should list all critical endpoints."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/openapi.json")
    paths = response.json().get("paths", {})
    assert "/health" in paths
    assert "/api/v1/jobs" in paths
    assert "/api/v1/graph/skills" in paths
    assert "/api/v1/query/parse" in paths
    assert "/api/v1/query/expand" in paths
    assert "/api/v1/search" in paths


@pytest.mark.anyio
async def test_openapi_version_is_1():
    """API version should be 1.0.0."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/openapi.json")
    info = response.json()["info"]
    assert info["version"] == "1.0.0"


@pytest.mark.anyio
async def test_openapi_has_contact():
    """OpenAPI spec should include contact info."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/openapi.json")
    info = response.json()["info"]
    assert "contact" in info
    assert info["contact"]["name"] == "Semantic Query Expansion Team"


@pytest.mark.anyio
async def test_custom_404_handler():
    """Unknown paths should return JSON 404 with hint."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/nonexistent/path")
    assert response.status_code == 404
    data = response.json()
    assert data["detail"] == "Not Found"
    assert "hint" in data
    assert "/docs" in data["hint"]
