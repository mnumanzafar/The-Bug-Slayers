# System Architecture — AI Augmented Precision Auditing (v2.1)

## 1. Architecture Overview

AI Augmented Precision Auditing is a modular, layered platform designed around a single principle: **every component must produce real, measurable, traceable results — never fabricated outputs.**

The system follows a clean three-tier architecture with strict separation of concerns:

```
┌─────────────────────────────────────────────────────────────┐
│                    PRESENTATION LAYER                       │
│            React SPA (Vite) + Power BI Dashboards           │
│     Input │ Crawl │ Retrieval │ Coverage │ Evidence │       │
│              Report │ Evaluation │ Methodology              │
└──────────────────────────┬──────────────────────────────────┘
                           │ HTTP/REST (JSON)
┌──────────────────────────▼──────────────────────────────────┐
│                      SERVICE LAYER                          │
│                    FastAPI Backend                           │
│   Audit Orchestrator │ Job Manager │ Report Generator       │
│    Evaluation Service │ Export Service │ MCP Server         │
└──────────────────────────┬──────────────────────────────────┘
                           │ Python calls (async)
┌──────────────────────────▼──────────────────────────────────┐
│                     CORE ENGINE LAYER                       │
│                 (Framework-Independent)                      │
│                                                             │
│  Crawler │ Chunker │ Embedder │ Retrieval │ ML Scorer      │
│  Topic Decomposer │ Coverage │ RAG │ Report │ Evaluation   │
│  v2: SiteCrawl │ Competitors │ RenderParity │ Visibility   │
│      BrandTruth │ AuthenticityV2 │ OptLab │ Experience    │
│      (full v2 list in §9.1 / §9.2)                          │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────┐
│                     PERSISTENCE LAYER                       │
│   SQLite (WAL + busy_timeout=30000) │ ChromaDB (vectors)    │
│   File cache (crawl) │ Model artifacts │ Artifact store      │
└─────────────────────────────────────────────────────────────┘
```

---

## 2. Design Principles

### 2.1 No Fabrication
Every score, metric, and recommendation comes from an actual computation on real data. If a component is unavailable, the system degrades gracefully with a clearly labeled fallback — it never invents numbers.

### 2.2 Framework Independence
The core engines (`core/`) have zero dependency on FastAPI or the frontend framework (React). They accept plain Python objects and return plain Python objects. This means:
- Engines can be tested in isolation
- Engines can be reused in CLI tools, notebooks, or other frameworks
- The backend merely *orchestrates* the engines

### 2.3 Provenance Chain
Every output is traceable through:
```
Recommendation → Evidence → Chunk → Page → URL → Audit Job
```
Nothing is orphaned. Nothing is untraceable.

### 2.4 Graceful Degradation
```
LLM available?     → Yes: LLM-powered decomposition
                    → No:  Deterministic template fallback

Playwright?        → Yes: JS-rendered crawling
                    → No:  httpx + BeautifulSoup

Trained ML model?  → Yes: LightGBM scoring + SHAP
                    → No:  Baseline feature scoring (clearly labeled)

RAGAS installed?   → Yes: Faithfulness + relevance evaluation
                    → No:  Deterministic similarity checks

Low-RAM machine?   → Yes: ONNX Runtime + INT8 dynamic quantization
                    → No:  Full PyTorch FP32 models
```
Full provider-by-provider matrix: §9.8.

### 2.5 Performance by Design
Response time is a first-class concern, not an afterthought:
- **Async I/O** for all network operations (crawling, API calls)
- **Batch processing** for embeddings (not one-at-a-time)
- **Content hash caching** at every layer (crawl, embed, LLM)
- **Lazy model loading** — heavy models load on first use, not at startup
- **WAL mode SQLite** — concurrent reads don't block; `busy_timeout=30000` ms so concurrent background writers wait instead of failing with "database is locked"
- **Connection pooling** for database operations
- **Streaming progress** — long operations report progress, never appear frozen

---

## 3. Component Architecture

### 3.0 Repository Layout (v2.1 — canonical)

All docs and phase plans use this top-level layout:

```
project-root/
├── backend/      # FastAPI service layer (§3.2) — imports core/ and contracts/
├── frontend/     # React SPA (§3.1) — talks to backend over /api only
├── core/         # Framework-independent engines (§3.3, §9.2)
├── contracts/    # Shared data contracts: Pydantic models + exported JSON Schema/OpenAPI
│                 #   used by core/, backend/ and (generated types) frontend/
├── powerbi/      # Power BI reports
├── tests/        # pytest suites + fixtures (incl. defect_bench fixtures)
└── docs/         # these markdown specs
```

**Rule:** `core/` may import `contracts/` but never `backend/`; `backend/schemas/` re-exports or extends `contracts/` models rather than redefining them (prevents duplicate schemas).

### 3.1 Presentation Layer — React SPA + Power BI Analytics

```
frontend/                               # React app (Vite + React 18)
├── src/
│   ├── App.jsx                         # Root component, React Router, theme provider
│   ├── main.jsx                        # Entry point
│   ├── api/
│   │   └── client.js                   # Axios/fetch wrapper for FastAPI backend
│   │
│   ├── pages/
│   │   ├── InputPage.jsx               # Audit configuration form
│   │   ├── CrawlStatus.jsx            # Real-time crawl progress (WebSocket/polling)
│   │   ├── TechnicalSEO.jsx           # Module 1 results + AEO/GEO readiness checks
│   │   ├── RetrievalAudit.jsx         # Module 2 results + BLUF + direct answer scores
│   │   ├── ContentAudit.jsx           # Module 3 coverage matrix
│   │   ├── RAGEvidence.jsx            # Evidence cards per gap
│   │   ├── UnifiedReport.jsx          # Combined report + exports + audit summary
│   │   ├── Methodology.jsx            # How the system works + AI citation guide
│   │   ├── BacklinkInsights.jsx       # CommonCrawl backlinks + domain authenticity
│   │   ├── ContentStrategy.jsx        # Topic clusters + cannibalization + calendar
│   │   └── CompetitiveComparison.jsx  # Side-by-side Your Page vs Best Competitor
│   │
│   ├── components/
│   │   ├── Layout/
│   │   │   ├── Sidebar.jsx            # Navigation sidebar
│   │   │   ├── Header.jsx             # Branded page header
│   │   │   └── Footer.jsx             # App footer
│   │   ├── ScoreCard.jsx              # Score display widget
│   │   ├── ScoreTooltip.jsx           # ⓘ "Why This Score?" contextual explanations
│   │   ├── ProgressBar.jsx            # Real-time progress with animation
│   │   ├── RetrievalChart.jsx         # Recharts: frequency/rank charts
│   │   ├── CoverageMatrix.jsx         # Recharts: heatmap
│   │   ├── GapTable.jsx               # Sortable/filterable gap table
│   │   ├── EvidenceCard.jsx           # Evidence passage display
│   │   ├── ActionPlan.jsx             # Priority recommendation list
│   │   ├── AuditSummary.jsx           # Copy-paste shareable audit summary block
│   │   └── CompetitiveCard.jsx        # Your Page vs Competitor comparison card
│   │
│   ├── hooks/
│   │   ├── useAudit.js                # Audit state management hook
│   │   ├── usePolling.js              # Real-time status polling hook
│   │   └── useExport.js               # PDF/CSV/JSON export hook
│   │
│   └── styles/
│       ├── global.css                 # Global styles, CSS variables, dark theme
│       └── components.css             # Component-specific styles
│
├── public/
│   └── index.html
├── package.json
└── vite.config.js

powerbi/                                # Power BI reports
├── SEO_Audit_Dashboard.pbix            # Main analytics dashboard
├── Coverage_Heatmap.pbix               # Coverage matrix visualization
├── Retrieval_Analysis.pbix             # Retrieval frequency + rank analytics
├── Competitive_Comparison.pbix         # Side-by-side competitor analysis
└── data_connectors/
    └── fastapi_connector.py            # Script to export audit data → CSV/JSON for Power BI
```

