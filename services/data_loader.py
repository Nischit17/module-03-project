"""
Data loader service.

Reads the static jobs dataset from disk and provides
in-memory query methods.  Uses a module-level singleton
so the file is read only once per process.

Extended in Module 10 with add_job / persist for real-time ingestion.
"""

import json
import logging
from pathlib import Path
from typing import Optional

from models.job import JobSchema

logger = logging.getLogger(__name__)

# ── Default dataset path (relative to project root) ─────────
_DEFAULT_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "jobs.json"


class DataLoader:
    """
    Loads job records from a JSON file and exposes
    simple query helpers.
    """

    def __init__(self, data_path: Path = _DEFAULT_DATA_PATH) -> None:
        self._data_path = data_path
        self._jobs: list[JobSchema] = []
        self._load()

    # ── Private ──────────────────────────────────────────────

    def _load(self) -> None:
        """Read and validate the JSON dataset."""
        logger.info("Loading dataset from %s", self._data_path)
        try:
            raw = json.loads(self._data_path.read_text(encoding="utf-8"))
            self._jobs = [JobSchema(**record) for record in raw]
            logger.info("Loaded %d job records", len(self._jobs))
        except FileNotFoundError:
            logger.error("Dataset file not found: %s", self._data_path)
            raise
        except json.JSONDecodeError as exc:
            logger.error("Invalid JSON in dataset: %s", exc)
            raise

    # ── Public API ───────────────────────────────────────────

    def get_all(self) -> list[JobSchema]:
        """Return every job record."""
        return self._jobs

    def get_by_id(self, job_id: int) -> Optional[JobSchema]:
        """Return a single job by its ID, or None."""
        for job in self._jobs:
            if job.id == job_id:
                return job
        return None

    def search(self, keyword: str) -> list[JobSchema]:
        """
        Case-insensitive keyword search across title,
        description, skills, and location.
        """
        keyword_lower = keyword.lower()
        results: list[JobSchema] = []
        for job in self._jobs:
            searchable = " ".join([
                job.title,
                job.description,
                " ".join(job.skills),
                job.location,
            ]).lower()
            if keyword_lower in searchable:
                results.append(job)
        return results

    # ── Ingestion methods (Module 10) ────────────────────────

    def next_id(self) -> int:
        """Return the next available job ID."""
        if not self._jobs:
            return 1
        return max(j.id for j in self._jobs) + 1

    def add_job(self, job: JobSchema) -> None:
        """Add a new job to the in-memory store."""
        # Check for duplicate ID
        if self.get_by_id(job.id) is not None:
            raise ValueError(f"Job with id={job.id} already exists")
        self._jobs.append(job)
        logger.info("Added job id=%d: %s", job.id, job.title)

    def persist(self) -> None:
        """Save the current in-memory jobs back to the JSON file."""
        data = [job.model_dump() for job in self._jobs]
        self._data_path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        logger.info("Persisted %d jobs to %s", len(self._jobs), self._data_path)


# ── Module-level singleton ───────────────────────────────────
_loader_instance: Optional[DataLoader] = None


def get_data_loader() -> DataLoader:
    """Return (or create) the singleton DataLoader instance."""
    global _loader_instance
    if _loader_instance is None:
        _loader_instance = DataLoader()
    return _loader_instance

