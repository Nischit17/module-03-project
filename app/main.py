"""
FastAPI application entry-point.

Configures logging, creates the app instance, and
registers all routes.
"""

import logging
import pathlib
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.routers import jobs as jobs_router
from app.routers import graph as graph_router
from app.routers import query as query_router
from app.routers import search as search_router
from app.routers import ingestion as ingestion_router
from app.routers import evaluation as evaluation_router

# ── Settings ─────────────────────────────────────────────────
settings = get_settings()


# ── Logging ──────────────────────────────────────────────────
def _configure_logging() -> None:
    """Set up root logger with a consistent format."""
    logging.basicConfig(
        level=settings.LOG_LEVEL,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


# ── OpenAPI tag metadata ─────────────────────────────────────
openapi_tags = [
    {
        "name": "System",
        "description": "Health checks and system status endpoints.",
    },
    {
        "name": "Jobs",
        "description": "Browse and search the static job postings dataset.",
    },
    {
        "name": "Knowledge Graph",
        "description": "Explore skills, relationships, and graph statistics via Neo4j.",
    },
    {
        "name": "Query Conversion",
        "description": "Parse natural-language queries into graph entities and Cypher queries. Includes semantic expansion.",
    },
    {
        "name": "Search",
        "description": "Hybrid retrieval engine combining keyword matching, semantic similarity (SBERT), and knowledge graph traversal.",
    },
    {
        "name": "Ingestion",
        "description": "Real-time job data ingestion from manual submissions or external APIs.",
    },
    {
        "name": "Evaluation",
        "description": "Information retrieval evaluation metrics: Precision@K, Recall@K, nDCG@K.",
    },
]

# ── App description (Markdown for Swagger UI) ────────────────
APP_DESCRIPTION = """
# Semantic Query Expansion API

A production-grade API that converts natural-language job-search queries into
knowledge-graph queries, expands them using **Sentence-BERT** embeddings, and
retrieves results via a **hybrid retrieval engine**.

## Architecture

| Layer | Technology |
|-------|-----------|
| API Framework | FastAPI |
| Knowledge Graph | Neo4j |
| Embeddings | Sentence-BERT (all-MiniLM-L6-v2) |
| Similarity | Scikit-learn cosine similarity |

## Modules

1. **Jobs** — browse 20 curated job postings
2. **Knowledge Graph** — explore skill relationships and co-occurrence
3. **Query Conversion** — extract entities, generate Cypher
4. **Semantic Expansion** — SBERT-powered skill discovery
5. **Hybrid Search** — weighted multi-channel retrieval
6. **Real-Time Ingestion** — ingest live data from external APIs
7. **Evaluation** — IR metrics (Precision@K, Recall@K, nDCG@K)

---
*Built using FastAPI, Neo4j, and Sentence-Transformers*
"""


# ── Lifespan (startup / shutdown) ────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Handles application startup and shutdown events.
    Initializes Neo4j connection and SBERT model.
    """
    _configure_logging()
    logger = logging.getLogger(__name__)
    logger.info(
        "🚀  %s starting  (env=%s, debug=%s)",
        settings.APP_NAME,
        settings.APP_ENV,
        settings.DEBUG,
    )

    # ── Neo4j (graceful — API still works if Neo4j is down) ──
    from services.graph_service import init_graph_service, close_graph_service
    try:
        init_graph_service(
            settings.NEO4J_URI, settings.NEO4J_USER, settings.NEO4J_PASSWORD
        )
        logger.info("Neo4j connected")
    except Exception as exc:
        logger.warning("Neo4j unavailable — graph endpoints will return 503: %s", exc)

    # ── SBERT Embedding Service (graceful) ───────────────────
    from services.embedding_service import init_embedding_service
    try:
        init_embedding_service()
        logger.info("Embedding service ready")
    except Exception as exc:
        logger.warning("Embedding service failed to load: %s", exc)

    yield  # ← application runs here

    close_graph_service()
    logger.info("👋  %s shutting down", settings.APP_NAME)


# ── App Instance ─────────────────────────────────────────────
app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description=APP_DESCRIPTION,
    lifespan=lifespan,
    openapi_tags=openapi_tags,
    contact={
        "name": "Semantic Query Expansion Team",
        "url": "https://github.com/semantic-query-expansion",
    },
    license_info={
        "name": "MIT License",
        "url": "https://opensource.org/licenses/MIT",
    },
)

# ── Register Routers ─────────────────────────────────────────
app.include_router(jobs_router.router)
app.include_router(graph_router.router)
app.include_router(query_router.router)
app.include_router(search_router.router)
app.include_router(ingestion_router.router)
app.include_router(evaluation_router.router)

# ── Static Files ─────────────────────────────────────────────
_static_dir = pathlib.Path(__file__).resolve().parent.parent / "static"
if _static_dir.is_dir():
    app.mount("/static", StaticFiles(directory=str(_static_dir)), name="static")


# ── Custom exception handler ────────────────────────────────
@app.exception_handler(404)
async def not_found_handler(request: Request, exc):
    """
    Return a clear JSON 404.
    If the exception comes from an HTTPException (router-raised),
    preserve the original detail message.
    """
    from fastapi.exceptions import HTTPException as FastAPIHTTPException

    # Router-raised HTTPException — preserve its detail
    if isinstance(exc, FastAPIHTTPException) and exc.detail != "Not Found":
        return JSONResponse(
            status_code=404,
            content={"detail": exc.detail},
        )

    # Unknown route — helpful fallback
    return JSONResponse(
        status_code=404,
        content={
            "detail": "Not Found",
            "path": str(request.url.path),
            "hint": "Visit /docs for the full API reference.",
        },
    )


# ── Routes ───────────────────────────────────────────────────
@app.get(
    "/",
    summary="API root — redirects to documentation",
    tags=["System"],
    include_in_schema=False,
)
async def root():
    """Redirect to the interactive Swagger UI documentation."""
    return RedirectResponse(url="/docs")


@app.get(
    "/dashboard",
    response_class=HTMLResponse,
    summary="Frontend dashboard",
    tags=["System"],
    include_in_schema=False,
)
async def dashboard():
    """Serve the interactive frontend dashboard."""
    html_path = _static_dir / "index.html"
    return HTMLResponse(content=html_path.read_text(), status_code=200)


@app.get(
    "/health",
    summary="Health check",
    tags=["System"],
    responses={
        200: {
            "description": "API is healthy",
            "content": {
                "application/json": {
                    "example": {"status": "OK", "environment": "development"}
                }
            },
        }
    },
)
async def health_check() -> JSONResponse:
    """
    Returns the health status of the API along with the
    current environment label.
    """
    return JSONResponse(
        content={
            "status": "OK",
            "environment": settings.APP_ENV,
        }
    )