**Key Design Decisions:**
- React SPA with Vite for fast dev server + HMR (Hot Module Replacement)
- React Router for client-side navigation between 11 pages
- All data fetched from FastAPI backend via REST — frontend never touches DB directly
- Components are reusable, composable React components
- Dark theme with professional research aesthetic (CSS custom properties)
- Real-time progress via polling (setInterval) or WebSocket upgrade
- Power BI Desktop (free) connects to exported CSV/JSON or live FastAPI endpoints
- Power BI reports can be embedded in React via `<iframe>` or used standalone

**Performance:**
- React Query / SWR for API response caching with TTL
- Lazy route loading via `React.lazy()` + `Suspense`
- Lazy chart rendering — Recharts components render only when page is visible
- Pagination for large result sets (chunks, evidence)
- Memoized components with `React.memo()` for expensive re-renders

---

### 3.2 Service Layer — FastAPI Backend

```
backend/
├── main.py                         # App factory + lifespan events
├── dependencies.py                 # Dependency injection (DB, services)
│
├── api/
│   ├── router.py                   # Mounts all sub-routers under /api
│   ├── audit_routes.py             # POST /audit, GET /audit/{id}
│   ├── crawl_routes.py             # POST /crawl
│   ├── results_routes.py           # GET /audit/{id}/retrieval|coverage|evidence
│   ├── export_routes.py            # GET /audit/{id}/report (PDF/JSON/CSV)
│   ├── evaluation_routes.py        # POST /evaluation/run, GET /evaluation/{id}
│   └── health_routes.py            # GET /health (liveness) · GET /ready (DB, ChromaDB, model status)
│
├── schemas/                        # Pydantic models for all request/response
│   ├── audit_schemas.py            # AuditRequest, AuditResponse, AuditStatus
│   ├── crawl_schemas.py            # CrawlResult, PageInfo
│   ├── retrieval_schemas.py        # RetrievalResult, QueryResult, ChunkScore
│   ├── coverage_schemas.py         # CoverageMatrix, Gap, Opportunity
│   ├── rag_schemas.py              # EvidencePassage, EvidenceCollection
│   ├── report_schemas.py           # UnifiedReport, Recommendation, ActionPlan
│   └── evaluation_schemas.py       # ExperimentConfig, ExperimentResult
│
├── services/
│   ├── audit_orchestrator.py       # THE critical service — runs full pipeline
│   ├── job_manager.py              # Job lifecycle (create/update/cancel)
│   ├── report_generator.py         # Builds unified report from M1+M2
│   └── evaluation_service.py       # Runs experiments, stores results
│
└── middleware/
    ├── error_handler.py            # Catches all exceptions → safe error response
    ├── request_logger.py           # Logs request/response with timing
    └── rate_limiter.py             # Prevents abuse (configurable limits)
```

**API Design:**
```
POST /api/audit                     → Start full audit (returns job_id)
GET  /api/audit/{id}                → Get audit status + summary
GET  /api/audit/{id}/status         → Get progress (stage, %)
POST /api/audit/{id}/cancel         → Cancel running audit

POST /api/crawl                     → Crawl single URL (standalone)
GET  /api/crawl/{id}                → Get crawl results

GET  /api/audit/{id}/retrieval      → Module 1 results
GET  /api/audit/{id}/coverage       → Module 2 results
GET  /api/audit/{id}/evidence       → RAG evidence
GET  /api/audit/{id}/report         → Unified report (JSON)

GET  /api/audit/{id}/export/pdf     → Download PDF
GET  /api/audit/{id}/export/json    → Download JSON
GET  /api/audit/{id}/export/csv     → Download CSV

POST /api/evaluation/run            → Run experiment
GET  /api/evaluation/{id}           → Get experiment results

GET  /api/health                    → Liveness: process is up (no DB call)
GET  /api/ready                     → Readiness: SQLite, ChromaDB and models loadable
```

**Background Task Architecture:**
```
Request → FastAPI BackgroundTasks → audit_orchestrator.run()
                                         │
                        ┌────────────────┼────────────────┐
                        │                │                │
                   update_status()  run_stage()     on_error()
                        │                │                │
                    job_manager      core engine      job_manager
                   (DB update)      (actual work)    (store error)
```

No Celery/Redis for initial deployment. `asyncio` background tasks provide:
- Non-blocking execution
- Progress tracking via DB polling
- Cancellation via shared event flag
- Windows compatibility

**Performance:**
- `async` endpoints for all I/O operations
- Connection pooling for SQLite (SQLAlchemy async engine)
- Response model serialization via Pydantic (compiled with `model_validate`)
- Startup: only config + DB init (models loaded lazily on first audit)
- Uvicorn with `--workers 1` (SQLite limitation) but async concurrency

---

### 3.3 Core Engine Layer

This is the heart of the system. Ten independent engines, each with a clear interface.

#### Engine 1 — Crawler

```
core/crawler/
├── crawler.py              # Main CrawlerEngine class
├── page_fetcher.py         # httpx async fetcher + Playwright fallback
├── html_cleaner.py         # Trafilatura + BS4 content extraction
├── robots_checker.py       # robots.txt parser + compliance
├── sitemap_parser.py       # Sitemap discovery + URL extraction
├── canonical.py            # Canonical URL detection + dedup
└── cache.py                # URL-keyed content hash cache
```

