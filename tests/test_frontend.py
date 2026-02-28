"""
Tests for Module 9 — Frontend Dashboard.

Covers:
  - /dashboard returns 200 with HTML
  - Static CSS and JS files accessible
  - Dashboard contains expected elements
"""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_dashboard_returns_200():
    """GET /dashboard should return 200."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/dashboard")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


@pytest.mark.anyio
async def test_dashboard_contains_title():
    """Dashboard should contain the page title."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/dashboard")
    assert "Semantic Query Expansion" in response.text


@pytest.mark.anyio
async def test_dashboard_contains_search():
    """Dashboard should contain the search input."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/dashboard")
    assert 'id="search-input"' in response.text


@pytest.mark.anyio
async def test_dashboard_links_css():
    """Dashboard should link to the CSS file."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/dashboard")
    assert "/static/styles.css" in response.text


@pytest.mark.anyio
async def test_dashboard_links_js():
    """Dashboard should link to the JS file."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/dashboard")
    assert "/static/app.js" in response.text


@pytest.mark.anyio
async def test_static_css_accessible():
    """GET /static/styles.css should return 200."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/static/styles.css")
    assert response.status_code == 200
    assert "text/css" in response.headers["content-type"]


@pytest.mark.anyio
async def test_static_js_accessible():
    """GET /static/app.js should return 200."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/static/app.js")
    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]


@pytest.mark.anyio
async def test_dashboard_has_stats_section():
    """Dashboard should have the system overview section."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/dashboard")
    assert "System Statistics" in response.text


@pytest.mark.anyio
async def test_dashboard_has_api_docs_link():
    """Dashboard should link to /docs."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/dashboard")
    assert 'href="/docs"' in response.text
