"""
Pydantic schemas for IR evaluation metrics.

Used for:
  - Defining evaluation queries with ground-truth labels
  - Returning per-query and aggregated metrics
"""

from pydantic import BaseModel, Field


class EvalQuery(BaseModel):
    """A single evaluation query with ground-truth relevant job IDs."""

    query: str = Field(..., min_length=1, description="Search query")
    relevant_ids: list[int] = Field(
        ..., min_length=1, description="Ground-truth relevant job IDs"
    )


class EvalRequest(BaseModel):
    """Request to run evaluation across multiple queries."""

    queries: list[EvalQuery] = Field(
        ..., min_length=1, description="List of evaluation queries"
    )
    k: int = Field(default=10, ge=1, le=50, description="Cutoff for @K metrics")

    model_config = {"json_schema_extra": {
        "example": {
            "queries": [
                {
                    "query": "python machine learning",
                    "relevant_ids": [1, 6, 9, 18],
                },
                {
                    "query": "data engineering spark",
                    "relevant_ids": [2, 12, 19],
                },
            ],
            "k": 5,
        }
    }}


class EvalQueryResult(BaseModel):
    """Metrics for a single evaluation query."""

    query: str
    precision_at_k: float = Field(..., description="Precision@K")
    recall_at_k: float = Field(..., description="Recall@K")
    ndcg_at_k: float = Field(..., description="nDCG@K")
    retrieved_ids: list[int] = Field(
        default_factory=list, description="Top-K retrieved job IDs"
    )
    relevant_found: int = Field(
        ..., description="How many relevant docs were in top-K"
    )


class EvalResponse(BaseModel):
    """Aggregated evaluation results."""

    k: int
    num_queries: int
    mean_precision: float = Field(..., description="Mean Precision@K")
    mean_recall: float = Field(..., description="Mean Recall@K")
    mean_ndcg: float = Field(..., description="Mean nDCG@K")
    per_query: list[EvalQueryResult]