**Data Flow:**
```
URL → validate → check robots.txt → check cache
                                        │
                              ┌─────────┴──────────┐
                              │                    │
                          cached                not cached
                              │                    │
                          return cache        fetch (httpx)
                                                   │
                                          ┌────────┴────────┐
                                          │                 │
                                     success             JS needed?
                                          │                 │
                                     extract            Playwright
                                     (trafilatura)          │
                                          │            extract
                                          │                 │
                                          └────────┬────────┘
                                                   │
                                              clean HTML
                                                   │
                                          extract metadata
                                          (title, headings,
                                           meta, word count)
                                                   │
                                              cache result
                                                   │
                                              return PageData
```

**Performance:**
- `httpx.AsyncClient` with connection pooling (keep-alive)
- Concurrent crawling with configurable `CRAWL_CONCURRENCY` (default: 3)
- Content hash caching — never re-crawl unchanged content
- Configurable `CRAWL_DELAY` between requests to same domain
- Request timeout (default: 30s)
- Retry with exponential backoff (max 3 retries)

---

#### Engine 2 — Chunker

```
core/chunker/
├── heading_aware_chunker.py    # Split by headings → sub-chunks
├── chunk_features.py           # Extract 20+ features per chunk (incl. AEO/AIO/SXO)
├── models.py                   # Chunk dataclass
└── chunk_validator.py          # Validate chunk quality
```

**Chunking Strategy:**
```
HTML Document
     │
     ▼
Split by H1/H2/H3 headings
     │
     ▼
Each section → RecursiveCharacterTextSplitter
     │         (max_size configurable, default 300 words)
     │         (overlap configurable, default 50 words)
     ▼
Per chunk: extract features
     │
     ▼
Validate (min 20 words, not boilerplate)
     │
     ▼
List[ContentChunk]
```

**Features Extracted Per Chunk (20+):**

| Feature | Type | Description |
|---------|------|-------------|
| `word_count` | int | Number of words |
| `sentence_count` | int | Number of sentences |
| `char_count` | int | Character count |
| `heading_text` | str | Parent heading text |
| `heading_depth` | int | H1=1, H2=2, H3=3... |
| `position_ratio` | float | Position in document (0.0 = start, 1.0 = end) |
| `has_list` | bool | Contains bullet/numbered list |
| `has_table` | bool | Contains table data |
| `has_code` | bool | Contains code block |
| `has_question` | bool | Contains a question mark sentence |
| `keyword_density` | float | Topic keyword frequency |
| `avg_sentence_length` | float | Average words per sentence |
| `readability_score` | float | Flesch-Kincaid readability |
| `unique_word_ratio` | float | Vocabulary diversity |
| `link_density` | float | Ratio of link text to total text |
| `has_faq_pattern` | bool | Contains question-heading → answer-paragraph pattern (AEO) |
| `direct_answer_score` | float | First sentence directly answers the heading question (AEO) |
| `entity_clarity` | float | Ratio of NER entities with contextual definitions (AIO) |
| `scannability_score` | float | Paragraph brevity + bullet ratio + subheading density (SXO) |
| `structured_answer_density` | float | Ratio of lists/tables/definitions to total content (AEO) |

---

#### Engine 3 — Embedder

```
core/embedder/
├── embedding_model.py      # BGE-small-en wrapper (lazy load)
├── vector_store.py         # ChromaDB operations
├── batch_embedder.py       # Batch embed with progress
└── embedding_cache.py      # Content hash → embedding cache
```

**Architecture:**
```
List[ContentChunk]
        │
        ▼
  content hash check
        │
  ┌─────┴──────┐
  │            │
cached      not cached
  │            │
return     batch embed
           (BGE-small-en)
              │
              ▼
         384-dim vectors
              │
         ┌────┴────┐
         │         │
     ChromaDB   cache store
     (persist)  (hash→embedding)
```

**Performance:**
- **Lazy model loading** — `sentence-transformers` model loads on first `embed()` call, not at import time. Startup stays under 1 second.
- **Batch embedding** — Process chunks in batches of 32 (configurable). ~100 chunks/second on CPU.
- **Content hash caching** — SHA256 of chunk text. If hash exists, skip embedding entirely.
- **Normalization** — L2-normalized embeddings for cosine similarity via dot product (faster than cosine).
- **Device selection** — Auto-detect CUDA/MPS/CPU. Configurable override.

---

#### Engine 4 — Retrieval System

```
core/retrieval/
├── dense_retriever.py          # ChromaDB vector similarity
├── bm25_retriever.py           # BM25 lexical retrieval
├── hybrid_retriever.py         # Combines dense + BM25
├── rrf.py                      # Reciprocal Rank Fusion
├── query_generator.py          # Query variations (LLM or templates)
├── stochastic_simulator.py     # N-run retrieval simulation
├── frequency_scorer.py         # Frequency + consistency metrics
└── retrieval_metrics.py        # MRR, NDCG, Hit@K, Precision@K
```

**Three Retrieval Strategies:**

```
Query
  │
  ├──────────────────┬──────────────────┐
  │                  │                  │
  ▼                  ▼                  ▼
BM25              Dense             Hybrid
(lexical)        (semantic)        (BM25 + Dense)
  │                  │                  │
  ▼                  ▼                  ▼
rank by           rank by         Reciprocal
term freq         cosine sim      Rank Fusion
  │                  │                  │
  ▼                  ▼                  ▼
Top-K             Top-K             Top-K
chunks            chunks            chunks
```

**Reciprocal Rank Fusion (RRF):**
```
RRF_score(chunk) = Σ  1 / (k + rank_in_method_i)
                   i

where k = 60 (configurable constant)
```
This avoids score normalization problems and is used by production search systems.

**Stochastic Retrieval Simulation:**
```
For each of N runs (default: 10):
    1. Select a query variation (from generated set)
    2. Optionally inject small Gaussian noise to query embedding (σ configurable)
    3. Optionally sample 85% of chunk pool (configurable)
    4. Run retrieval (BM25 / Dense / Hybrid)
    5. Record which chunks appear in top-K

After N runs:
    retrieval_frequency(chunk) = times_retrieved / N
    avg_rank(chunk) = mean(ranks across runs where retrieved)
    consistency(chunk) = std_dev(ranks)
```

**Why stochastic?** Real AI engines don't use a single deterministic retrieval pass. Query rephrasing, index updates, and scoring randomness mean results vary. Frequency captures robustness — a chunk retrieved 9/10 times is more reliably discoverable than one retrieved 3/10 times.

**Performance:**
- BM25 index built once per audit, reused across queries
- ChromaDB query batching — multiple queries in one call
- Parallel query execution via `asyncio.gather`
- Results cached per (query_hash, method, k) tuple

---

#### Engine 5 — ML Scorer

```
core/ml_scorer/
├── feature_extractor.py        # 20+ features from chunk + retrieval
├── lightgbm_scorer.py          # LightGBM model (when trained)
├── model_registry.py           # Track model versions/metadata
├── training_pipeline.py        # Train from labeled data
├── explainability.py           # SHAP explanations
└── fix_generator.py            # Evidence-based recommendations
```

**Two Scoring Modes:**

