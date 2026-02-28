"""
Pydantic schemas for semantic expansion responses.
"""

from pydantic import BaseModel, Field


class SimilarSkill(BaseModel):
    """A skill found via semantic or graph similarity."""

    skill: str = Field(..., description="Skill name")
    score: float = Field(..., description="Similarity score (0-1)")
    source: str = Field(
        ..., description="How it was found: 'direct', 'semantic', or 'graph'"
    )


class ExpandedQueryResponse(BaseModel):
    """Full response for an expanded query."""

    query: str = Field(..., description="Original query text")
    original_skills: list[str] = Field(
        default_factory=list, description="Skills from direct entity extraction"
    )
    expanded_skills: list[SimilarSkill] = Field(
        default_factory=list, description="All skills (direct + semantic + graph)"
    )
    locations: list[str] = Field(default_factory=list)
    cypher: dict = Field(
        default_factory=dict, description="Generated Cypher using expanded skills"
    )
