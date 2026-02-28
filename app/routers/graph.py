"""
Graph API router.

Endpoints:
  GET /api/v1/graph/skills            — list all skills in the graph
  GET /api/v1/graph/skills/{name}     — get related skills and jobs for a skill
  GET /api/v1/graph/stats             — graph node/relationship counts
"""

import logging

from fastapi import APIRouter, HTTPException

from services.graph_service import get_graph_service

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/graph",
    tags=["Knowledge Graph"],
)


@router.get(
    "/skills",
    summary="List all skills in the graph",
    responses={
        503: {
            "description": "Neo4j unavailable",
            "content": {"application/json": {"example": {"detail": "Graph service not available"}}},
        },
    },
)
async def list_skills():
    """Return every skill node in the knowledge graph."""
    service = get_graph_service()
    if not service:
        raise HTTPException(status_code=503, detail="Graph service not available")

    skills = service.get_all_skills()
    return {"count": len(skills), "skills": skills}


@router.get(
    "/skills/{skill_name}",
    summary="Explore a skill's neighbourhood",
    responses={
        404: {
            "description": "Skill not found",
            "content": {"application/json": {"example": {"detail": "Skill 'XYZ' not found in the knowledge graph"}}},
        },
        503: {
            "description": "Neo4j unavailable",
            "content": {"application/json": {"example": {"detail": "Graph service not available"}}},
        },
    },
)
async def get_skill_neighbourhood(skill_name: str):
    """
    Return the graph neighbourhood for a skill:
      - related skills (via RELATED_TO)
      - jobs that require this skill
    """
    service = get_graph_service()
    if not service:
        raise HTTPException(status_code=503, detail="Graph service not available")

    graph = service.get_skill_graph(skill_name)

    # If we got zero results the skill probably doesn't exist
    if not graph["related_skills"] and not graph["jobs"]:
        raise HTTPException(
            status_code=404,
            detail=f"Skill '{skill_name}' not found in the knowledge graph",
        )

    return graph


@router.get(
    "/stats",
    summary="Graph statistics",
    responses={
        503: {
            "description": "Neo4j unavailable",
            "content": {"application/json": {"example": {"detail": "Graph service not available"}}},
        },
    },
)
async def graph_stats():
    """Return counts of nodes and relationships in the graph."""
    service = get_graph_service()
    if not service:
        raise HTTPException(status_code=503, detail="Graph service not available")

    return service.get_graph_stats()
