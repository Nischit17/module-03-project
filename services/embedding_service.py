"""
Embedding service — encodes text into dense vectors
using Sentence-BERT and finds semantically similar skills.

Uses the lightweight `all-MiniLM-L6-v2` model (~80 MB).
Pre-computes embeddings for all known skills on initialization.
"""

import json
import logging
from pathlib import Path
from typing import Optional

import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)

# ── Default dataset path ─────────────────────────────────────
_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "jobs.json"

# ── Default model name ───────────────────────────────────────
_DEFAULT_MODEL = "all-MiniLM-L6-v2"


class EmbeddingService:
    """
    Manages a Sentence-BERT model and provides skill-similarity
    search via cosine similarity over pre-computed embeddings.
    """

    def __init__(
        self,
        model_name: str = _DEFAULT_MODEL,
        data_path: Path = _DATA_PATH,
    ) -> None:
        self._model_name = model_name
        self._model: Optional[SentenceTransformer] = None
        self._skill_names: list[str] = []
        self._skill_embeddings: Optional[np.ndarray] = None
        self._data_path = data_path

    def initialize(self) -> None:
        """Load the model and pre-compute skill embeddings."""
        logger.info("Loading Sentence-BERT model: %s", self._model_name)
        self._model = SentenceTransformer(self._model_name)

        # Collect unique skills from dataset
        self._skill_names = self._load_skill_names()
        logger.info("Pre-computing embeddings for %d skills", len(self._skill_names))

        # Compute embeddings as a 2D numpy array
        self._skill_embeddings = self._model.encode(
            self._skill_names,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        logger.info("Embedding service ready")

    def _load_skill_names(self) -> list[str]:
        """Extract unique skill names from the dataset."""
        raw = json.loads(self._data_path.read_text(encoding="utf-8"))
        skills: set[str] = set()
        for job in raw:
            for skill in job.get("skills", []):
                skills.add(skill.strip())
        return sorted(skills)

    # ── Public API ───────────────────────────────────────────

    def encode(self, text: str) -> np.ndarray:
        """Encode a single text string into a dense vector."""
        if self._model is None:
            raise RuntimeError("EmbeddingService not initialized. Call initialize() first.")
        return self._model.encode(text, convert_to_numpy=True, show_progress_bar=False)

    def find_similar_skills(
        self,
        query: str,
        top_k: int = 5,
        threshold: float = 0.3,
    ) -> list[tuple[str, float]]:
        """
        Find skills semantically similar to the query.

        Args:
            query: Text to find similar skills for.
            top_k: Maximum number of results.
            threshold: Minimum cosine similarity to include.

        Returns:
            List of (skill_name, similarity_score) tuples,
            sorted by score descending.
        """
        if self._model is None or self._skill_embeddings is None:
            raise RuntimeError("EmbeddingService not initialized. Call initialize() first.")

        # Encode query
        query_embedding = self._model.encode(
            query, convert_to_numpy=True, show_progress_bar=False
        ).reshape(1, -1)

        # Compute similarities
        similarities = cosine_similarity(query_embedding, self._skill_embeddings)[0]

        # Rank and filter
        scored = [
            (self._skill_names[i], float(similarities[i]))
            for i in range(len(self._skill_names))
            if similarities[i] >= threshold
        ]
        scored.sort(key=lambda x: x[1], reverse=True)

        return scored[:top_k]

    def get_all_skill_names(self) -> list[str]:
        """Return all known skill names."""
        return self._skill_names.copy()

    def add_skills(self, new_skills: list[str]) -> int:
        """
        Add new skills to the embedding index.

        Only encodes skills not already known. Returns
        the count of skills actually added.
        """
        if self._model is None or self._skill_embeddings is None:
            raise RuntimeError("EmbeddingService not initialized.")

        existing = set(self._skill_names)
        to_add = [s.strip() for s in new_skills if s.strip() not in existing]

        if not to_add:
            return 0

        new_embeddings = self._model.encode(
            to_add, convert_to_numpy=True, show_progress_bar=False
        )
        self._skill_names.extend(to_add)
        self._skill_embeddings = np.vstack([self._skill_embeddings, new_embeddings])
        logger.info("Added %d new skills to embedding index (total: %d)", len(to_add), len(self._skill_names))
        return len(to_add)


# ── Module-level singleton ───────────────────────────────────
_embedding_service_instance: Optional[EmbeddingService] = None


def get_embedding_service() -> Optional[EmbeddingService]:
    """Return the singleton EmbeddingService (may be None)."""
    return _embedding_service_instance


def init_embedding_service(
    model_name: str = _DEFAULT_MODEL,
    data_path: Path = _DATA_PATH,
) -> EmbeddingService:
    """Create, initialize, and cache the singleton EmbeddingService."""
    global _embedding_service_instance
    service = EmbeddingService(model_name=model_name, data_path=data_path)
    service.initialize()
    _embedding_service_instance = service
    return service
