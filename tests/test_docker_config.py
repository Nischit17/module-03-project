"""
Tests for Module 8 — Docker Configuration.

Validates that Docker files exist and contain expected content.
These tests run without Docker — they just verify the config files.
"""

import yaml
import pytest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent


class TestDockerfile:
    """Validate the Dockerfile."""

    def test_dockerfile_exists(self):
        """Dockerfile should exist in project root."""
        assert (PROJECT_ROOT / "Dockerfile").is_file()

    def test_dockerfile_has_python_base(self):
        """Should use Python 3.13 slim base image."""
        content = (PROJECT_ROOT / "Dockerfile").read_text()
        assert "python:3.13-slim" in content

    def test_dockerfile_copies_requirements(self):
        """Should copy and install requirements.txt."""
        content = (PROJECT_ROOT / "Dockerfile").read_text()
        assert "requirements.txt" in content
        assert "pip install" in content

    def test_dockerfile_downloads_sbert_model(self):
        """Should pre-download the SBERT model."""
        content = (PROJECT_ROOT / "Dockerfile").read_text()
        assert "all-MiniLM-L6-v2" in content

    def test_dockerfile_exposes_port(self):
        """Should expose port 8000."""
        content = (PROJECT_ROOT / "Dockerfile").read_text()
        assert "EXPOSE 8000" in content

    def test_dockerfile_has_healthcheck(self):
        """Should include a HEALTHCHECK instruction."""
        content = (PROJECT_ROOT / "Dockerfile").read_text()
        assert "HEALTHCHECK" in content

    def test_dockerfile_runs_uvicorn(self):
        """CMD should run uvicorn."""
        content = (PROJECT_ROOT / "Dockerfile").read_text()
        assert "uvicorn" in content
        assert "app.main:app" in content


class TestDockerCompose:
    """Validate docker-compose.yml."""

    @pytest.fixture(autouse=True)
    def load_compose(self):
        """Parse the compose file."""
        path = PROJECT_ROOT / "docker-compose.yml"
        assert path.is_file(), "docker-compose.yml must exist"
        self.compose = yaml.safe_load(path.read_text())

    def test_has_services(self):
        """Should define services."""
        assert "services" in self.compose
        services = self.compose["services"]
        assert len(services) >= 2

    def test_neo4j_service(self):
        """Should have a neo4j service with correct image."""
        neo4j = self.compose["services"]["neo4j"]
        assert "neo4j" in neo4j["image"]
        assert "7474:7474" in neo4j["ports"]
        assert "7687:7687" in neo4j["ports"]

    def test_api_service(self):
        """Should have an api service on port 8000."""
        api = self.compose["services"]["api"]
        assert "8000:8000" in api["ports"]
        assert "depends_on" in api

    def test_seed_service(self):
        """Should have a seed service."""
        seed = self.compose["services"]["seed"]
        assert "graph_seeder" in " ".join(seed["command"])

    def test_neo4j_healthcheck(self):
        """Neo4j should have a healthcheck."""
        neo4j = self.compose["services"]["neo4j"]
        assert "healthcheck" in neo4j

    def test_network_defined(self):
        """Should define a custom network."""
        assert "networks" in self.compose

    def test_volume_defined(self):
        """Should define a named volume for Neo4j data."""
        assert "volumes" in self.compose
        assert "neo4j_data" in self.compose["volumes"]


class TestDockerIgnore:
    """Validate .dockerignore."""

    def test_dockerignore_exists(self):
        """.dockerignore should exist."""
        assert (PROJECT_ROOT / ".dockerignore").is_file()

    def test_excludes_git(self):
        """Should exclude .git."""
        content = (PROJECT_ROOT / ".dockerignore").read_text()
        assert ".git" in content

    def test_excludes_pycache(self):
        """Should exclude __pycache__."""
        content = (PROJECT_ROOT / ".dockerignore").read_text()
        assert "__pycache__" in content

    def test_excludes_env(self):
        """Should exclude .env."""
        content = (PROJECT_ROOT / ".dockerignore").read_text()
        assert ".env" in content


class TestSeedScript:
    """Validate seed script."""

    def test_seed_script_exists(self):
        """scripts/seed.sh should exist."""
        assert (PROJECT_ROOT / "scripts" / "seed.sh").is_file()

    def test_seed_script_executable(self):
        """seed.sh should be executable."""
        import os
        path = PROJECT_ROOT / "scripts" / "seed.sh"
        assert os.access(path, os.X_OK)

    def test_seed_script_runs_seeder(self):
        """Should call graph_seeder."""
        content = (PROJECT_ROOT / "scripts" / "seed.sh").read_text()
        assert "graph_seeder" in content
