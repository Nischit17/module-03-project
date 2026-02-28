"""
Hybrid retrieval engine — combines graph, keyword, and
semantic retrieval into a single ranked result set.

Scoring weights:
  - Semantic (SBERT cosine sim):  0.4
  - Keyword  (text matching):     0.3
  - Graph    (KG Cypher):         0.3

Falls back gracefully when Neo4j or SBERT is unavailable.
"""

import logging
import time
from typing import Any, Optional

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

from models.retrieval import RetrievedJob, SearchResponse
from services.data_loader import get_data_loader
from services.embedding_service import get_embedding_service
from services.entity_extractor import get_entity_extractor
from services.graph_service import get_graph_service
from services.query_generator import get_query_generator
from services.semantic_expander import get_semantic_expander

logger = logging.getLogger(__name__)

# ── Score weights ────────────────────────────────────────────
W_SEMANTIC = 0.4
W_KEYWORD = 0.3
W_GRAPH = 0.3


class HybridRetrievalEngine:
    """
    Orchestrates the full search pipeline:
      1. Extract entities
      2. Expand via SBERT + KG
      3. Retrieve from keyword, semantic, and graph channels
      4. Merge, score, rank, return
    """

    def search(
        self,
        query: str,
        top_k: int = 10,
        min_score: float = 0.0,
    ) -> SearchResponse:
        """Execute a hybrid search and return ranked results."""
        start = time.perf_counter()

        # ── 1. Extract & Expand ──────────────────────────────
        extractor = get_entity_extractor()
        entities = extractor.extract(query)

        expander = get_semantic_expander()
        expanded = expander.expand(
            query=query,
            direct_skills=entities.skills,
            top_k=8,
        )
        expanded_skill_names = [s.skill for s in expanded]

        # ── 2. Keyword retrieval ─────────────────────────────
        keyword_results = self._keyword_retrieve(query, expanded_skill_names)

        # ── 3. Semantic scoring ──────────────────────────────
        semantic_scores = self._semantic_score(query)

        # ── 4. Graph retrieval ───────────────────────────────
        graph_results = self._graph_retrieve(expanded_skill_names, entities.locations)

        # ── 5. Merge all results ─────────────────────────────
        merged = self._merge(keyword_results, semantic_scores, graph_results)

        # ── 6. Filter & rank ─────────────────────────────────
        ranked = sorted(merged.values(), key=lambda j: j.relevance_score, reverse=True)
        if min_score > 0:
            ranked = [j for j in ranked if j.relevance_score >= min_score]
        ranked = ranked[:top_k]

        elapsed = (time.perf_counter() - start) * 1000

        return SearchResponse(
            query=query,
            total_results=len(ranked),
            results=ranked,
            expanded_skills=expanded_skill_names,
            elapsed_ms=round(elapsed, 2),
        )

    # ── Channel 1: Keyword ───────────────────────────────────

    def _keyword_retrieve(
        self, query: str, skills: list[str]
    ) -> dict[int, dict[str, Any]]:
        """
        Search the static dataset by keyword.
        Returns {job_id: {job_data, score}}.
        """
        loader = get_data_loader()
        results: dict[int, dict[str, Any]] = {}

        # Search by the full query
        matches = loader.search(query)
        for job in matches:
            results[job.id] = {
                "job": job,
                "score": 0.6,  # base score for query match
            }

        # Boost for each expanded skill match
        for skill in skills:
            skill_matches = loader.search(skill)
            for job in skill_matches:
                if job.id in results:
                    results[job.id]["score"] = min(results[job.id]["score"] + 0.1, 1.0)
                else:
                    results[job.id] = {"job": job, "score": 0.4}

        return results

    # ── Channel 2: Semantic ──────────────────────────────────

    def _semantic_score(self, query: str) -> dict[int, float]:
        """
        Score every job by cosine similarity between the query
        embedding and the job's title+description embedding.
        Returns {job_id: score}.
        """
        emb_service = get_embedding_service()
        if not emb_service:
            logger.info("Embedding service unavailable — skipping semantic scoring")
            return {}

        loader = get_data_loader()
        all_jobs = loader.get_all()

        try:
            query_vec = emb_service.encode(query).reshape(1, -1)
            job_texts = [f"{j.title} {j.description}" for j in all_jobs]
            job_vecs = emb_service._model.encode(
                job_texts, convert_to_numpy=True, show_progress_bar=False
            )
            sims = cosine_similarity(query_vec, job_vecs)[0]

            return {
                all_jobs[i].id: float(sims[i])
                for i in range(len(all_jobs))
                if sims[i] > 0.1  # skip very low
            }
        except Exception as exc:
            logger.warning("Semantic scoring failed: %s", exc)
            return {}

    # ── Channel 3: Graph ─────────────────────────────────────

    def _graph_retrieve(
        self, skills: list[str], locations: list[str]
    ) -> dict[int, float]:
        """
        Query Neo4j for matching jobs.
        Returns {job_id: score}.
        """
        graph_service = get_graph_service()
        if not graph_service:
            logger.info("Graph service unavailable — skipping graph retrieval")
            return {}

        try:
            results: dict[int, float] = {}
            for skill in skills[:5]:  # limit to avoid too many queries
                jobs = graph_service.get_jobs_for_skill(skill)
                for rec in jobs:
                    job_id = rec.get("id")
                    if job_id:
                        results[job_id] = min(results.get(job_id, 0) + 0.3, 1.0)
            return results
        except Exception as exc:
            logger.warning("Graph retrieval failed: %s", exc)
            return {}

    # ── Merge ────────────────────────────────────────────────

    def _merge(
        self,
        keyword_results: dict[int, dict[str, Any]],
        semantic_scores: dict[int, float],
        graph_scores: dict[int, float],
    ) -> dict[int, RetrievedJob]:
        """
        Merge results from all channels, compute composite
        score, and return deduplicated job map.
        """
        loader = get_data_loader()
        merged: dict[int, RetrievedJob] = {}

        # Collect all job IDs
        all_ids = set(keyword_results.keys()) | set(semantic_scores.keys()) | set(graph_scores.keys())

        for job_id in all_ids:
            # Get base job data
            job = None
            sources: list[str] = []

            kw_score = 0.0
            sem_score = 0.0
            gr_score = 0.0

            # Keyword channel
            if job_id in keyword_results:
                job = keyword_results[job_id]["job"]
                kw_score = keyword_results[job_id]["score"]
                sources.append("keyword")

            # Semantic channel
            if job_id in semantic_scores:
                sem_score = semantic_scores[job_id]
                sources.append("semantic")

            # Graph channel
            if job_id in graph_scores:
                gr_score = graph_scores[job_id]
                sources.append("graph")

            # Get job data if not from keyword channel
            if job is None:
                job = loader.get_by_id(job_id)
                if job is None:
                    continue

            # Composite score
            composite = (W_SEMANTIC * sem_score) + (W_KEYWORD * kw_score) + (W_GRAPH * gr_score)

            merged[job_id] = RetrievedJob(
                id=job.id,
                title=job.title,
                description=job.description,
                skills=job.skills,
                location=job.location,
                relevance_score=round(composite, 4),
                match_sources=sources,
                keyword_score=round(kw_score, 4),
                semantic_score=round(sem_score, 4),
                graph_score=round(gr_score, 4),
            )

        return merged


# ── Module-level singleton ───────────────────────────────────
_engine_instance = HybridRetrievalEngine()


def get_retrieval_engine() -> HybridRetrievalEngine:
    """Return the singleton retrieval engine."""
    return _engine_instance