```
┌─────────────────────────────────────────┐
│         BASELINE SCORING MODE           │
│    (Always available, no training)      │
│                                         │
│  Weighted combination of features:      │
│  score = w₁·similarity                  │
│        + w₂·heading_relevance           │
│        + w₃·keyword_density             │
│        + w₄·position_score              │
│        + w₅·structure_score             │
│                                         │
│  Weights derived from literature         │
│  (configurable, not learned)            │
│  Clearly labeled as "BASELINE SCORE"    │
└─────────────────────────────────────────┘

┌─────────────────────────────────────────┐
│        TRAINED ML SCORING MODE          │
│   (Only when labeled data exists)       │
│                                         │
│  LightGBM binary classifier:           │
│  P(chunk is relevant | features)        │
│                                         │
│  Training requires:                     │
│  - Labeled dataset (query, chunk, 0/1)  │
│  - Minimum 100 samples                  │
│  - Train/test split validation          │
│                                         │
│  Clearly labeled as "ML SCORE"          │
│  Shows SHAP feature importance          │
└─────────────────────────────────────────┘
```

**Fix Generation Logic:**
```
For each weak chunk:
    1. Identify lowest-scoring features (bottom 3)
    2. Map each weak feature to a recommendation template
    3. Ground recommendation in evidence where possible

Example:
    Feature: heading_relevance = 0.12 (low)
    Recommendation: "The heading '{heading}' doesn't align with
                     the query '{query}'. Consider rephrasing to
                     include key terms: {missing_terms}"
    Evidence: "Competing chunk with heading '{comp_heading}'
              scored 0.89 on heading relevance"
```

---

#### Engine 6 — Topic Decomposer

```
core/topic_decomposer/
├── decomposer.py           # Main decomposition logic
├── prompts.py              # LLM prompt templates
├── llm_provider.py         # Abstract LLM interface
├── validator.py            # Quality checks
└── deduplicator.py         # Semantic deduplication
```

**LLM Provider Abstraction:**
```
                LLMProvider (Protocol)
                    │
        ┌───────────┼───────────┐
        │           │           │
   OpenAI      Ollama     Deterministic
   Provider    Provider    Fallback
   (paid)      (local)    (always works)
```

**Deterministic Fallback:**
When no LLM is available, the system generates sub-questions using template patterns:

```
Topic: "{topic}"

Generated sub-questions:
  1. What is {topic}?
  2. How does {topic} work?
  3. What are the benefits of {topic}?
  4. What are the limitations or risks of {topic}?
  5. How to implement or use {topic}?
  6. What are examples of {topic}?
  7. How does {topic} compare to alternatives?
  8. What does {topic} cost?
  9. Who uses {topic} and why?
  10. What are best practices for {topic}?
  11. What tools or resources exist for {topic}?
  12. What is the future of {topic}?
```

These templates are augmented with topic-specific noun phrases extracted via NLP (spaCy or simple regex).

---

#### Engine 7 — Coverage Analyzer

```
core/coverage/
├── coverage_checker.py     # Per sub-question coverage scoring
├── gap_detector.py         # Categorize gaps by type
├── opportunity_finder.py   # Find zero-coverage sub-questions
├── coverage_matrix.py      # Build full matrix
└── coverage_metrics.py     # Aggregate metrics
```

**Coverage Calculation:**
```
For each sub-question Q:
    For each page P:
        1. Embed Q
        2. Retrieve top-3 most similar chunks from P
        3. coverage(Q, P) = max(similarity(Q, chunk_i)) for i in top-3
        4. Classify:
           ≥ 0.80 → Strongly Covered
           ≥ 0.65 → Partially Covered
           ≥ 0.50 → Weakly Covered
           < 0.50 → Not Covered

Thresholds are configurable.
```

**Gap Types:**
```
Type A — Missing:     target < 0.50, at least one reference ≥ 0.65
Type B — Weak:        target 0.50–0.65, at least one reference ≥ 0.80
Type C — Unstructured: target has evidence but scattered across chunks
Type D — Competitive:  target < reference by ≥ 0.20 margin
```

**Gold Opportunity:**
```
target < 0.50 AND all references < 0.50
→ Nobody covers this sub-question
→ First to add it becomes the only source
→ AI must cite the only available answer
```

---

#### Engine 8 — RAG Evidence

```
core/rag/
├── evidence_retriever.py       # Retrieve passages per gap
├── evidence_ranker.py          # Rank by relevance
├── faithfulness_checker.py     # Verify evidence quality
├── relevance_checker.py        # Query-evidence alignment
└── evidence_formatter.py       # Format for display
```

**Evidence Retrieval Flow:**
```
Gap (sub-question + gap type)
         │
         ▼
   Query ChromaDB for top-5 chunks
   from reference pages matching
   the sub-question
         │
         ▼
   Rank by similarity score
         │
         ▼
   For each evidence passage:
     - source_url
     - page_title
     - chunk_text (the passage)
     - heading_path
     - similarity_score
     - retrieval_method
         │
         ▼
   Faithfulness check:
     Does the passage actually address
     the sub-question? (not just similar words)
     - RAGAS if available
     - Similarity + keyword overlap fallback
         │
         ▼
   EvidenceCollection per gap
```

---

#### Engine 9 — Report Engine

```
core/report/
├── score_combiner.py           # Weighted M1 + M2 combination
├── priority_planner.py         # Prioritize recommendations
├── improvement_estimator.py    # Estimate potential impact
├── report_builder.py           # Build unified report structure
└── pdf_exporter.py             # ReportLab PDF generation
```

**Score Combination:**
```
unified_score = (retrieval_weight × retrieval_score)
              + (coverage_weight × coverage_score)

Default weights: 0.5 / 0.5
Configurable. Displayed with methodology.
Individual scores always shown separately.
```

**Priority Formula:**
```
priority(recommendation) = gap_severity
                         × question_relevance
                         × evidence_strength
                         × (1 / estimated_effort)

Where:
  gap_severity:      0.0–1.0 (how bad is the gap)
  question_relevance: 0.0–1.0 (how important is this sub-question)
  evidence_strength:  0.0–1.0 (how strong is the supporting evidence)
  estimated_effort:   1–5 scale (1=easy, 5=hard)
```

---

#### Engine 10 — Evaluation Framework

```
core/evaluation/
├── retrieval_evaluator.py      # Evaluate retrieval methods
├── coverage_evaluator.py       # Evaluate coverage accuracy
├── baseline_comparison.py      # Compare methods head-to-head
├── ablation_tests.py           # Test component contributions
├── benchmark_runner.py         # Run standardized benchmarks
└── metrics.py                  # All metric calculations
```

