"""
Semantic expander — merges results from three sources:
  1. Direct entity extraction  (Module 4)
  2. Semantic similarity via SBERT  (this module)
  3. Knowledge graph co-occurrence  (Module 3, optional)

Produces a deduplicated, ranked list of expanded skills.
"""

import logging
from typing import Optional

from models.expansion import SimilarSkill
from services.embedding_service import get_embedding_service
from services.graph_service import get_graph_service

logger = logging.getLogger(__name__)


class SemanticExpander:
    """
    Expands a set of extracted skills by finding
    semantically and graph-related alternatives.
    """

    def expand(
        self,
        query: str,
        direct_skills: list[str],
        top_k: int = 5,
        similarity_threshold: float = 0.3,
    ) -> list[SimilarSkill]:
        """
        Expand skills from multiple sources.

        Args:
            query: Original user query text.
            direct_skills: Skills from entity extraction.
            top_k: Max semantic matches per query term.
            similarity_threshold: Min cosine similarity.

        Returns:
            Deduplicated list of SimilarSkill objects.
        """
        seen: dict[str, SimilarSkill] = {}

        # ── 1. Direct matches (score = 1.0) ──────────────────
        for skill in direct_skills:
            seen[skill.lower()] = SimilarSkill(
                skill=skill, score=1.0, source="direct"
            )

        # ── 2. Semantic similarity via SBERT ─────────────────
        embedding_svc = get_embedding_service()
        if embedding_svc:
            try:
                # Search for similar skills using the full query
                semantic_results = embedding_svc.find_similar_skills(
                    query, top_k=top_k, threshold=similarity_threshold
                )
                for skill_name, score in semantic_results:
                    key = skill_name.lower()
                    if key not in seen:
                        seen[key] = SimilarSkill(
                            skill=skill_name, score=round(score, 4), source="semantic"
                        )
                    else:
                        # Update score if semantic score is different but keep
                        # direct source priority
                        if seen[key].source != "direct" and score > seen[key].score:
                            seen[key] = SimilarSkill(
                                skill=skill_name, score=round(score, 4), source="semantic"
                            )

                # Also search per individual skill for broader expansion
                for skill in direct_skills:
                    per_skill = embedding_svc.find_similar_skills(
                        skill, top_k=top_k, threshold=similarity_threshold
                    )
                    for skill_name, score in per_skill:
                        key = skill_name.lower()
                        if key not in seen:
                            seen[key] = SimilarSkill(
                                skill=skill_name, score=round(score, 4), source="semantic"
                            )

            except Exception as exc:
                logger.warning("Semantic expansion failed: %s", exc)

        # ── 3. Knowledge graph co-occurrence ─────────────────
        graph_svc = get_graph_service()
        if graph_svc:
            try:
                for skill in direct_skills:
                    related = graph_svc.get_related_skills(skill)
                    for rec in related:
                        name = rec.get("name", "")
                        weight = rec.get("score", 0)
                        key = name.lower()
                        if key and key not in seen:
                            # Normalize graph weight to 0-1 range
                            normalized = min(weight / 10.0, 1.0)
                            seen[key] = SimilarSkill(
                                skill=name, score=round(normalized, 4), source="graph"
                            )
            except Exception as exc:
                logger.warning("Graph expansion failed: %s", exc)

        # ── Sort by score descending ─────────────────────────
        result = sorted(seen.values(), key=lambda s: s.score, reverse=True)
        logger.info(
            "Expanded '%s': %d direct → %d total skills",
            query, len(direct_skills), len(result),
        )
        return result


# ── Module-level singleton ───────────────────────────────────
_expander_instance = SemanticExpander()


def get_semantic_expander() -> SemanticExpander:
    """Return the singleton SemanticExpander."""
    return _expander_instance
