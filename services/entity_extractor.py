"""
Entity extractor — identifies skills and locations in a
natural-language query by matching against a known dictionary
built from the jobs dataset.

Handles:
  - Case-insensitive matching
  - Multi-word entities (e.g. "Apache Spark", "Machine Learning")
  - Common aliases  (e.g. "ml" → "Machine Learning")
"""

import json
import logging
import re
from pathlib import Path
from typing import Optional

from models.query import ExtractedEntities

logger = logging.getLogger(__name__)

# ── Default dataset path ─────────────────────────────────────
_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "jobs.json"

# ── Common aliases / abbreviations ───────────────────────────
_SKILL_ALIASES: dict[str, str] = {
    "ml": "Machine Learning",
    "ai": "Artificial Intelligence",
    "dl": "Deep Learning",
    "js": "JavaScript",
    "ts": "TypeScript",
    "k8s": "Kubernetes",
    "postgres": "PostgreSQL",
    "mongo": "MongoDB",
    "tf": "TensorFlow",
    "nlp": "NLP",
    "bert": "BERT",
    "react": "React",
    "node": "Node.js",
    "fastapi": "FastAPI",
    "pyspark": "PySpark",
    "sklearn": "Scikit-learn",
    "scikit-learn": "Scikit-learn",
    "xgboost": "XGBoost",
}

# ── Stop words to ignore ─────────────────────────────────────
_STOP_WORDS = {
    "a", "an", "the", "in", "at", "on", "for", "and", "or",
    "of", "to", "with", "jobs", "job", "role", "roles",
    "position", "positions", "find", "search", "looking",
    "want", "need", "show", "get", "me", "i", "near",
    "related", "using", "based", "engineer", "developer",
}


class EntityExtractor:
    """
    Extracts known skills and locations from free-text queries.

    Initialized with the canonical skill/location lists from
    the jobs dataset.
    """

    def __init__(self, data_path: Path = _DATA_PATH) -> None:
        self._skills: dict[str, str] = {}      # lowercase → canonical
        self._locations: dict[str, str] = {}    # lowercase key → canonical
        self._multi_word_skills: list[tuple[str, str]] = []  # (lower, canonical)
        self._load_dictionaries(data_path)

    def _load_dictionaries(self, data_path: Path) -> None:
        """Build lookup dicts from the dataset."""
        raw = json.loads(data_path.read_text(encoding="utf-8"))

        # Skills
        all_skills: set[str] = set()
        for job in raw:
            for skill in job.get("skills", []):
                all_skills.add(skill.strip())

        for skill in all_skills:
            key = skill.lower()
            self._skills[key] = skill
            # Track multi-word skills separately for phrase matching
            if " " in skill:
                self._multi_word_skills.append((key, skill))

        # Add aliases → canonical
        for alias, canonical in _SKILL_ALIASES.items():
            self._skills[alias.lower()] = canonical

        # Locations — extract city names for flexible matching
        all_locations: set[str] = set()
        for job in raw:
            loc = job.get("location", "").strip()
            if loc:
                all_locations.add(loc)

        for loc in all_locations:
            self._locations[loc.lower()] = loc
            # Also index just the city name (before comma)
            city = loc.split(",")[0].strip()
            if city:
                self._locations[city.lower()] = loc

        logger.info(
            "EntityExtractor loaded: %d skills, %d locations",
            len(self._skills), len(all_locations),
        )

    def extract(self, query: str) -> ExtractedEntities:
        """
        Extract skills and locations from a query string.

        Strategy:
          1. Check for multi-word matches first (greedy)
          2. Then tokenise remaining text and match single words
          3. Apply alias resolution
        """
        query_lower = query.lower().strip()
        found_skills: list[str] = []
        found_locations: list[str] = []
        consumed: set[str] = set()  # track matched phrases

        # ── Phase 1: Multi-word skill matching ───────────────
        for lower_skill, canonical in self._multi_word_skills:
            if lower_skill in query_lower:
                if canonical not in found_skills:
                    found_skills.append(canonical)
                consumed.add(lower_skill)

        # ── Phase 2: Location matching ───────────────────────
        for loc_key, canonical_loc in self._locations.items():
            if loc_key in query_lower and canonical_loc not in found_locations:
                found_locations.append(canonical_loc)

        # ── Phase 3: Single-word token matching ──────────────
        tokens = re.findall(r"[a-z0-9\-\+\#\.]+", query_lower)
        for token in tokens:
            if token in _STOP_WORDS:
                continue
            # Skip if already consumed as part of a multi-word match
            if any(token in phrase for phrase in consumed):
                continue
            # Skill match
            if token in self._skills:
                canonical = self._skills[token]
                if canonical not in found_skills:
                    found_skills.append(canonical)

        return ExtractedEntities(
            skills=found_skills,
            locations=found_locations,
            raw_query=query,
        )


# ── Module-level singleton ───────────────────────────────────
_extractor_instance: Optional[EntityExtractor] = None


def get_entity_extractor() -> EntityExtractor:
    """Return (or create) the singleton EntityExtractor."""
    global _extractor_instance
    if _extractor_instance is None:
        _extractor_instance = EntityExtractor()
    return _extractor_instance