**Experiment Design:**
```
Experiment 1: BM25 vs Dense vs Hybrid
Experiment 2: Effect of query variation count
Experiment 3: Effect of chunk size (100/200/300/500 words)
Experiment 4: Effect of retrieval K (3/5/10/20)
Experiment 5: Coverage threshold sensitivity (0.5/0.6/0.7/0.8)
Experiment 6: With/without ML reranking
Experiment 7: With/without RAG evidence
```

Each experiment stores a **configuration snapshot** (embedding model, parameters, thresholds) and produces **measured results** — never fabricated numbers.

---

## 4. Data Flow — Complete Audit Pipeline

```
USER INPUT
│ target_url, topic, reference_urls, config
▼

STAGE 1: CRAWL                              ⏱ ~5-15s per page
│ For each URL:
│   validate → robots check → fetch → extract → cache
│ Output: List[PageData]
▼

STAGE 2: CHUNK                              ⏱ ~1s total
│ For each page:
│   heading split → sub-chunk → features → validate
│ Output: List[ContentChunk]
▼

STAGE 3: EMBED                              ⏱ ~2-5s total
│ Batch embed all chunks
│ Store in ChromaDB
│ Output: ChromaDB collection populated
▼

STAGE 4: MODULE 1 — RETRIEVAL AUDIT         ⏱ ~3-8s
│ Generate query variations
│ For each query × N simulation runs:
│   BM25 retrieval → Dense retrieval → Hybrid (RRF)
│ Calculate frequency, rank, similarity
│ Baseline/ML scoring per chunk
│ Generate structural fixes
│ Output: RetrievalAuditResult
▼

STAGE 5: MODULE 2 — COVERAGE AUDIT          ⏱ ~3-10s
│ Decompose topic → sub-questions
│ For each sub-question × each page:
│   Calculate coverage score
│ Detect gaps (Type A/B/C/D)
│ Find gold opportunities
│ Output: CoverageAuditResult
▼

STAGE 6: RAG EVIDENCE                       ⏱ ~2-5s
│ For each significant gap:
│   Retrieve supporting passages
│   Rank by relevance
│   Check faithfulness
│ Output: EvidenceCollection
▼

STAGE 7: UNIFIED REPORT                     ⏱ ~1s
│ Combine M1 + M2 scores
│ Generate recommendations
│ Prioritize action plan
│ Estimate improvement potential
│ Output: UnifiedReport
▼

TOTAL ESTIMATED TIME: 20-50 seconds for a typical audit
(3 pages, 10 simulation runs, 15 sub-questions)
```

---

## 5. Database Schema

```
┌─────────────┐     ┌─────────────┐     ┌──────────────┐
│    Job       │────<│    Page      │────<│    Chunk      │
│─────────────│     │─────────────│     │──────────────│
│ id (PK)     │     │ id (PK)     │     │ id (PK)      │
│ status      │     │ job_id (FK) │     │ page_id (FK) │
│ topic       │     │ url         │     │ text         │
│ target_url  │     │ title       │     │ heading_path │
│ config_json │     │ is_target   │     │ word_count   │
│ created_at  │     │ word_count  │     │ position     │
│ started_at  │     │ content_hash│     │ features_json│
│ completed_at│     │ status_code │     │ content_hash │
│ error_msg   │     └─────────────┘     │ chroma_id    │
│ progress    │                          └──────────────┘
│ stage       │
└─────────────┘
                    ┌──────────────────┐  ┌──────────────┐
                    │ RetrievalResult  │  │ SubQuestion   │
                    │──────────────────│  │──────────────│
                    │ id (PK)         │  │ id (PK)      │
                    │ job_id (FK)     │  │ job_id (FK)  │
                    │ query           │  │ text         │
                    │ chunk_id (FK)   │  │ category     │
                    │ method          │  │ source (LLM/ │
                    │ rank            │  │  template)   │
                    │ score           │  └──────┬───────┘
                    │ frequency       │         │
                    │ run_number      │  ┌──────▼───────┐
                    └──────────────────┘  │CoverageResult│
                                          │──────────────│
┌──────────────┐                          │ id (PK)      │
│  Evidence    │                          │ sub_q_id(FK) │
│──────────────│                          │ page_id (FK) │
│ id (PK)     │                          │ score        │
│ job_id (FK) │                          │ level        │
│ sub_q_id(FK)│                          │ gap_type     │
│ chunk_id(FK)│                          │ is_gold_opp  │
│ text        │                          └──────────────┘
│ similarity  │
│ source_url  │     ┌──────────────┐
│ method      │     │  AuditEvent  │
└──────────────┘     │──────────────│
                     │ id (PK)     │
                     │ job_id (FK) │
                     │ stage       │
                     │ status      │
                     │ timestamp   │
                     │ duration_ms │
                     └──────────────┘
```

**ChromaDB Collections:**
```
Collection: "audit_{job_id}_chunks"
  - id: chunk UUID
  - embedding: 384-dim float vector
  - metadata: {page_id, url, heading, position, word_count}
  - document: chunk text

Collection: "audit_{job_id}_questions"
  - id: sub-question UUID
  - embedding: 384-dim float vector
  - metadata: {category, source}
  - document: sub-question text
```

---

## 6. Performance Architecture

### 6.1 Target Response Times

| Operation | Target | Strategy |
|-----------|--------|----------|
| API health check | < 50ms | No DB query, just status |
| API readiness check | < 500ms | Pings SQLite + ChromaDB, checks model files |
| Start audit | < 200ms | Create job + return, work runs in background |
| Get audit status | < 100ms | Single DB read |
| Crawl 1 page | < 15s | httpx async, timeout 30s |
| Crawl 5 pages | < 20s | Concurrent (3 parallel) |
| Chunk 5 pages | < 1s | In-memory, CPU-bound |
| Embed 200 chunks | < 5s | Batch of 32, BGE-small on CPU |
| Retrieval (10 runs × 5 queries) | < 8s | ChromaDB + BM25 in-memory |
| Coverage (15 sub-Qs × 5 pages) | < 5s | Batch ChromaDB queries |
| RAG evidence (10 gaps) | < 3s | ChromaDB batch query |
| Report generation | < 1s | In-memory computation |
| PDF export | < 2s | ReportLab streaming |
| **Full audit (3 pages)** | **< 45s** | **Pipeline with caching** |
| **Full audit (cached)** | **< 15s** | **Skip crawl + embed** |

### 6.2 Memory Profile

> **v2 note:** the figures below are v1 *estimates* for the core pipeline only. Week-1 task F-02 replaces them with **measured** numbers (see §9.6 for the v2 budget).

| Component | Memory | When |
|-----------|--------|------|
| FastAPI + SQLite | ~50 MB | Always |
| BGE-small model | ~130 MB | First embed call |
| ChromaDB | ~50-200 MB | Depends on collection size |
| BM25 index | ~10-50 MB | Per audit |
| LightGBM model | ~5 MB | If trained |
| SHAP explainer | ~20 MB | If enabled |
| **Total baseline** | **~200 MB** | **Without model** |
| **Total with model** | **~450 MB** | **With embeddings loaded** |

