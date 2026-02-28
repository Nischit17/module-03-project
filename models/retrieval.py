"""
Pydantic schemas for search/retrieval responses.
"""

import time
from pydantic import BaseModel, Field
from typing import Optional


class SearchRequest(BaseModel):
    """Search request from the user."""

    query: str = Field(..., min_length=1, description="Natural-language search query")
    top_k: int = Field(default=10, ge=1, le=50, description="Max results to return")
    min_score: float = Field(default=0.0, ge=0.0, le=1.0, description="Minimum relevance score")

    model_config = {"json_schema_extra": {
        "example": {"query": "python machine learning in bangalore", "top_k": 10}
    }}


class RetrievedJob(BaseModel):
    """A single job result with relevance scoring."""

    id: int
    title: str
    description: str
    skills: list[str] = Field(default_factory=list)
    location: str = ""
    relevance_score: float = Field(..., description="Composite relevance score (0-1)")
    match_sources: list[str] = Field(
        default_factory=list,
        description="How the job was found: 'keyword', 'semantic', 'graph'",
    )
    keyword_score: float = Field(default=0.0, description="Keyword match score")
    semantic_score: float = Field(default=0.0, description="SBERT similarity score")
    graph_score: float = Field(default=0.0, description="Graph retrieval score")


class SearchResponse(BaseModel):
    """Complete search response with results and metadata."""

    query: str
    total_results: int
    results: list[RetrievedJob] = Field(default_factory=list)
    expanded_skills: list[str] = Field(
        default_factory=list, description="Skills used after expansion"
    )
    elapsed_ms: float = Field(default=0.0, description="Query time in milliseconds")
