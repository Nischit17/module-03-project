"""
Pydantic schemas for real-time job ingestion.

Used for:
  - Validating incoming job submissions
  - Serialising ingestion API responses
  - External API fetch requests
"""

from pydantic import BaseModel, Field


class JobIngestRequest(BaseModel):
    """Schema for submitting a new job via the ingestion API."""

    title: str = Field(..., min_length=1, description="Job title")
    description: str = Field(..., min_length=1, description="Job description")
    skills: list[str] = Field(..., min_length=1, description="Required skills")
    location: str = Field(..., min_length=1, description="Job location")

    model_config = {"json_schema_extra": {
        "example": {
            "title": "AI Research Engineer",
            "description": "Conduct research on LLMs and deploy them to production.",
            "skills": ["Python", "PyTorch", "Transformers", "CUDA"],
            "location": "Delhi, India",
        }
    }}


class JobIngestResponse(BaseModel):
    """Response after a successful ingestion."""

    id: int = Field(..., description="Assigned job ID")
    title: str = Field(..., description="Job title")
    status: str = Field(default="ingested", description="Ingestion status")
    graph_updated: bool = Field(
        default=False, description="Whether the knowledge graph was updated"
    )
    embeddings_updated: bool = Field(
        default=False, description="Whether SBERT embeddings were refreshed"
    )


class BatchIngestResponse(BaseModel):
    """Response for batch ingestion."""

    ingested: int = Field(..., description="Number of jobs ingested")
    ids: list[int] = Field(default_factory=list, description="Assigned IDs")
    graph_updated: bool = Field(default=False)
    embeddings_updated: bool = Field(default=False)


class FetchRequest(BaseModel):
    """Request to fetch live data from an external API."""

    query: str = Field(..., min_length=1, description="Search query for the API")
    count: int = Field(default=5, ge=1, le=50, description="Number of jobs to fetch")


class FetchResponse(BaseModel):
    """Response from external API fetch."""

    source: str = Field(..., description="Data source name")
    fetched: int = Field(..., description="Number of jobs retrieved")
    ingested: int = Field(..., description="Number of jobs actually ingested")
    ids: list[int] = Field(default_factory=list, description="Assigned IDs")