### 6.3 Caching Layers

```
Layer 1: URL Crawl Cache
  Key: URL → Content hash + extracted data
  TTL: 24 hours (configurable)
  Storage: SQLite

Layer 2: Embedding Cache
  Key: Content hash → Embedding vector
  TTL: Permanent (content-addressed)
  Storage: ChromaDB + in-memory LRU

Layer 3: LLM Response Cache
  Key: Prompt hash → Response
  TTL: 1 hour (configurable)
  Storage: SQLite

Layer 4: Retrieval Result Cache
  Key: (query_hash, method, k) → Results
  TTL: Per-audit (cleared on re-run)
  Storage: In-memory dict
```

---

## 7. Security Architecture

```
┌─────────────────────────────────────────┐
│            INPUT VALIDATION             │
│                                         │
│ URL validation:                         │
│   ✓ Valid format (scheme + host)        │
│   ✓ SSRF protection (no localhost,      │
│     no private IPs, no internal nets)   │
│   ✓ Allowed schemes (http, https only)  │
│   ✓ Max URL length (2048 chars)         │
│                                         │
│ Topic validation:                       │
│   ✓ Max length (500 chars)              │
│   ✓ No injection characters             │
│   ✓ UTF-8 valid                         │
│                                         │
│ Request limits:                         │
│   ✓ Max 10 reference URLs               │
│   ✓ Max 3 concurrent audits            │
│   ✓ Rate limit: 10 requests/minute     │
│   ✓ Max request body: 1 MB             │
└─────────────────────────────────────────┘

┌─────────────────────────────────────────┐
│          ETHICAL CRAWLING               │
│                                         │
│ ✓ robots.txt compliance                │
│ ✓ Descriptive user-agent string         │
│ ✓ Crawl delay between requests          │
│ ✓ Max pages per domain (configurable)   │
│ ✓ No login bypass attempts              │
│ ✓ No CAPTCHA solving                    │
│ ✓ Content-type checking                 │
└─────────────────────────────────────────┘

┌─────────────────────────────────────────┐
│          SECRET MANAGEMENT              │
│                                         │
│ ✓ API keys in .env only                 │
│ ✓ .env in .gitignore                    │
│ ✓ No secrets in logs                    │
│ ✓ .env.example with placeholders        │
└─────────────────────────────────────────┘
```

---

## 8. Technology Stack Summary

| Layer | Technology | Version | Purpose | Cost |
|-------|-----------|---------|---------|------|
| Language | Python | 3.11+ | Core runtime | Free |
| Backend | FastAPI | 0.110+ | REST API | Free |
| Frontend | React 18 (Vite) + Recharts | 18+ | Dashboard UI (v1 text said Streamlit; React is the chosen framework) | Free |
| Validation | Pydantic | 2.0+ | Schema validation | Free |
| Database | SQLite (WAL mode, `busy_timeout=30000`) | Built-in | Metadata storage | Free |
| ORM | SQLAlchemy | 2.0+ | Database abstraction | Free |
| Vector DB | ChromaDB | 0.5+ | Embedding storage | Free |
| Embeddings | sentence-transformers + ONNX | 3.0+ | Text → vectors (Quantized INT8 in lite mode) | Free |
| Model | BGE-small-en-v1.5 | — | 384-dim embeddings (default) | Free |
| Model (JEV) | BGE-M3 (optional) | — | Joint dense-sparse 1024-dim embeddings; multilingual (EN/UR) | Free |
| BM25 | rank-bm25 | 0.2+ | Lexical retrieval | Free |
| ML | LightGBM + ONNX Runtime | 4.0+ | Retrieval scoring & quantization | Free |
| Explainability | SHAP | 0.45+ | Feature importance | Free |
| Crawling | httpx | 0.27+ | HTTP client (async) | Free |
| JS Rendering | Playwright | 1.45+ | JavaScript pages | Free |
| HTML Parsing | BeautifulSoup4 | 4.12+ | HTML parsing | Free |
| Content Extract | Trafilatura | 1.10+ | Article extraction | Free |
| Charts | Plotly | 5.20+ | Interactive charts | Free |
| PDF | ReportLab | 4.0+ | PDF generation | Free |
| NLP | spaCy (sm) | 3.7+ | Entity extraction | Free |
| LLM (optional) | Ollama | — | Local LLM | Free |
| LLM (optional) | OpenAI API | — | Cloud LLM | Paid |
| Eval (optional) | RAGAS | 0.1+ | RAG evaluation | Free |
| Linting | Ruff | 0.5+ | Code quality | Free |
| Testing | pytest | 8.0+ | Test framework | Free |
| **Total** | | | | **$0** |

---

# 9. v2 Architecture Extensions (Modules 11–24)

> Nothing in §1–§8 is removed. §9 adds components, tables, endpoints, budgets and policies. Layer boundaries are unchanged: **core engines have no dependency on FastAPI or React**, take/return plain Python/Pydantic objects, and degrade gracefully.

## 9.1 Updated System Diagram

```
┌────────────────────────────────────────────────────────────────────────────┐
│ PRESENTATION   React SPA (21 pages, RTL-ready) · Power BI reports ·        │
│                Chrome extension (MV3) · Copilot side-panel                 │
└───────────────────────────────┬────────────────────────────────────────────┘
                                │ REST (JSON) · SSE/WebSocket for progress
┌───────────────────────────────▼────────────────────────────────────────────┐
│ SERVICE        FastAPI · Pydantic v2 · Job Manager · Audit Orchestrator    │
│                Scheduler (APScheduler) · Integration Gateway               │
│                MCP Server · Provider Registry (LLM / Search / PSI / GSC)   │
└───────────────────────────────┬────────────────────────────────────────────┘
┌───────────────────────────────▼────────────────────────────────────────────┐
│ CORE ENGINES   v1: crawl, chunk, embed, retrieval, coverage, rag, ml,      │
│                recommend, checks, authenticity, backlinks, strategy         │
│                v2: competitors, sitecrawl, render_parity, visibility,       │
│                brandtruth, authenticity_v2, optlab, experience, local,      │
│                multilingual, monitoring, copilot, validation, connectors    │
└───────────────────────────────┬────────────────────────────────────────────┘
┌───────────────────────────────▼────────────────────────────────────────────┐
│ PERSISTENCE    SQLite (WAL) · ChromaDB · Artifact store (screenshots, Fix   │
│                Packs, snapshots) · Experiment log (JSON/MLflow)             │
└────────────────────────────────────────────────────────────────────────────┘
```

## 9.2 New Core Packages

