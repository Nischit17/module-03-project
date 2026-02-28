"""
Live data connector — fetches job postings from external APIs.

Uses the Adzuna Jobs API (free tier) or falls back to
realistic mock data when API keys are not configured.

Configuration via .env:
    ADZUNA_APP_ID   — Adzuna application ID
    ADZUNA_APP_KEY  — Adzuna API key
"""

import logging
import os
from typing import Optional

from models.ingestion import JobIngestRequest

logger = logging.getLogger(__name__)

# ── Adzuna API base ──────────────────────────────────────────
ADZUNA_BASE = "https://api.adzuna.com/v1/api/jobs/in/search/1"

# ── Mock data for when no API keys are set ───────────────────
_MOCK_JOBS = [
    {
        "title": "Senior Data Engineer",
        "description": "Design and implement large-scale data pipelines using Apache Spark "
        "and Kafka. Build real-time streaming architectures and maintain data warehouse solutions.",
        "skills": ["Python", "Apache Spark", "Kafka", "SQL", "AWS", "Airflow"],
        "location": "Bangalore, India",
    },
    {
        "title": "Machine Learning Platform Engineer",
        "description": "Build ML infrastructure including feature stores, model serving, "
        "and training pipelines. Enable data scientists to deploy models at scale.",
        "skills": ["Python", "Kubernetes", "MLflow", "Docker", "TensorFlow", "AWS"],
        "location": "Hyderabad, India",
    },
    {
        "title": "NLP Engineer",
        "description": "Develop NLP solutions for text classification, entity recognition, "
        "and semantic search. Fine-tune transformer models for domain-specific tasks.",
        "skills": ["Python", "NLP", "Transformers", "PyTorch", "BERT", "FastAPI"],
        "location": "Pune, India",
    },
    {
        "title": "Data Analytics Lead",
        "description": "Lead analytics initiatives across the organization. Build dashboards, "
        "define KPIs, and mentor junior analysts on best practices.",
        "skills": ["Python", "SQL", "Tableau", "Analytics", "Pandas", "Machine Learning"],
        "location": "Mumbai, India",
    },
    {
        "title": "Graph Database Specialist",
        "description": "Design knowledge graph solutions using Neo4j for recommendation "
        "engines and semantic search. Optimize Cypher queries for performance.",
        "skills": ["Neo4j", "Cypher", "Python", "Graph Databases", "RDF", "Elasticsearch"],
        "location": "Bangalore, India",
    },
    {
        "title": "Deep Learning Research Engineer",
        "description": "Research and develop novel deep learning architectures for computer "
        "vision and natural language understanding. Publish papers at top conferences.",
        "skills": ["Python", "PyTorch", "Deep Learning", "CUDA", "Research", "TensorFlow"],
        "location": "Chennai, India",
    },
    {
        "title": "Cloud Data Architect",
        "description": "Design cloud-native data architectures on AWS and GCP. Implement "
        "data lake solutions and real-time analytics pipelines.",
        "skills": ["AWS", "Terraform", "Python", "Spark", "SQL", "Data Warehousing"],
        "location": "Gurgaon, India",
    },
    {
        "title": "AI Engineer - Conversational Systems",
        "description": "Build conversational AI systems using LLMs and retrieval-augmented "
        "generation. Integrate with knowledge bases and dialogue management.",
        "skills": ["Python", "NLP", "Transformers", "FastAPI", "Neo4j", "Docker"],
        "location": "Bangalore, India",
    },
    {
        "title": "Real-Time Analytics Engineer",
        "description": "Build real-time data processing systems using Apache Flink and Kafka. "
        "Create streaming dashboards and alerting mechanisms.",
        "skills": ["Python", "Kafka", "Apache Spark", "SQL", "Docker", "Kubernetes"],
        "location": "Noida, India",
    },
    {
        "title": "MLOps Specialist",
        "description": "Implement end-to-end MLOps pipelines including CI/CD for models, "
        "A/B testing infrastructure, and model monitoring dashboards.",
        "skills": ["Python", "MLflow", "Docker", "Kubernetes", "Airflow", "Git"],
        "location": "Hyderabad, India",
    },
]


def fetch_jobs(
    query: str,
    count: int = 5,
) -> list[JobIngestRequest]:
    """
    Fetch jobs from an external source.

    If ADZUNA_APP_ID and ADZUNA_APP_KEY are set in environment,
    calls the Adzuna API. Otherwise, returns realistic mock data
    filtered by the query.

    Returns:
        List of JobIngestRequest objects ready for ingestion.
    """
    app_id = os.environ.get("ADZUNA_APP_ID")
    app_key = os.environ.get("ADZUNA_APP_KEY")

    if app_id and app_key:
        return _fetch_from_adzuna(query, count, app_id, app_key)
    else:
        logger.info("No Adzuna API keys found — using mock data")
        return _fetch_mock(query, count)


def _fetch_from_adzuna(
    query: str,
    count: int,
    app_id: str,
    app_key: str,
) -> list[JobIngestRequest]:
    """Call the Adzuna API and normalise results."""
    import httpx

    params = {
        "app_id": app_id,
        "app_key": app_key,
        "results_per_page": count,
        "what": query,
        "where": "india",
        "content-type": "application/json",
    }

    try:
        resp = httpx.get(ADZUNA_BASE, params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json()

        jobs: list[JobIngestRequest] = []
        for result in data.get("results", [])[:count]:
            title = result.get("title", "Untitled")
            description = result.get("description", "No description available.")
            location_name = result.get("location", {}).get("display_name", "India")

            # Adzuna doesn't return skills, so extract from title/description
            skills = _extract_skills_from_text(f"{title} {description}")
            if not skills:
                skills = ["Python"]

            jobs.append(JobIngestRequest(
                title=title,
                description=description,
                skills=skills,
                location=location_name,
            ))

        logger.info("Fetched %d jobs from Adzuna for query=%s", len(jobs), query)
        return jobs

    except Exception as exc:
        logger.warning("Adzuna API failed: %s — falling back to mock data", exc)
        return _fetch_mock(query, count)


def _fetch_mock(query: str, count: int) -> list[JobIngestRequest]:
    """Return mock data filtered by relevance to the query."""
    query_lower = query.lower()
    scored: list[tuple[int, dict]] = []

    for job in _MOCK_JOBS:
        searchable = f"{job['title']} {job['description']} {' '.join(job['skills'])}".lower()
        score = sum(1 for word in query_lower.split() if word in searchable)
        if score > 0:
            scored.append((score, job))

    # Sort by relevance, then take top `count`
    scored.sort(key=lambda x: x[0], reverse=True)
    selected = [job for _, job in scored[:count]]

    # If no matches, return first `count` mock jobs
    if not selected:
        selected = _MOCK_JOBS[:count]

    return [JobIngestRequest(**job) for job in selected]


def _extract_skills_from_text(text: str) -> list[str]:
    """
    Simple rule-based skill extraction from text.
    Used as a fallback when the API doesn't return skills.
    """
    known_skills = [
        "Python", "Java", "JavaScript", "SQL", "Docker", "Kubernetes",
        "AWS", "Azure", "TensorFlow", "PyTorch", "Spark", "Kafka",
        "React", "Node.js", "FastAPI", "PostgreSQL", "MongoDB",
        "Machine Learning", "Deep Learning", "NLP", "BERT",
        "Transformers", "MLflow", "Airflow", "Neo4j", "Git",
        "Linux", "Terraform", "Scikit-learn", "Pandas",
    ]
    text_lower = text.lower()
    found = [s for s in known_skills if s.lower() in text_lower]
    return found if found else []
