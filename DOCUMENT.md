# Semantic Query Expansion using Knowledge Graph

## A Comprehensive Technical Documentation

**Project Type:** M.Tech Data Engineering — Capstone Project  
**Author:** Nischit D S  
**Technology Stack:** Python 3.13, FastAPI, Neo4j, Sentence-BERT, scikit-learn  
**Test Coverage:** 148 automated tests | 10 modules  

---

## Table of Contents

1. [Problem Statement & Motivation](#1-problem-statement--motivation)
2. [System Architecture](#2-system-architecture)
3. [Technology Stack Deep Dive](#3-technology-stack-deep-dive)
4. [Data Model & Schema](#4-data-model--schema)
5. [Module 1: Project Foundation](#5-module-1-project-foundation)
6. [Module 2: Data Ingestion Layer](#6-module-2-data-ingestion-layer)
7. [Module 3: Knowledge Graph Construction](#7-module-3-knowledge-graph-construction)
8. [Module 4: Query-to-Graph Conversion](#8-module-4-query-to-graph-conversion)
9. [Module 5: Semantic Expansion Engine](#9-module-5-semantic-expansion-engine)
10. [Module 6: Hybrid Retrieval Engine](#10-module-6-hybrid-retrieval-engine)
11. [Module 7: API Documentation](#11-module-7-api-documentation)
12. [Module 8: Containerized Deployment](#12-module-8-containerized-deployment)
13. [Module 9: Interactive Dashboard](#13-module-9-interactive-dashboard)
14. [Module 10: Real-Time Ingestion & Evaluation](#14-module-10-real-time-ingestion--evaluation)
15. [Data Flow Pipeline](#15-data-flow-pipeline)
16. [ML Model: Sentence-BERT Deep Dive](#16-ml-model-sentence-bert-deep-dive)
17. [Hybrid Scoring Algorithm](#17-hybrid-scoring-algorithm)
18. [IR Evaluation Methodology](#18-ir-evaluation-methodology)
19. [API Reference](#19-api-reference)
20. [Testing Strategy](#20-testing-strategy)
21. [Deployment Guide](#21-deployment-guide)
22. [Future Enhancements](#22-future-enhancements)

---

## 1. Problem Statement & Motivation

### 1.1 The Problem

Traditional job search systems rely on **exact keyword matching** — if a user searches for "Python machine learning jobs in Bangalore", the system only finds postings that contain those exact words. This approach has critical limitations:

- **Vocabulary Mismatch:** A job listing might use "ML" instead of "machine learning", or "scikit-learn" instead of "Python ML library" — keyword matching misses these.
- **No Semantic Understanding:** Keywords like "Python" and "PyTorch" are semantically related (both are used in ML), but keyword search treats them as unrelated strings.
- **No Skill Relationships:** Skills have hierarchical and co-occurrence relationships (e.g., if a job requires "TensorFlow", it's likely related to "deep learning") that flat keyword search cannot leverage.

### 1.2 The Solution

This project implements a **Semantic Query Expansion** system that addresses all three limitations by combining:

1. **Knowledge Graph (Neo4j):** Stores skill-job relationships and co-occurrence patterns, enabling graph-based skill discovery.
2. **Sentence-BERT Embeddings:** Encodes skills into a 384-dimensional vector space where semantically similar skills are close together.
3. **Hybrid Retrieval Engine:** Fuses results from keyword matching, semantic similarity, and graph traversal into a unified ranking.

### 1.3 Research Contribution

The key contribution is demonstrating that **semantic query expansion through knowledge graph traversal and transformer embeddings significantly improves retrieval quality** compared to keyword-only search, measured by standard IR metrics (Precision@K, Recall@K, nDCG@K).

---

## 2. System Architecture

### 2.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend Dashboard                       │
│            (HTML/CSS/JS — Sidebar-based Feature Showcase)        │
└──────────────────────────┬──────────────────────────────────────┘
                           │ HTTP/REST
┌──────────────────────────▼──────────────────────────────────────┐
│                      FastAPI Application                        │
│  ┌──────────┐ ┌────────────┐ ┌────────────┐ ┌───────────────┐  │
│  │  Health   │ │   Jobs     │ │   Query    │ │    Search     │  │
│  │  Router   │ │   Router   │ │   Router   │ │    Router     │  │
│  └──────────┘ └────────────┘ └────────────┘ └───────────────┘  │
│  ┌──────────────┐ ┌──────────────┐ ┌────────────────────────┐  │
│  │  Ingestion   │ │  Evaluation  │ │    Graph Router        │  │
│  │   Router     │ │   Router     │ │                        │  │
│  └──────────────┘ └──────────────┘ └────────────────────────┘  │
└──────────────────────────┬──────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────┐
│                      Service Layer                              │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  HybridRetrievalEngine                                    │   │
│  │  ┌──────────┐  ┌─────────────┐  ┌──────────────────┐    │   │
│  │  │ Keyword  │  │  Semantic   │  │   Graph          │    │   │
│  │  │ Channel  │  │  Channel    │  │   Channel        │    │   │
│  │  │ (0.3)    │  │  (0.4)      │  │   (0.3)          │    │   │
│  │  └────┬─────┘  └──────┬─────┘  └────────┬─────────┘    │   │
│  │       └───────────┬────┘─────────────────┘              │   │
│  │               Fusion & Ranking                           │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                  │
│  ┌────────────┐ ┌──────────────┐ ┌────────────────────────┐    │
│  │ DataLoader │ │ Embedding    │ │ GraphService           │    │
│  │ (JSON)     │ │ Service      │ │ (Neo4j Driver)         │    │
│  └────────────┘ │ (SBERT)      │ └────────────────────────┘    │
│                  └──────────────┘                                │
│  ┌────────────┐ ┌──────────────┐ ┌────────────────────────┐    │
│  │ Entity     │ │ Semantic     │ │ IngestionService       │    │
│  │ Extractor  │ │ Expander     │ │ + LiveConnector        │    │
│  └────────────┘ └──────────────┘ └────────────────────────┘    │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │ EvaluationService (P@K, R@K, nDCG@K)                      │ │
│  └────────────────────────────────────────────────────────────┘ │
└──────────────────────────┬──────────────────────────────────────┘
                           │
     ┌─────────────────────┼─────────────────────┐
     │                     │                     │
┌────▼─────┐     ┌────────▼────────┐   ┌────────▼────────┐
│ JSON     │     │ Neo4j           │   │ SBERT Model     │
│ Dataset  │     │ Graph Database  │   │ all-MiniLM-L6-v2│
│ (jobs)   │     │ (Skills/Jobs)   │   │ (384-dim vecs)  │
└──────────┘     └─────────────────┘   └─────────────────┘
```

### 2.2 Request Flow

When a user submits a search query like "python machine learning in bangalore":

1. **Entity Extraction (EntityExtractor):** Parses the query and identifies entities: skills=["Python", "Machine Learning"], locations=["Bangalore"].

2. **Semantic Expansion (SemanticExpander + EmbeddingService):** Uses SBERT to encode "Python" and "Machine Learning" into 384-dimensional vectors. Finds the top-K most similar skills by cosine similarity (e.g., "PyTorch", "TensorFlow", "Scikit-learn", "Pandas").

3. **Graph Expansion (GraphService, if Neo4j available):** Queries the knowledge graph for skills connected via RELATED_TO and REQUIRES relationships. Discovers co-occurring skills from the graph.

4. **Keyword Retrieval (DataLoader):** Searches job titles and descriptions for query terms. Base score = 0.6 for direct matches, +0.1 boost per expanded skill match.

5. **Semantic Scoring (EmbeddingService):** Encodes the full query as a vector. Computes cosine similarity against every job's title+description embedding. Filters jobs with similarity > 0.1.

6. **Graph Retrieval (GraphService):** Executes Cypher queries to find jobs linked to the expanded skills. Each graph hit gets a score of 0.3, capped at 1.0.

7. **Fusion & Ranking (HybridRetrievalEngine._merge):** Merges results from all 3 channels. Composite score = (0.4 × semantic) + (0.3 × keyword) + (0.3 × graph). Sorts by composite score, returns top-K.

---

## 3. Technology Stack Deep Dive

### 3.1 FastAPI (API Framework)

FastAPI was chosen for:
- **Async support:** Non-blocking I/O for concurrent API requests.
- **Automatic OpenAPI docs:** Self-documenting API with Swagger UI.
- **Pydantic integration:** Type-safe request/response validation.
- **Production-grade:** Used by Netflix, Microsoft, Uber in production.

Key configuration in `app/config.py`:
- Settings class using Pydantic `BaseSettings` with environment variable support.
- CORS middleware configured for local development.
- Static file serving for the dashboard.

### 3.2 Neo4j (Knowledge Graph)

Neo4j is a native graph database using the **property graph model**:
- **Nodes:** Skill, Job, Location — each with properties.
- **Relationships:** REQUIRES, LOCATED_IN, RELATED_TO — with properties like weight.
- **Cypher:** Declarative query language for pattern matching on graphs.

Why a graph database vs. relational:
- Skill relationships are naturally graph-structured (networks, not tables).
- Graph traversal (friends-of-friends style) is O(1) per hop in Neo4j, vs. O(n) JOIN operations in SQL.
- Schema-free design allows adding new relationship types without migrations.

### 3.3 Sentence-BERT (all-MiniLM-L6-v2)

**Model Architecture:**
- Based on Microsoft's MiniLM — a distilled transformer model.
- 6 layers, 384 hidden dimensions, 22.7 million parameters.
- BERT architecture fine-tuned on NLI (Natural Language Inference) + STS (Semantic Textual Similarity) datasets using siamese networks.

**How it works for this project:**
1. Every skill name is encoded into a 384-dimensional dense vector.
2. Query text is also encoded into the same vector space.
3. Cosine similarity between vectors measures semantic relatedness:
   - cos("Python", "PyTorch") ≈ 0.65 (high — both are ML tools)
   - cos("Python", "JavaScript") ≈ 0.45 (moderate — both are languages)
   - cos("Python", "Marketing") ≈ 0.10 (low — unrelated)

**Performance:** Encoding takes ~1ms per sentence on GPU, ~5ms on CPU. All embeddings are pre-computed at startup.

### 3.4 scikit-learn (Similarity Computation)

Used for `cosine_similarity()` — an optimized C-extension implementation that computes pairwise similarities between the query vector and all skill/job vectors in a single vectorized operation.

---

## 4. Data Model & Schema

### 4.1 Job Schema (Pydantic + JSON)

```python
class JobSchema(BaseModel):
    id: int                    # Unique identifier (auto-assigned)
    title: str                 # Job title (e.g., "Senior ML Engineer")
    description: str           # Full job description
    skills: list[str]          # Required skills (e.g., ["Python", "PyTorch"])
    location: str              # Job location (e.g., "Bangalore, India")
```

### 4.2 Neo4j Graph Schema

```
(:Skill {name: str})
(:Job {id: int, title: str})
(:Location {name: str})

(:Job)-[:REQUIRES]->(:Skill)
(:Job)-[:LOCATED_IN]->(:Location)
(:Skill)-[:RELATED_TO {weight: float}]->(:Skill)
```

The RELATED_TO relationship weight is computed from **co-occurrence frequency** — if two skills appear together in many job postings, they get a higher weight.

### 4.3 SBERT Embedding Index

```
_skill_names: list[str]         # Ordered list of all skill names
_skill_embeddings: np.ndarray   # Shape: (N_skills, 384) — float32
```

This is an in-memory index. On startup, all skills from the dataset are encoded and stored in a NumPy array. During search, the query is encoded and compared against this array using cosine similarity.

---

## 5. Module 1: Project Foundation

**Purpose:** Set up the FastAPI application skeleton, configuration, and health monitoring.

### Key Files

| File | Purpose |
|------|---------|
| `app/main.py` | Application entry point, lifespan management, router registration |
| `app/config.py` | Settings with environment variable support |
| `app/__init__.py` | Package initialization |

### Health Check Endpoint

`GET /health` returns:
```json
{
  "status": "healthy",
  "environment": "development",
  "version": "1.0.0",
  "graph_connected": false,
  "embedding_model_loaded": true
}
```

This is used by the dashboard to show API/SBERT/Neo4j connection status in real-time.

### Lifespan Management

The `lifespan()` async context manager handles:
- **Startup:** Configure logging → Connect to Neo4j (graceful failure) → Load SBERT model + pre-compute embeddings.
- **Shutdown:** Close Neo4j connection → Log shutdown.

---

## 6. Module 2: Data Ingestion Layer

**Purpose:** Load, store, search, and persist job data from a JSON file.

### Key Files

| File | Purpose |
|------|---------|
| `data/jobs.json` | Static dataset of 20 job postings |
| `services/data_loader.py` | DataLoader class — singleton pattern |
| `models/job.py` | Pydantic schemas for job data |
| `app/routers/jobs.py` | REST endpoints for browsing jobs |

### DataLoader Design

The `DataLoader` class uses a **module-level singleton pattern** — one instance loaded at startup, shared across all requests:

```python
_loader_instance = DataLoader()  # Module-level singleton

def get_data_loader() -> DataLoader:
    return _loader_instance
```

**Key Methods:**
- `get_all()` → Returns all jobs.
- `get_by_id(id)` → O(n) linear scan (acceptable for 20-50 jobs).
- `search(query)` → Case-insensitive substring search across title, description, skills, location.
- `add_job(job)` → Adds a new job (Module 10).
- `next_id()` → Returns max(existing IDs) + 1.
- `persist()` → Writes in-memory jobs back to `jobs.json`.

### API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/jobs` | List all jobs (with optional `?q=` search) |
| GET | `/api/v1/jobs/{id}` | Get single job by ID |

---

## 7. Module 3: Knowledge Graph Construction

**Purpose:** Build and query a Neo4j skill/job/location knowledge graph.

### Key Files

| File | Purpose |
|------|---------|
| `services/graph_service.py` | Neo4j driver wrapper, Cypher execution |
| `neo4j/seed.py` | Graph seeding script — creates nodes & relationships |
| `app/routers/graph.py` | Graph exploration endpoints |

### Graph Seeding Process

The `seed.py` script:
1. **Clears** all existing nodes and relationships.
2. Creates **Skill nodes** (one per unique skill across all jobs).
3. Creates **Job nodes** with title property.
4. Creates **Location nodes** (one per unique location).
5. Creates **REQUIRES relationships** (Job→Skill).
6. Creates **LOCATED_IN relationships** (Job→Location).
7. Computes **skill co-occurrence** using the `compute_cooccurrence()` function.
8. Creates **RELATED_TO relationships** with co-occurrence weight.

### Co-occurrence Algorithm

```python
def compute_cooccurrence(jobs, min_count=2):
    """Count how often each pair of skills appears together in job postings."""
    pair_counts = defaultdict(int)
    for job in jobs:
        skills = sorted(set(job.skills))  # Deduplicate + sort for consistent pairs
        for i in range(len(skills)):
            for j in range(i + 1, len(skills)):
                pair_counts[(skills[i], skills[j])] += 1

    # Filter to pairs with count >= min_count
    return {pair: count for pair, count in pair_counts.items() if count >= min_count}
```

The weight on RELATED_TO is normalized: `weight = count / max_count`.

### API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/graph/skills` | List all skills in the graph |
| GET | `/api/v1/graph/skills/{name}` | Get skill neighbors and related skills |
| GET | `/api/v1/graph/stats` | Graph statistics (node/edge counts) |

---

## 8. Module 4: Query-to-Graph Conversion

**Purpose:** Parse natural-language queries into structured entities and generate Cypher queries.

### Key Files

| File | Purpose |
|------|---------|
| `services/entity_extractor.py` | NLP entity extraction |
| `services/query_generator.py` | Cypher query generation |
| `app/routers/query.py` | Query parsing and expansion endpoints |

### Entity Extraction Strategy

The `EntityExtractor` uses a **dictionary-based approach** with pre-defined skill and location lists:

1. **Skill Dictionary:** 70+ skills including multi-word skills ("machine learning", "deep learning") and aliases ("JS" → "JavaScript", "ML" → "Machine Learning").
2. **Location Dictionary:** 9 Indian cities with case-insensitive matching.
3. **Multi-word Matching:** Longer skill names are matched first to avoid partial matches (e.g., "machine learning" is matched as one entity, not "machine" and "learning" separately).
4. **Stop Word Filtering:** Common words ("in", "with", "for") are filtered out.

### Cypher Generation

The `QueryGenerator` produces Cypher queries based on extracted entities:

**Skills only:**
```cypher
MATCH (j:Job)-[:REQUIRES]->(s:Skill)
WHERE s.name IN ['Python', 'Machine Learning']
RETURN DISTINCT j.id AS id, j.title AS title, collect(s.name) AS skills
```

**Skills + Location:**
```cypher
MATCH (j:Job)-[:REQUIRES]->(s:Skill), (j)-[:LOCATED_IN]->(l:Location)
WHERE s.name IN ['Python'] AND l.name = 'Bangalore'
RETURN DISTINCT j.id AS id, j.title AS title, collect(s.name) AS skills, l.name AS location
```

### API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/query/parse` | Extract entities and generate Cypher |
| POST | `/api/v1/query/expand` | Semantic expansion of query skills |

---

## 9. Module 5: Semantic Expansion Engine

**Purpose:** Use SBERT embeddings to discover semantically similar skills that weren't in the original query.

### Key Files

| File | Purpose |
|------|---------|
| `services/embedding_service.py` | SBERT model management, encoding, similarity |
| `services/semantic_expander.py` | Expansion pipeline combining multiple sources |

### Embedding Service Architecture

```python
class EmbeddingService:
    _model: SentenceTransformer      # SBERT model instance
    _skill_names: list[str]          # All known skills
    _skill_embeddings: np.ndarray    # Pre-computed skill vectors (N, 384)

    def initialize(self):
        # Load model + pre-compute all skill embeddings at startup
        self._model = SentenceTransformer('all-MiniLM-L6-v2')
        self._skill_embeddings = self._model.encode(self._skill_names)

    def encode(self, text: str) -> np.ndarray:
        # Encode any text into a 384-dim vector
        return self._model.encode(text, convert_to_numpy=True)

    def find_similar_skills(self, text, top_k=10, threshold=0.3):
        # Compare query vector against all skill vectors
        query_vec = self.encode(text).reshape(1, -1)
        sims = cosine_similarity(query_vec, self._skill_embeddings)[0]
        # Return top-K skills with similarity > threshold
```

### Semantic Expander Pipeline

The `SemanticExpander.expand()` method combines three sources:

1. **Direct Skills (score=1.0):** Skills directly extracted from the query (e.g., "Python" from "python ML jobs").
2. **SBERT-similar Skills (score=similarity):** Skills found by embedding similarity (e.g., "PyTorch" similar to "Python" with score 0.65).
3. **Graph-related Skills (score=adjusted):** Skills connected in Neo4j via RELATED_TO edges (if available).

All results are deduplicated, sorted by score (descending), and returned with their source tag (direct/semantic/graph).

---

## 10. Module 6: Hybrid Retrieval Engine

**Purpose:** The core search engine that fuses keyword, semantic, and graph channels into a unified ranking.

### Key File

`services/retrieval_engine.py` — `HybridRetrievalEngine` class.

### Three Retrieval Channels

#### Channel 1: Keyword (Weight = 0.3)

Searches the job dataset for keyword matches:
- Full query match: score = 0.6
- Each expanded skill match: score += 0.1 (capped at 1.0)

This channel ensures exact keyword matches are always included.

#### Channel 2: Semantic (Weight = 0.4)

Scores every job by SBERT cosine similarity:
1. Encode the full query as a 384-dim vector.
2. Encode every job's "title + description" as a vector.
3. Compute pairwise cosine similarity.
4. Filter jobs with similarity > 0.1.

This channel provides the highest weight (40%) because it captures meaning, not just keywords.

#### Channel 3: Graph (Weight = 0.3)

Queries Neo4j for jobs connected to the expanded skills:
- For each of the top-5 expanded skills, execute `GET_JOBS_FOR_SKILL` Cypher query.
- Each graph hit gets score += 0.3 (capped at 1.0).

This channel leverages skill co-occurrence patterns from the training data.

### Fusion Algorithm

```python
composite = (0.4 × semantic_score) + (0.3 × keyword_score) + (0.3 × graph_score)
```

All channel results are merged by job ID. If a job appears in multiple channels, its scores are summed with the above weights. Results are then sorted by composite score (descending) and truncated to top-K.

### API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/search` | Full hybrid search with ranked results |

---

## 11. Module 7: API Documentation

**Purpose:** Rich, self-documenting API with Swagger UI.

The OpenAPI specification includes:
- **Tags:** System, Jobs, Knowledge Graph, Query Conversion, Search, Ingestion, Evaluation.
- **Examples:** Sample request/response for every endpoint.
- **Descriptions:** Markdown-formatted descriptions for each tag category.

Access at: `http://localhost:8000/docs`

---

## 12. Module 8: Containerized Deployment

**Purpose:** Docker Compose setup for reproducible deployment.

### Key Files

| File | Purpose |
|------|---------|
| `Dockerfile` | Multi-stage build for the FastAPI application |
| `docker-compose.yml` | Orchestrates API + Neo4j containers |
| `neo4j/seed.sh` | Auto-seeds the graph database on first start |

### Architecture

```yaml
services:
  api:
    build: .
    ports: ["8000:8000"]
    depends_on: neo4j
    environment:
      - NEO4J_URI=bolt://neo4j:7687

  neo4j:
    image: neo4j:5.15-community
    ports: ["7474:7474", "7687:7687"]
    volumes: ["neo4j_data:/data"]
```

---

## 13. Module 9: Interactive Dashboard

**Purpose:** A premium, fully responsive, minimal glassmorphism web dashboard for exploring all AI/Graph features interactively.

### Key Files & Architecture
The frontend is built entirely in Vanilla JS/HTML/CSS without heavy frameworks, allowing for maximum performance and direct DOM manipulation.

| File | Description |
|------|-------------|
| `static/index.html` | Sidebar-based application shell with 6 distinct view states. |
| `static/styles.css` | Comprehensive design system utilizing CSS Custom Properties for theming, CSS Grid/Flexbox, and hardware-accelerated transitions. |
| `static/app.js` | View routing, API integration, DOM manipulation, Chart.js rendering, and wizard state management. |

### 13.1 Core UX & Design System
- **Light/Dark Mode Engine:** Implemented via CSS variables bounded to a `[data-theme="dark"]` attribute on the `<html>` tag. The toggle state is persistently saved in `localStorage`. Colors dynamically adjust typography, backgrounds, borders, and even HTML Canvas chart strokes.
- **Collapsible Sidebar:** A responsive sidebar that gracefully minimizes into an icon-only view (`64px` width) to maximize workspace on smaller screens, triggered via a hamburger menu button.
- **Interactive Tooltips:** CSS-driven hover cards embedded in the "System Architecture" diagram instantly explain the purpose of components (Knowledge Graph, SBERT, Hybrid Engine) without requiring a context switch.

### 13.2 Interactive Step-by-Step Wizards
Complex backend operations are broken down into intuitive, progressive wizards preventing cognitive overload:

1. **Query → Graph Conversion (3 Steps):**
   - *Step 1: Parse Query* — User inputs a natural language query.
   - *Step 2: Extract Entities* — Displays tagged skills and locations isolated by the `EntityExtractor`.
   - *Step 3: Generate Cypher* — Reveals the exact Cypher formulation injected into the Neo4j engine.

2. **Semantic Search & Results (4 Steps):**
   - *Step 1: Search Query* — Input target career/competency.
   - *Step 2: SBERT Expansion* — Visualizes precisely which new skills the `SemanticExpander` inferred based on cosine similarity.
   - *Step 3: 3-Channel Retrieval* — Highlights the concurrent fetch across Keyword, Graph, and Semantic vectors.
   - *Step 4: Hybrid Scoring* — Iterates through returned jobs, rendering composite scores in interactive expanding cards.

3. **Evaluate Relevance (3 Steps):**
   - *Step 1: Configure Queries* — Users input JSON-formatted ground truth queries mapped to expected acceptable Job IDs.
   - *Step 2: View Aggregate Metrics* — Renders macro metrics across the dataset (Precision@K, Recall@K, nDCG@K).
   - *Step 3: View Per-Query Breakdown* — Instantiates a detailed table tracking the IR performance of every individual query search.

### 13.3 System Statistics & Charting Analytics
The system boasts a real-time monitor querying the `/health`, `/api/v1/jobs`, `/api/v1/graph/stats`, and OpenAPI specification endpoints.

- **Dynamic Data Grid:** A responsive 3-column masonry grid detailing Total Jobs, Unique Skills, parsed Embedding Dimensionality (384), and real-time boolean connection statuses (✓ Online / ✗ Offline) for Neo4j and the SBERT pipeline.
- **Data Visualizations (`Chart.js`):** 
  - **Top Skills Demand:** A Bar Chart aggregating the highest requested skills across the `DataLoader` corpus.
  - **Jobs by Location:** A Doughnut Chart providing a geographic distribution of the database.
  - *Theme Reactivity:* The `app.js` engine dynamically purges and re-renders Chart.js Canvas instances, actively swapping label, stroke, and legend hex codes to match active light/dark environments.

---

## 14. Module 10: Real-Time Ingestion & Evaluation

**Purpose:** Add live data ingestion and quantitative IR evaluation.

### Real-Time Ingestion Pipeline

```
User/API → JobIngestRequest → IngestionService
                                    │
                    ┌───────────────┤────────────────┐
                    │               │                │
              DataLoader.add()  SBERT.add_skills()  Neo4j.update()
                    │               │                │
              Persist to JSON  Update embeddings  Update graph
```

### Evaluation Metrics

#### Precision@K

```
P@K = |{relevant docs in top-K}| / K
```

**Interpretation:** What fraction of the top-K results are actually relevant?
- P@5 = 0.4 means 2 out of 5 top results are relevant.

#### Recall@K

```
R@K = |{relevant docs in top-K}| / |{all relevant docs}|
```

**Interpretation:** What fraction of all relevant documents did we find in the top-K?
- R@5 = 0.5 means we found half of all relevant documents.

#### DCG@K (Discounted Cumulative Gain)

```
DCG@K = Σ (rel_i / log₂(i + 2))   for i = 0 to K-1
```

Where `rel_i = 1` if doc at position i is relevant, 0 otherwise. The logarithmic discount penalizes relevant documents that appear lower in the ranking.

#### nDCG@K (Normalized DCG)

```
nDCG@K = DCG@K / IDCG@K
```

Where `IDCG@K` is the DCG of the ideal (perfect) ranking. nDCG = 1.0 means the system ranks all relevant documents at the top.

### API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/ingest` | Ingest a single job |
| POST | `/api/v1/ingest/batch` | Batch ingest multiple jobs |
| POST | `/api/v1/fetch` | Fetch from external API + ingest |
| POST | `/api/v1/evaluate` | Run IR evaluation benchmark |

---

## 15. Data Flow Pipeline

### End-to-End Data Pipeline

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│  Raw Data    │     │   ETL        │     │  Storage     │
│  (JSON/API)  │────>│  (Pydantic   │────>│  (DataLoader │
│              │     │   Validation)│     │   + JSON)    │
└──────────────┘     └──────────────┘     └──────┬───────┘
                                                  │
                     ┌────────────────────────────┤
                     │                            │
              ┌──────▼───────┐            ┌───────▼──────┐
              │  Neo4j Graph │            │  SBERT       │
              │  (Nodes +    │            │  Embeddings  │
              │  Relationships) │            │  (384-dim)   │
              └──────────────┘            └──────────────┘
```

### Real-Time Pipeline (Module 10)

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│  POST /ingest│     │  Validation  │     │  Add to      │
│  or /fetch   │────>│  (Pydantic)  │────>│  DataLoader  │
│              │     │              │     │  + ID assign  │
└──────────────┘     └──────────────┘     └──────┬───────┘
                                                  │
                     ┌──────────────┬──────────────┤
                     │              │              │
              ┌──────▼───────┐ ┌───▼──────┐ ┌─────▼──────┐
              │  Update      │ │ Encode   │ │  Persist   │
              │  Neo4j       │ │ New      │ │  to JSON   │
              │  (optional)  │ │ Skills   │ │            │
              └──────────────┘ └──────────┘ └────────────┘
```

---

## 16. ML Model: Sentence-BERT Deep Dive

### 16.1 Why Sentence-BERT?

Traditional BERT computes contextual embeddings at the token level, not the sentence level. To compare two sentences, you'd need to pass both through BERT simultaneously — O(n²) comparisons for n sentences.

Sentence-BERT (SBERT) solves this by:
1. Adding a **pooling layer** on top of BERT to produce fixed-size sentence embeddings.
2. Training with **siamese and triplet networks** to optimize for semantic similarity.
3. Enabling O(n) comparisons — encode all sentences once, then compare via cosine similarity.

### 16.2 Model: all-MiniLM-L6-v2

| Property | Value |
|----------|-------|
| Base model | Microsoft MiniLM-L6-H384 |
| Parameters | 22.7 million |
| Layers | 6 transformer layers |
| Hidden size | 384 dimensions |
| Max sequence | 256 tokens |
| Training data | 1B+ sentence pairs (NLI + STS) |
| Speed | ~14,000 sentences/sec (V100 GPU) |

### 16.3 Embedding Process in This Project

```python
# At startup (one-time):
model = SentenceTransformer('all-MiniLM-L6-v2')
skill_embeddings = model.encode(["Python", "PyTorch", "React", ...])
# Shape: (63, 384) — 63 unique skills, 384 dimensions each

# At query time:
query_vec = model.encode("python machine learning")  # Shape: (384,)
similarities = cosine_similarity([query_vec], skill_embeddings)
# Shape: (1, 63) — similarity score for each skill
```

### 16.4 Cosine Similarity

```
cos(A, B) = (A · B) / (||A|| × ||B||)
```

Range: [-1, 1], where 1 = identical direction, 0 = orthogonal, -1 = opposite.
In practice, SBERT embeddings are always positive, so range is [0, 1].

---

## 17. Hybrid Scoring Algorithm

### Mathematical Formulation

For a job `j` and query `q`:

```
Score(j, q) = w_s × S_semantic(j, q) + w_k × S_keyword(j, q) + w_g × S_graph(j, q)

where:
  w_s = 0.4  (semantic weight)
  w_k = 0.3  (keyword weight)
  w_g = 0.3  (graph weight)
```

### Channel Score Computation

**S_semantic(j, q):** Cosine similarity between SBERT encoding of query text and job text (title + description).

**S_keyword(j, q):**
- 0.6 if job matches full query text
- +0.1 for each expanded skill that matches (capped at 1.0)

**S_graph(j, q):**
- 0.3 for each expanded skill connected to the job in Neo4j (capped at 1.0)

### Why These Weights?

- **Semantic (40%)** gets the highest weight because it captures meaning regardless of exact wording. This is the ML-powered channel.
- **Keyword (30%)** ensures exact matches are always surfaced. Without this, a search for "Python" might miss jobs that say "Python" in the title.
- **Graph (30%)** adds discovered relationships. A job requiring "TensorFlow" will be boosted if the graph shows TensorFlow is RELATED_TO "Machine Learning."

---

## 18. IR Evaluation Methodology

### 18.1 Ground Truth

To evaluate, you need **ground truth** — a set of queries where you know which jobs are relevant. For example:

```json
[
  {
    "query": "python machine learning",
    "relevant_ids": [1, 6, 9, 18]
  },
  {
    "query": "data engineering spark",
    "relevant_ids": [2, 12, 19]
  }
]
```

### 18.2 Evaluation Pipeline

For each ground-truth query:
1. Run the hybrid search with top_k = K.
2. Get the list of retrieved job IDs (in rank order).
3. Compare against the relevant_ids ground truth.
4. Compute P@K, R@K, nDCG@K.

### 18.3 Interpreting Results

| Metric | Good | Bad | What it means |
|--------|------|-----|---------------|
| P@5 = 0.8 | ✅ | | 4 of 5 top results are relevant |
| P@5 = 0.2 | | ❌ | Only 1 of 5 is relevant — lots of noise |
| R@5 = 1.0 | ✅ | | All relevant docs found in top 5 |
| R@5 = 0.25 | | ❌ | 75% of relevant docs are buried below top 5 |
| nDCG@5 = 1.0 | ✅ | | Perfect ranking — relevant docs at top |
| nDCG@5 = 0.5 | | ❌ | Relevant docs exist but are ranked poorly |

---

## 19. API Reference

### Complete Endpoint List

| # | Method | Path | Tag | Description |
|---|--------|------|-----|-------------|
| 1 | GET | `/health` | System | Health check with component status |
| 2 | GET | `/api/v1/jobs` | Jobs | List all jobs (optional `?q=` filter) |
| 3 | GET | `/api/v1/jobs/{id}` | Jobs | Get job by ID |
| 4 | GET | `/api/v1/graph/skills` | Graph | List all skills in the graph |
| 5 | GET | `/api/v1/graph/skills/{name}` | Graph | Skill neighborhood and related skills |
| 6 | GET | `/api/v1/graph/stats` | Graph | Graph node/edge counts |
| 7 | POST | `/api/v1/query/parse` | Query | Parse query → entities + Cypher |
| 8 | POST | `/api/v1/query/expand` | Query | Semantic skill expansion |
| 9 | POST | `/api/v1/search` | Search | Full hybrid search |
| 10 | POST | `/api/v1/ingest` | Ingestion | Ingest single job |
| 11 | POST | `/api/v1/ingest/batch` | Ingestion | Batch ingest multiple jobs |
| 12 | POST | `/api/v1/fetch` | Ingestion | Fetch from external API + ingest |
| 13 | POST | `/api/v1/evaluate` | Evaluation | Run IR evaluation benchmark |
| 14 | GET | `/dashboard` | UI | Interactive web dashboard |

---

## 20. Testing Strategy

### Test Distribution

| Test File | Module | Tests | Coverage |
|-----------|--------|-------|----------|
| `test_health.py` | Health | 3 | Status codes, response fields |
| `test_data_ingestion.py` | Jobs API | 6 | List, search, 404 handling |
| `test_graph.py` | Knowledge Graph | 14 | Co-occurrence, graph service, API endpoints |
| `test_query_conversion.py` | Query Parsing | 19 | Entity extraction, Cypher generation, aliases |
| `test_semantic_expansion.py` | SBERT | 17 | Encoding, similarity, expansion pipeline |
| `test_retrieval.py` | Hybrid Search | 12 | Merge logic, scoring, API integration |
| `test_docker_config.py` | Docker | 21 | Dockerfile, compose config, seed scripts |
| `test_frontend.py` | Dashboard | 9 | HTML structure, static assets |
| `test_ingestion.py` | Ingestion | 16 | DataLoader ops, API endpoints, live connector |
| `test_evaluation.py` | Evaluation | 23 | P@K, R@K, nDCG@K math, API endpoints |
| **Total** | | **148** | |

### Testing Approach

1. **Unit Tests:** Pure function tests for entity extraction, co-occurrence, scoring math.
2. **Integration Tests:** API endpoint tests using HTTPX `AsyncClient` with FastAPI's `ASGITransport` — no actual HTTP server needed.
3. **Edge Cases:** Empty inputs, missing Neo4j, zero results, duplicate IDs.

### Running Tests

```bash
# Run all tests
python3 -m pytest tests/ -v

# Run a specific module
python3 -m pytest tests/test_evaluation.py -v

# Run tests with coverage
python3 -m pytest tests/ --cov=. --cov-report=term
```

---

## 21. Deployment Guide

### Local Development

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Start the server (hot-reload)
uvicorn app.main:app --reload --port 8000

# 3. Open dashboard
open http://localhost:8000/dashboard

# 4. Open API docs
open http://localhost:8000/docs
```

### Docker Deployment (with Neo4j)

```bash
# Build and start all services
docker-compose up --build -d

# The graph is auto-seeded on first start
# API: http://localhost:8000
# Neo4j Browser: http://localhost:7474
```

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `NEO4J_URI` | `bolt://localhost:7687` | Neo4j connection URI |
| `NEO4J_USER` | `neo4j` | Neo4j username |
| `NEO4J_PASSWORD` | `password` | Neo4j password |
| `ADZUNA_APP_ID` | (none) | Adzuna API application ID |
| `ADZUNA_APP_KEY` | (none) | Adzuna API key |
| `LOG_LEVEL` | `INFO` | Logging level |
| `ENVIRONMENT` | `development` | Environment name |

---

## 22. Future Enhancements

### Short-term

1. **Larger Dataset:** Ingest 500+ jobs via the `/fetch` endpoint for more statistically significant evaluation.
2. **Graph Visualization:** Add a D3.js force-directed graph visualization of the skill network directly in the dashboard.
3. **Query History:** Persist recent searches with their evaluation scores for comparison.

### Medium-term

4. **Fine-tuned SBERT:** Fine-tune the model on domain-specific skill data for better skill similarity.
5. **Approximate Nearest Neighbors (ANN):** Replace brute-force cosine similarity with FAISS or Annoy for O(log n) skill lookup at scale.
6. **User Feedback Loop:** Implement click-through and relevance feedback to continuously improve rankings.

### Long-term

7. **LLM Query Understanding:** Use an LLM (GPT/Gemini) for more nuanced query parsing instead of dictionary-based extraction.
8. **Real-time Graph Updates:** Stream-based Neo4j updates using Kafka for truly real-time graph construction.
9. **Multi-modal Search:** Add resume parsing (PDF/DOCX → text → SBERT) for candidate-job matching.

---

*Document generated for M.Tech Data Engineering — Semantic Query Expansion using Knowledge Graph project.*