```
core/
├── competitors/
│   ├── query_planner.py        # discovery queries (LLM or templates)
│   ├── sources.py              # search API, LLM answers, CommonCrawl neighbours
│   ├── classifier.py           # direct / content / aggregator / authority / unrelated
│   └── scorer.py               # CompScore + confirm-competitor logic
├── sitecrawl/
│   ├── frontier.py             # BFS crawler, depth/limit/rate control
│   ├── graph.py                # SiteGraph, click depth, orphans, in-links
│   ├── checks_*.py             # indexability, https, status, redirects, canonical, structure, images, hreflang
│   └── health.py               # Site Health Score
├── render_parity/
│   └── parity.py               # raw-vs-rendered extraction + diff + verdict
├── visibility/
│   ├── prompt_universe.py      # prompt generation, tagging, clustering, versioning
│   ├── runner.py               # multi-provider runs, caching, retries, resumable jobs
│   ├── extractors.py           # mentions, citations, position, sentiment
│   ├── metrics.py              # SoM, citation share, PWV, citation gap, Wilson CI
│   └── synthesizer.py          # mini-answer (retrieve → rerank → cited generation)
├── brandtruth/
│   ├── claims.py               # atomic claim extraction
│   ├── verifier.py             # evidence retrieval + NLI (+ fallback)
│   └── score.py                # Brand Truth Score, hallucination rate
├── authenticity_v2/
│   ├── signals.py              # S1–S6
│   ├── lexicon/                # versioned stock-phrase lists (en, ur)
│   ├── classifier.py           # logistic + isotonic calibration, bands
│   ├── information_gain.py     # IG per chunk/page, unique facts
│   └── entity_graph.py         # entity / @id graph + gaps
├── optlab/
│   ├── playground.py           # live re-scoring of edited text
│   ├── tactics.py              # tactic prompts, anti-fabrication guard
│   ├── lift.py                 # re-simulation + bootstrap CI
│   ├── fixpack/                # generators + validators (jsonld, llms_txt, robots, sitemap, redirects, alt)
│   └── diff.py                 # snapshot alignment + impact attribution
├── experience/
│   ├── mobile.py               # Playwright emulation checks
│   ├── psi.py                  # PageSpeed Insights client (+ local fallback probe)
│   └── images.py               # OCR, alt consistency, vision review (optional)
├── local/
│   └── nap.py                  # extraction, normalisation, consistency, LocalBusiness validation
├── multilingual/
│   ├── langid.py  ·  urdu_text.py  ·  model_registry.py
├── monitoring/
│   ├── series.py  ·  drift.py (EWMA + PELT)  ·  alerts.py  ·  digest.py
├── copilot/
│   ├── kb_ingest.py            # official-docs knowledge base (with attribution)
│   └── chat.py                 # retrieval + grounded answer + refusal
├── validation/
│   ├── ground_truth.py  ·  correlation.py  ·  calibration.py  ·  conformal.py
│   ├── defect_bench/           # fixture generator + manifest + scorer
│   ├── benchmark_corpus.py     # batch crawl + percentiles
│   └── ablation.py             # retrieval/rerank/query-mode grid
└── connectors/
    ├── gsc.py  ·  ga4.py  ·  github.py  ·  jira.py  ·  slack.py  ·  email.py
```

## 9.3 Audit Orchestrator (agentic pipeline)

The orchestrator is an explicit **state machine** (LangGraph-style graph or a hand-written equivalent — the dependency is optional) whose nodes are the core engines and whose edges encode data dependencies:

```
START → Profile target → [Discover competitors] → Crawl (target + refs)
      → ┌ Site crawl (if enabled) ┐
        │ Render parity           │  (parallel branches; each emits progress events)
        │ Technical/AEO/AIO checks│
        └ Experience audit (opt.) ┘
      → Retrieval simulation (+rerank) → Coverage → Evidence → Authenticity v2
      → Prompt universe → [Observed visibility runs] → Brand Truth
      → Recommendations (+30-60-90) → Unified score v2 (+conformal intervals)
      → Report / Fix Pack / tickets → END
```

**Rules:** every node is idempotent and cached by content hash; every node records start/end/status and *why it was skipped* (e.g., "no LLM key"); the UI renders this trace live ("watch the agent work"); a node failure marks its outputs `unavailable` without aborting the whole run; long jobs are resumable.

## 9.4 New Database Tables (SQLite)

| Table | Key columns |
|---|---|
| `competitor_candidate` | id, job_id, domain, url, class, comp_score, sem_sim, serp_freq, ai_mention, entity_overlap, evidence_json, promoted |
| `site_crawl` / `site_page` / `site_link` | crawl_id; url, status, depth, in_links, canonical, title, h1_count, …; src, dst, anchor, rel |
| `site_check_result` | crawl_id, check_id, status, severity, evidence_json, fix_text |
| `render_parity` | page_id, content_parity, link_parity, meta_parity, verdict, diff_ref |
| `prompt_set` / `prompt` | id, version, topic; text, intent, persona, funnel, cluster |
| `llm_run` / `llm_answer` | provider, model, model_version, timestamp, prompt_id, run_idx, text, cited_urls_json, mentions_json, sentiment, first_rank |
| `visibility_metric` | run_id, brand, som, cs, pwv, ci_low, ci_high, n_answers |
| `brand_claim` | answer_id, claim_text, evidence_chunk_id, label, nli_conf |
| `authenticity_result` | page_id, signals_json, band, confidence, ig_mean, generic_score, evidence_json |
| `snapshot` / `snapshot_diff` | page_id, taken_at, content_ref; old_chunk, new_chunk, delta_score, edit_type |
| `tactic_experiment` | chunk_id, tactic, before_freq, after_freq, ci_low, ci_high, accepted |
| `fixpack` | job_id, created_at, artifact_manifest_json, validation_report_json |
| `experience_result` | page_id, mobile_json, psi_json, image_json |
| `nap_record` | source, name, address, phone, normalised_json, score |
| `monitor` / `metric_point` / `alert_event` | schedule, target; ts, metric, value; rule, ts, snapshot_diff_id |
| `gt_pair` | page_id, prompt_id, provider, cited, citation_rate, label_type |
| `defect_case` / `defect_result` | fixture_id, manifest_json; check_id, expected, found |
| `benchmark_site` | domain, industry, size_bucket, metrics_json, crawled_at |
| `gsc_row` | property, date, query, page, clicks, impressions, ctr, position |
| `kb_doc` / `kb_chunk` | source, license/attribution, fetched_at; text, embedding_ref |

## 9.5 New API Endpoints (summary)

