"""
Pydantic schemas for Job records.

Used for:
  - validating data loaded from JSON
  - serialising API responses
"""

from pydantic import BaseModel, Field


class JobSchema(BaseModel):
    """Schema for a single job posting."""

    id: int = Field(..., description="Unique job identifier")
    title: str = Field(..., description="Job title")
    description: str = Field(..., description="Detailed job description")
    skills: list[str] = Field(default_factory=list, description="Required skills")
    location: str = Field(..., description="Job location")

    model_config = {"json_schema_extra": {
        "example": {
            "id": 1,
            "title": "ML Engineer",
            "description": "Build production ML systems.",
            "skills": ["Python", "TensorFlow"],
            "location": "Bangalore, India",
        }
    }}


class JobListResponse(BaseModel):
    """Wrapper for a list of jobs returned by the API."""

    count: int = Field(..., description="Number of jobs returned")
    jobs: list[JobSchema] = Field(default_factory=list)
