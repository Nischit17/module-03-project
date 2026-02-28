"""
Query API router.

Endpoints:
  POST /api/v1/query/parse   — parse query into entities + Cypher
  POST /api/v1/query/expand  — parse + semantic expansion
"""

import logging
from typing import Optional

from fastapi import APIRouter, Query

from models.query import ExtractedEntities, ParsedQueryResponse, QueryRequest
from models.expansion import ExpandedQueryResponse
from services.entity_extractor import get_entity_extractor
from services.query_generator import get_query_generator
from services.semantic_expander import get_semantic_expander

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/query",
    tags=["Query Conversion"],
)


@router.post(
    "/parse",
    response_model=ParsedQueryResponse,
    summary="Parse a natural-language query",
)
async def parse_query(request: QueryRequest) -> ParsedQueryResponse:
    """
    Accept a natural-language query, extract entities
    (skills, locations), and generate the corresponding
    Cypher query for the knowledge graph.
    """
    logger.info("Parsing query: %s", request.query)

    # 1. Extract entities
    extractor = get_entity_extractor()
    entities = extractor.extract(request.query)
    logger.info("Extracted: skills=%s, locations=%s", entities.skills, entities.locations)

    # 2. Generate Cypher
    generator = get_query_generator()
    cypher = generator.generate(entities)
    logger.info("Cypher: %s", cypher.explanation)

    return ParsedQueryResponse(
        query=request.query,
        entities=entities,
        cypher=cypher,
    )


@router.post(
    "/expand",
    response_model=ExpandedQueryResponse,
    summary="Parse and semantically expand a query",
)
async def expand_query(
    request: QueryRequest,
    top_k: Optional[int] = Query(default=5, ge=1, le=20, description="Max similar skills"),
) -> ExpandedQueryResponse:
    """
    Parse a query, extract entities, then expand the skill set
    using:
      - Sentence-BERT semantic similarity
      - Knowledge graph co-occurrence (if available)

    Returns the merged, deduplicated skill list with scores
    and a Cypher query using all expanded skills.
    """
    logger.info("Expanding query: %s (top_k=%d)", request.query, top_k)

    # 1. Extract entities
    extractor = get_entity_extractor()
    entities = extractor.extract(request.query)

    # 2. Semantic expansion
    expander = get_semantic_expander()
    expanded_skills = expander.expand(
        query=request.query,
        direct_skills=entities.skills,
        top_k=top_k,
    )

    # 3. Generate Cypher using ALL expanded skill names
    all_skill_names = [s.skill for s in expanded_skills]
    expanded_entities = ExtractedEntities(
        skills=all_skill_names,
        locations=entities.locations,
        raw_query=request.query,
    )
    generator = get_query_generator()
    cypher = generator.generate(expanded_entities)

    return ExpandedQueryResponse(
        query=request.query,
        original_skills=entities.skills,
        expanded_skills=expanded_skills,
        locations=entities.locations,
        cypher=cypher.model_dump(),
    )