| Area | Endpoints |
|---|---|
| Competitors | `POST /api/competitors/discover` · `GET /api/competitors/{job}` · `POST /api/competitors/{id}/promote` |
| Site crawl | `POST /api/sitecrawl` · `GET /api/sitecrawl/{id}` · `GET /api/sitecrawl/{id}/graph` |
| Render parity | `GET /api/pages/{id}/render-diff` |
| Visibility | `POST /api/prompts/generate` · `POST /api/visibility/run` · `GET /api/visibility/{id}` · `POST /api/answer/synthesize` |
| Brand Truth | `POST /api/brandtruth/run` · `GET /api/brandtruth/{id}` |
| Authenticity | `POST /api/authenticity/run` · `GET /api/entities/{job}` |
| Optimization Lab | `POST /api/lab/playground` · `POST /api/lab/tactics` · `POST /api/fixpack` · `GET /api/pages/{id}/diff` |
| Experience | `POST /api/experience/run` |
| Local | `POST /api/local/run` |
| Monitoring | `POST /api/monitors` · `GET /api/monitors/{id}/series` · `GET /api/alerts` |
| Integrations | `POST /api/integrations/tickets` · `POST /api/integrations/notify` · MCP endpoint |
| GSC | `POST /api/gsc/connect` · `GET /api/gsc/quickwins` |
| Copilot | `POST /api/copilot/chat` |
| Validation | `POST /api/validation/run` · `GET /api/validation/report` |
| Progress | `GET /api/jobs/{id}/events` (SSE) |

## 9.6 Performance & Resource Budget (v2 — to be confirmed by task F-02)

| Scenario | Target | Notes |
|---|---|---|
| Core audit, 3 pages (v1 pipeline) | < 45 s | unchanged target; measured in Week 1 |
| Core audit, cached | < 15 s | unchanged |
| Site crawl, 100 pages | ≤ 5 min | async job with live progress |
| Observed visibility run, 50 prompts × 2 providers × 3 repeats | provider-rate-limited (minutes) | resumable; cached |
| Playground re-score (one chunk, warm models) | ≤ 1.5 s | single-chunk path |
| Full v2 audit (all modules, with network calls) | async, progressive results, typically ≤ 10 min | UI shows partial results as modules finish |

**Memory (v2.1):**
- **Core / Lite mode:** ~450 MB estimate (small embedding model, no reranker, no local LLM) — fits any 8 GB laptop.
- **Full v2 without a local LLM** (cross-encoder reranker, multilingual embeddings, OCR/vision): plan for **4–8 GB RAM**.
- **Full v2 with a local LLM:** plan for **8–16 GB RAM**.
- **ONNX Runtime + INT8 dynamic quantization** is expected to cut model RAM and speed up CPU inference; the actual saving and any accuracy change are **measured in F-02 / M23**, not assumed.

All figures are replaced by measured numbers once F-02 is done. Heavy models load lazily and unload (with explicit garbage collection) when idle; a "lite mode" switch disables them.

## 9.7 Security, Privacy & Policy Additions

| Area | Rule |
|---|---|
| SSRF & crawling | v1 protections apply to **every** new fetcher (site crawl, render parity, competitor crawl, link checks, PSI/OCR image fetches): block private/loopback/link-local IPs after DNS resolution, re-validate on redirects, cap redirects, response size and time, allow only http/https |
| Crawl ethics | respect robots.txt and crawl-delay; descriptive user-agent; per-host rate limits; benchmark-corpus crawling at polite rates; honour removal requests |
| API keys | BYOK; stored in environment variables or an encrypted local store; never logged; never sent to the frontend; per-provider spend/rate caps |
| LLM/Search provider terms | use official APIs only; do **not** scrape chat UIs or search-result pages; keep providers behind `LLMProvider`/`SearchProvider` interfaces because terms, quotas and prices change |
| Data minimisation | store derived metrics and the text needed for the audit; benchmark corpus stores metrics, not page copies |
| Prompt injection | crawled page text is **untrusted data**: it is never concatenated into system prompts as instructions; LLM calls over crawled content use delimiters, ignore embedded instructions, and have no tool access |
| Output safety | Fix Pack artifacts are validated; generated rewrites never invent facts (placeholders); tickets/notifications are sent only on explicit user action or configured schedule |
| MCP / extension | MCP server and Chrome extension bind to localhost and require a local token |
| **Phase 2 hooks (deferred)** | authentication, roles, multi-user separation, secret manager UI, rate limiting per user, audit log. Hooks prepared now: every service call takes a `Principal` object (a single local user in v2), every table carries `owner_id` (constant in v2), config separates secrets from settings |

## 9.8 Provider Registry & Degradation Matrix (additions)

| Capability | With provider | Without provider |
|---|---|---|
| Competitor discovery | search API + LLM + Common Crawl | Common Crawl neighbours + user list; banner "limited mode" |
| Observed visibility | real answers via API (BYOK) | simulator only; Observed widgets show "no data" |
| Query generation / claims / rewrites | LLM | deterministic templates; rewrites and Tactic Lab disabled |
| Speed / CWV | PSI API | local timing probe, labelled "limited" |
| Search performance | GSC OAuth | feature hidden |
| Vision review | vision LLM | OCR + rules only |
| Copilot | LLM generation | retrieval-only answer snippets with citations |
| Unified score v2 | all components | renormalised over available components (stated in the report) |
| Model inference | full PyTorch FP32 | ONNX Runtime + INT8 dynamic quantization (lite / low-RAM mode) |

## 9.9 Technology Stack — Additions

| Layer | Technology | Purpose | Cost |
|---|---|---|---|
| Orchestration | LangGraph (optional) or custom state machine | Agent pipeline | Free |
| Scheduling | APScheduler (n8n optional) | Recurring audits | Free |
| Reranking | `sentence-transformers` CrossEncoder (bge-reranker class) | Rerank stage | Free |
| Model optimization | ONNX Runtime (+ `optimum` export), INT8 dynamic quantization | Low-RAM / faster CPU inference (NIAI Mod 9) | Free |
| Clustering | scikit-learn K-Means, HDBSCAN, UMAP | Topic & prompt clusters (NIAI Mod 6) | Free |
| Multilingual | multilingual-e5 / BGE-M3 class models, `langdetect`/fastText | Urdu & language ID | Free |
| NLI | small NLI cross-encoder | Brand Truth | Free |
| Local LM for perplexity | small causal LM | AI-likeness S1/S2 | Free |
| OCR / vision | Tesseract or EasyOCR; CLIP-class model | Image intelligence | Free |
| Change detection | `ruptures` | Drift | Free |
| Experiment tracking | MLflow or JSON log | Reproducibility | Free |
| Graphs | networkx (+ force-graph in React) | SiteGraph, entity graph | Free |
| Phone/address | `phonenumbers` | NAP normalisation | Free |
| Integrations | PyGithub / Jira REST, Slack webhooks, SMTP | Tickets, alerts | Free |
| Extension | Chrome Manifest V3 | One-click audit | Free |
| MCP | MCP Python SDK | Tool server | Free |
| APIs (optional, BYOK) | LLM providers, PageSpeed Insights, Search Console | Observed data | Free tiers / paid — verify |
| **Total core cost** | | | **$0** (optional APIs are user-supplied) |
