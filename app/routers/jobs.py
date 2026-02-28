"""
Jobs API router.

Endpoints:
  GET /api/v1/jobs       — list all jobs (optional ?q= keyword filter)
  GET /api/v1/jobs/{id}  — get a single job by ID
"""

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from models.job import JobListResponse, JobSchema
from services.data_loader import get_data_loader

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/jobs",
    tags=["Jobs"],
)


@router.get(
    "",
    response_model=JobListResponse,
    summary="List / search jobs",
    responses={
        200: {"description": "A list of matching jobs with count"},
    },
)
async def list_jobs(
    q: Optional[str] = Query(
        default=None,
        description="Optional keyword to filter jobs",
    ),
) -> JobListResponse:
    """
    Return all jobs, or filter by keyword across title,
    description, skills, and location.
    """
    loader = get_data_loader()

    if q:
        logger.info("Searching jobs with keyword: %s", q)
        jobs = loader.search(q)
    else:
        jobs = loader.get_all()

    return JobListResponse(count=len(jobs), jobs=jobs)


@router.get(
    "/{job_id}",
    response_model=JobSchema,
    summary="Get job by ID",
    responses={
        200: {"description": "Job details"},
        404: {
            "description": "Job not found",
            "content": {
                "application/json": {
                    "example": {"detail": "Job not found"}
                }
            },
        },
    },
)
async def get_job(job_id: int) -> JobSchema:
    """Return a single job by its unique ID."""
    loader = get_data_loader()
    job = loader.get_by_id(job_id)

    if job is None:
        logger.warning("Job not found: id=%d", job_id)
        raise HTTPException(status_code=404, detail="Job not found")

    return job
