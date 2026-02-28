"""
Pydantic schemas for query parsing and conversion.

Used for request/response validation in the query API.
"""

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    """User's natural-language search query."""

    query: str = Field(
        ...,
        min_length=1,
        description="Natural-language query, e.g. 'python ml jobs in bangalore'",
    )

    model_config = {"json_schema_extra": {
        "example": {"query": "python and docker jobs in bangalore"}
    }}


class ExtractedEntities(BaseModel):
    """Entities extracted from a user query."""

    skills: list[str] = Field(default_factory=list, description="Matched skill names")
    locations: list[str] = Field(default_factory=list, description="Matched location names")
    raw_query: str = Field(..., description="Original query text")


class CypherQuery(BaseModel):
    """Generated Cypher query ready for Neo4j execution."""

    cypher: str = Field(..., description="The Cypher query string")
    parameters: dict = Field(default_factory=dict, description="Query parameters")
    explanation: str = Field(..., description="Human-readable explanation of the query")


class ParsedQueryResponse(BaseModel):
    """Full response for a parsed query: entities + Cypher."""

    query: str
    entities: ExtractedEntities
    cypher: CypherQuery
