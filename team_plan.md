# Team Plan — The Bug Slayers

**Project:** AI Augmented Precision Auditing  
**Duration:** 4 Weeks (Oct 7 – Nov 3, 2026)  
**Team Size:** 3  
**Architected & Coordinated by:** M Noman Zafar  

> **v2 (October 2026):** a 30-day, 24/7 extended plan is appended at the end of this file ("v2 Plan"). It supersedes the dates below; the v1 plan is kept for reference.

---

## System Architecture (Designed by M Noman Zafar)

```
┌─────────────────────────────────────────────────────────┐
│              PRESENTATION LAYER                         │
│   React 18 SPA (11 pages)  +  Power BI Analytics        │
│   Recharts · Dark Theme · Real-Time Polling              │
└────────────────────────┬────────────────────────────────┘
                         │ REST API (JSON)
┌────────────────────────▼────────────────────────────────┐
│              SERVICE LAYER                               │
│   FastAPI Backend · Async · Pydantic v2 Schemas          │
│   Audit Orchestrator · Job Manager · Report Generator    │
└────────────────────────┬────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────┐
│              CORE ENGINE LAYER                           │
│                                                          │
│  Crawler · Chunker · Embedder · Retrieval · ML Scorer    │
│  Topic Decomposer · Coverage · RAG · Recommendations     │
│  SEO/AEO/AIO Checks · Feature Engineering                │
└────────────────────────┬────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────┐
│              PERSISTENCE LAYER                           │
│   SQLite (WAL mode)  │  ChromaDB (vectors)               │
│   Content Hash Cache  │  Model Artifacts                  │
└─────────────────────────────────────────────────────────┘
```

---

## Team Specializations

| Member | Specialization | Modules Owned |
|--------|---------------|---------------|
| **M Noman Zafar** | System Architecture, AI/ML Pipeline, Full-Stack Development | Architecture design, hybrid retrieval engine (BM25 + Dense + RRF), stochastic simulation, LLM integration, ML scoring (LightGBM + SHAP), React frontend (11 pages), Power BI dashboards (4 reports), FastAPI orchestration layer |
| **Iqra Shahzadi** | Data Pipeline Engineering | Web crawler (httpx async), HTML parser (Trafilatura + BS4), heading-aware chunker, embedding pipeline (BGE-small-en-v1.5), ChromaDB vector store, coverage analyzer, gap detector, backend API routes |
| **Humaira Sehar** | NLP & Content Analysis | 18+ SEO/AEO/AIO automated checks, 20 chunk-level feature extractors, recommendation engine with evidence grounding, content strategy module, unit testing, documentation |

---

## Technical Decision Log

Key architectural and algorithmic decisions made during project design:

| Decision | Rationale | Decided By |
|----------|-----------|------------|
| Hybrid retrieval via RRF instead of linear score combination | RRF is rank-based and avoids the calibration problem between unbounded BM25 scores and bounded cosine similarity | Noman |
| Stochastic N-run simulation instead of single-query testing | Real AI engines have variance from query routing, ANN approximations, and model updates — Monte Carlo approach captures this | Noman |
| Heading-aware chunking instead of fixed-size splitting | Preserves semantic coherence within chunks, producing cleaner embeddings and more meaningful retrieval | Noman + Iqra |
| spaCy for NER instead of transformer-based models | Runs locally at near-zero latency, no GPU required, sufficient for entity extraction tasks | Noman + Humaira |
| React + Power BI instead of Streamlit | React provides superior UX (SPA routing, real-time updates, component reuse); Power BI adds advanced analytics capabilities | Noman |
| Content hash caching at every layer | Avoids redundant computation for unchanged content across repeat audits | Noman + Iqra |
| $0 cost constraint — no paid APIs | Proves the system can achieve production-grade results using only open-source tools and local compute | Team decision |

---

## Week-by-Week Plan

---

### 📅 WEEK 1: Foundation (Oct 7 – Oct 11)

**Goal:** Project setup, data pipeline functional, React skeleton live, retrieval engine started

| Day | Noman | Iqra | Humaira |
|-----|-------|------|---------|
| **Mon** | Design system architecture. Set up monorepo structure (`backend/`, `frontend/`, `core/`, `powerbi/`). Initialize React app (Vite) + FastAPI boilerplate with Pydantic schemas | Set up Python virtual environment. Install core dependencies (httpx, bs4, trafilatura, spaCy). Create `core/crawler/` module structure | Set up spaCy language model. Create `core/seo_checker/` module. Define all 18+ audit check function signatures |
| **Tue** | Build React app shell: Sidebar navigation (React Router, 11 routes), Header component, dark theme (CSS custom properties). Build `InputPage.jsx` — audit configuration form | Implement `page_fetcher.py` — async HTTP fetching with httpx, configurable timeout, exponential backoff retries. Implement `robots_checker.py` — robots.txt parsing and AI bot detection | Implement first 8 Technical SEO checks: HTTP status code, canonical URL detection, title tag validation, meta description quality, H1 count, heading hierarchy, Schema.org/JSON-LD detection, image alt text audit |
| **Wed** | Build `CrawlStatus.jsx` — real-time progress display with polling. Create `api/client.js` (Axios wrapper). Write FastAPI routes: `POST /api/audit`, `GET /api/audit/{id}/status` | Implement `html_cleaner.py` — Trafilatura + BeautifulSoup4 hybrid content extraction. Implement `canonical.py` — canonical URL deduplication | Implement next 4 checks: internal link analysis, external link counting, word count validation, robots.txt AI bot audit (GPTBot, PerplexityBot, Google-Extended) |
| **Thu** | Implement `bm25_retriever.py` — BM25 lexical retrieval using rank-bm25 library with configurable k1/b parameters | Implement `heading_aware_chunker.py` — split content by H1/H2/H3 headings, recursive sub-chunking with configurable max size (300 words) and overlap (50 words) | Implement AEO checks: FAQ Schema detection (`FAQPage`, `HowTo`, `QAPage` JSON-LD markup), `llms.txt` existence and quality grading |
| **Fri** | Implement `dense_retriever.py` — cosine similarity search via ChromaDB queries with L2-normalized embeddings | Implement `chunk_features.py` — extract first 15 structural/semantic features per chunk (word_count through link_density) | Implement AIO checks: cross-page consistency (title ↔ H1 ↔ meta description ↔ Schema.org alignment), internal link quality analysis |

**✅ Week 1 Checkpoint:** URL submission via React → FastAPI crawls and chunks → features extracted. BM25 + Dense retrievers implemented. All 18+ SEO/AEO/AIO checks defined.

---

### 📅 WEEK 2: AI Core (Oct 14 – Oct 18)

**Goal:** Hybrid retrieval + simulation complete, coverage matrix working, Power BI first dashboard

| Day | Noman | Iqra | Humaira |
|-----|-------|------|---------|
| **Mon** | Implement `rrf.py` — Reciprocal Rank Fusion algorithm (`score = 1/(k+rank_bm25) + 1/(k+rank_dense)`). Implement `hybrid_retriever.py` combining both retrieval strategies | Implement `embedding_model.py` — BGE-small-en-v1.5 wrapper with lazy loading and device auto-detection. Implement `batch_embedder.py` — batch processing (32 chunks/batch) | Implement 5 AEO/AIO/SXO chunk-level features: `has_faq_pattern`, `direct_answer_score`, `entity_clarity`, `scannability_score`, `structured_answer_density` |
| **Tue** | Implement `stochastic_simulator.py` — N-run Monte Carlo retrieval simulation with query variation generation and optional embedding noise injection. Implement `frequency_scorer.py` — compute retrieval frequency, average rank, rank consistency | Implement `vector_store.py` — ChromaDB CRUD operations (add, query, delete collections). Implement `embedding_cache.py` — SHA256 content hash caching to skip re-embedding | Implement Module 10 content trust checks: author detection (Schema.org Person, byline patterns), content freshness scoring, credible source citation scoring |
| **Wed** | Implement LLM integration layer: `llm_provider.py` (abstract protocol), `ollama_provider.py` (local LLM), `deterministic_fallback.py` (12 template patterns + NLP noun phrases). Implement `topic_decomposer.py` | Implement `coverage_checker.py` — per sub-question semantic coverage scoring. Implement `coverage_matrix.py` — full coverage matrix builder | Implement remaining Module 10: expert quote detection, sourced statistics detection, FAQ content pattern detection, entity clarity score, scannability score |
| **Thu** | Build `TechnicalSEO.jsx` — pass/fail checklist with ScoreCard and ScoreTooltip components. Build `RetrievalAudit.jsx` — Recharts frequency bar chart + chunk analysis table | Implement `gap_detector.py` — classify gaps as Type A (Missing), B (Weak), C (Unstructured), D (Competitive) + Gold Opportunities | Implement `topic_decomposer.py` deterministic fallback — 12 question templates augmented with NLP-extracted noun phrases |
| **Fri** | Set up Power BI Desktop. Create `SEO_Audit_Dashboard.pbix` — connect to exported JSON, build SEO health overview with gauges, bar charts, and pass/fail summary | Implement `rag_evidence.py` — retrieve exact competitor paragraphs for each content gap with faithfulness verification | Write unit tests for all 18+ SEO/AEO/AIO audit checks |

**✅ Week 2 Checkpoint:** Hybrid retrieval with RRF works. Stochastic simulation produces stable frequency scores. LLM integration complete with deterministic fallback. Coverage matrix generates gap classifications. First Power BI dashboard ready.

---

### 📅 WEEK 3: ML Integration + End-to-End (Oct 21 – Oct 25)

**Goal:** ML scoring pipeline, full audit pipeline, all dashboards, recommendation engine

| Day | Noman | Iqra | Humaira |
|-----|-------|------|---------|
| **Mon** | Implement `ml_scorer.py` — LightGBM binary classifier predicting `P(retrieved | features)`. Build auto-labeling pipeline from retrieval simulation results. Implement train/test split validation | Implement `audit_orchestrator.py` — the critical service running the full pipeline: Crawl → Chunk → Embed → Retrieve → Score → Report | Implement `recommendation_engine.py` — priority scoring formula: `Priority = Severity × Relevance × Evidence ÷ Effort` |
| **Tue** | Implement SHAP explainability integration — TreeExplainer for LightGBM, feature importance visualization, per-chunk explanation generation. Implement baseline scoring fallback (weighted heuristics, labeled "Baseline Score") | Implement `report_generator.py` — unified report from all module results. Implement `job_manager.py` — job lifecycle (create/update/cancel) | Implement fix generation logic: identify bottom-3 scoring features per chunk, map to recommendation templates, ground in competitor evidence |
| **Wed** | Build remaining React pages: `ContentAudit.jsx` (coverage heatmap), `RAGEvidence.jsx` (evidence cards), `UnifiedReport.jsx` (priority action plan + PDF/CSV/JSON export) | Wire all backend API routes: retrieval results, coverage matrix, evidence passages, unified report, export endpoints | Implement `backlink_engine.py` — CommonCrawl CDX API integration, domain authenticity classification (.gov, .edu, Wikipedia, News, Blog) |
| **Thu** | Create Power BI reports: `Coverage_Heatmap.pbix` (interactive drill-down), `Retrieval_Analysis.pbix` (frequency + rank analytics), `Competitive_Comparison.pbix` (side-by-side metrics) | End-to-end integration testing: submit URL → full pipeline → results displayed on all 11 React pages | Implement `content_strategy.py` — topic cluster mapping using embeddings, keyword cannibalization detection, content refresh recommender |
| **Fri** | Build final React pages: `Methodology.jsx`, `BacklinkInsights.jsx`, `ContentStrategy.jsx`, `CompetitiveComparison.jsx`. Create `fastapi_connector.py` for Power BI data export | Integration bug fixes. Optimize data export pipeline for Power BI consumption | Write unit tests for feature extraction (20 features) and recommendation engine |

**✅ Week 3 Checkpoint:** ML scoring with SHAP explanations working. Full audit pipeline runs end-to-end. All 11 React pages display real data. All 4 Power BI dashboards functional. Recommendation engine generates prioritized action plans.

---

### 📅 WEEK 4: Polish + Demo (Oct 28 – Nov 1)

**Goal:** Production polish, testing on real websites, demo preparation

| Day | Noman | Iqra | Humaira |
|-----|-------|------|---------|
| **Mon** | UI polish: loading skeleton states, error boundaries, micro-animations, responsive layout. Embed Power BI dashboards in React via iframe | Implement `experiment_framework.py` — BM25 vs Dense vs Hybrid comparison with metrics (MRR, NDCG, Hit@K) | Run 3 full audits on real websites. Document edge cases. Fix any failing SEO/AEO/AIO checks |
| **Tue** | Power BI dashboard polish: consistent dark theme, interactive tooltips, drill-through navigation between reports | Performance optimization: content hash caching, lazy model loading, batch embedding, connection pooling | Implement baseline scoring mode (no ML model): deterministic weighted heuristic sum, clearly labeled as "Baseline" in UI |
| **Wed** | Write comprehensive README.md with setup instructions, screenshots, architecture diagram. Record demo video walkthrough | Write integration tests for full pipeline. Stress test with 10+ URL audit batch | Final documentation pass: verify methodology.md formulas match implementation, update user_guide.md with all new features |
| **Thu** | Cross-browser testing (Chrome, Firefox, Edge). Final bug fixes. Rehearse demo presentation | Code cleanup: add docstrings to all public functions, type hints, proper error handling with custom exceptions | Final end-to-end validation: 3 complete audits on different website types (blog, e-commerce, technical documentation) |
| **Fri** | 🎯 **DEMO DAY** — Live demo of full audit workflow + architecture walkthrough | Support demo. Handle any live backend issues | Present NLP/ML methodology. Support Q&A on scoring algorithms |

**✅ Week 4 Checkpoint:** Production-ready MVP. Live demo successful. All documentation complete. README with setup instructions.

---

## Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **React 18 + Vite** | Frontend SPA | 11-page interactive audit dashboard |
| **Recharts** | Chart library | Frequency charts, coverage heatmaps, score gauges |
| **Power BI Desktop** | Analytics | 4 advanced analytics dashboards |
| **FastAPI + Uvicorn** | Backend API | Async REST endpoints with Pydantic validation |
| **SQLite (WAL mode)** | Metadata DB | Jobs, audit results, historical tracking |
| **ChromaDB** | Vector DB | Persistent embedding storage + similarity search |
| **sentence-transformers** | Embeddings | BGE-small-en-v1.5 (384-dim vectors) |
| **rank-bm25** | Lexical search | BM25 keyword retrieval |
| **LightGBM** | ML scoring | Chunk retrievability prediction |
| **SHAP** | Explainability | Feature importance per prediction |
| **httpx (async)** | Web crawling | Async HTTP with connection pooling |
| **Trafilatura + BS4** | Content extraction | Article text isolation + HTML parsing |
| **spaCy (en_core_web_sm)** | NLP | Named entity recognition, noun extraction |
| **Ollama (optional)** | Local LLM | Topic decomposition (with deterministic fallback) |
| **Pydantic v2** | Validation | Request/response schema enforcement |
| **pytest** | Testing | Unit + integration tests |

---

## Mock Data & Prototype Strategy

### Phase 1 — UI Prototype (Week 1)
- React pages render hardcoded mock JSON
- Full 11-page navigation working without backend
- Team reviews design and UX early

### Phase 2 — Backend Connection (Week 2-3)
- Replace mock imports with live FastAPI calls
- Power BI connects to exported JSON/CSV

### Phase 3 — Full Integration (Week 3-4)
- End-to-end: URL input → real audit results
- All dashboards refresh from live data
- Export functionality (PDF/CSV/JSON)

---

## Communication & Workflow

- **Daily standup** (15 min): What I did → What I'll do → Blockers?
- **Git workflow:** Feature branches → Pull requests → Main branch
- **WhatsApp/Discord** for async coordination

---

## Deliverables

| # | Deliverable | Owner | Due |
|---|------------|-------|-----|
| 1 | System architecture design + project documentation | Noman | Week 1 |
| 2 | React app skeleton (11 pages, mock data, dark theme) | Noman | Week 1 |
| 3 | Web crawler + content parser + chunker | Iqra | Week 1 |
| 4 | 18+ SEO/AEO/AIO audit checks | Humaira | Week 1 |
| 5 | Hybrid retrieval engine (BM25 + Dense + RRF) | Noman | Week 2 |
| 6 | Stochastic retrieval simulation | Noman | Week 2 |
| 7 | LLM integration + topic decomposition | Noman | Week 2 |
| 8 | Embedding pipeline + ChromaDB vector store | Iqra | Week 2 |
| 9 | Coverage matrix + gap detection | Iqra | Week 2 |
| 10 | 20 chunk-level feature extractors | Humaira | Week 2 |
| 11 | ML scoring pipeline (LightGBM + SHAP) | Noman | Week 3 |
| 12 | Full end-to-end audit pipeline | Iqra | Week 3 |
| 13 | Recommendation engine + fix generation | Humaira | Week 3 |
| 14 | 4 Power BI analytics dashboards | Noman | Week 3 |
| 15 | All 11 React pages with live data | Noman | Week 3 |
| 16 | All tests passing + documentation | All | Week 4 |
| 17 | Demo + README | All | Week 4 |

---

# v2 Plan: 30-Day Extended Build (24/7 in Shifts)

> **Supersedes the dates of the Week-by-Week plan above** (kept for reference). Scope is **additive**: all v1 modules stay; Modules 11–24 are added. **Day 1 = v2 kickoff day (team sets the date).** Source of truth for scope: `feature_register.md`.

## 1. Team Ownership (proposed — confirm at kickoff)

| Member | Primary ownership | Secondary |
|---|---|---|
| **Noman** | Orchestrator/agents · retrieval + reranker + ML scorer + conformal · M14 prompt universe & metrics · M17 Playground/Tactic Lab/diff · M20 models · M22 Copilot · M23 protocol · Power BI · integration owner | M15 integration, M16 calibration |
| **Iqra** | Crawler · M12 Site Crawl · M13 AI Crawler View · provider adapters & job queue · M18 Playwright/PSI · M21 scheduler/MCP/tickets/extension · M24 GSC · benchmark batch crawls · CI | M11 connectors |
| **Humaira** | M1 checks/schema validation · M10/M16 signals + lexicon · M15 claims/NLI · M17 Fix Pack validators · M19 Local · role-based reports · React pages for content modules · labelling sets | M5 recommendations |

**Rebalancing note:** in v1, Noman owned the whole React frontend, Power BI, FastAPI orchestration *and* the ML core. In v2 React pages for content modules move to Humaira, backend connectors to Iqra; Noman keeps architecture, ML/agents, validation and integration.

## 2. Shift Plan (24/7 without burning out)

| Block | Purpose |
|---|---|
| **Day shift (all three, overlapping ~4 h)** | Design decisions, pair work, code review, merges, standup, demo rehearsal |
| **Evening / night shifts (one person on rotation, ~6–8 h)** | Focused solo build work + **unattended batch jobs** (benchmark crawls, ground-truth runs, model benchmarks) started before sleeping |
| **Mandatory rest** | Everyone sleeps ≥ 6 h; no one works two consecutive overnight shifts; one lighter half-day per week |
| **Handoff note** | 10-line note at each shift end: done / in progress / blocked / next / "don't touch" |
| **Rule** | No solo risky deploy or schema change overnight; merge to `main` only when tests pass |

Batch jobs are the real 24/7 engine: overnight crawls, LLM answer collection, ablation grids and model benchmarks run while people sleep.

## 3. Working Agreements

1. **Contracts first (F-03):** Pydantic models for every module's input/output are merged before implementation, so three people can build in parallel.
2. **Mock-data mode (F-04):** each page works with mock data from Day 2, so UI never waits for backend.
3. **Vertical slices:** each module ships *engine → API → page → test → doc* before the next starts.
4. **Definition of Done:** unit tests, a fixture or benchmark case, API doc, UI page (mock + live), evidence-type label, methodology entry, feature-register status updated.
5. **Git:** trunk-based with short-lived feature branches; PR review by at least one other person; conventional commits; `main` is always runnable.
6. **Weekly demo-ready build (Day 7, 14, 21, 27)** tagged in Git and recorded as a 3-minute screen capture (also the fallback if a live demo fails).
7. **Feature freeze: Day 27.** Days 28–30 are for hardening, documentation, benchmarks, demo rehearsal and buffer.
8. **Decision log:** every architectural decision goes into the Technical Decision Log above (who, why, alternatives).
9. **Single source of truth:** `feature_register.md`; update status in the daily standup.

## 4. Module × Week Schedule

| Module / item | Wk 1 (D1–7) | Wk 2 (D8–14) | Wk 3 (D15–21) | Wk 4 (D22–30) |
|---|---|---|---|---|
| **P0 foundation** F-01…F-07 | ✅ all | | | |
| M0 Crawl/index | build | harden | | |
| M1 Tech/AEO/AIO | build | schema validation | | |
| M2 Retrieval (+ reranker, HyDE, fan-out) | BM25/Dense/RRF | reranker, fan-out | ablations | |
| M3 Coverage · M4 RAG evidence | | build | tune | |
| M5 Recommendations (+30-60-90) | | base | 30-60-90, evidence labels | polish |
| M6 Reports · role-based outputs | | base | Observed/Simulated sections | Exec/Dev/Content (M21.4) |
| M10 Authenticity (v1 features) | | build | finish | |
| ML scorer + calibration + conformal | labels pipeline | weak labels | train/calibrate/conformal | final eval |
| **M11 Competitor Discovery** | contracts, templates | **build** | tune on 10 seed sites | precision eval |
| **M12 Site Crawl & Health** | frontier + graph | **checks** | images/hreflang | defect-bench results |
| **M13 AI Crawler View** | | **build** | | |
| **M14 AI Visibility Tracker** | adapters, prompt sets | **runs + metrics** | synthesizer, citation gap | scale runs |
| **M15 Brand Truth** | | claim labels | **build** | eval |
| **M16 Authenticity v2** | labelled corpus start | signals | **calibrate, IG, entity graph** | site-level view |
| **M17 Optimization Lab** | | | **Playground, Tactic Lab** | Fix Pack, diff |
| **M18 Experience & Images** | | PSI | **mobile, OCR** | vision review |
| M19 Local SEO | | | | **build** |
| **M20 Multilingual (Urdu)** | model benchmark | Urdu set | integrate | Roman Urdu (exp.) |
| **M21 Monitoring & Integrations** | | scheduler skeleton | tickets | **drift, notifications, MCP, extension** |
| **M22 SEO Copilot** | | KB ingest | | **build + eval** |
| **M23 Validation & Benchmarks** | protocol, defect fixtures | ground-truth runs, corpus crawl | ablations, calibration | **final test eval, report** |
| **M24 GSC / GA4** | | OAuth + fetch | quick wins | GA4 (flag) |
| M7 Backlinks · M8 Link opps · M9 Strategy | | | M7 start | **M7/M8/M9 finish** |
| UI pages | shell + mock data (1–11) | pages 12–14 | pages 15–18 | pages 19–21, polish |
| Power BI | data export contract | draft | 4 reports | polish |
| Docs & demo | weekly build tag | | | **final report, slides, rehearsal** |

## 5. Daily Rhythm

| Time | Activity |
|---|---|
| Start of day | 15-min standup (yesterday / today / blockers); read handoff notes |
| Midday | Pair/review block; merge window |
| Late afternoon | Integration test run; update feature register; plan overnight batch jobs |
| End of day | Start batch jobs; handoff note |

## 6. Weekly Milestones and Demo Storylines

| Week | Milestone ("demo-ready build") | Demo story |
|---|---|---|
| 1 (Day 7) | Core pipeline end-to-end via CLI/API with mock UI; site crawl skeleton; prompt sets; benchmark script; first defect fixtures | "Paste a URL → crawl → chunk → hybrid retrieval → scores" |
| 2 (Day 14) | Coverage + evidence + recommendations; competitor discovery; site checks; AI crawler view; first observed LLM runs; GSC fetch | "Don't know your competitors? We find them, show gaps and what AI sees" |
| 3 (Day 21) | ML scorer calibrated; Brand Truth; Authenticity v2; Playground + Tactic Lab; mobile/OCR; Urdu | "Edit a paragraph, watch the score move; prove the fix with measured lift" |
| 4 (Day 27, freeze) | Fix Pack; monitoring; MCP; Copilot; local; validation results; benchmark percentiles; all 21 pages live | "From audit to validated fix to monitoring — with honest numbers" |
| Days 28–30 | Hardening, documentation, final report, slides, rehearsal, buffer | Final demo + recorded backup |

## 7. Risk Register (project-management view)

| Risk | Trigger | Response |
|---|---|---|
| Integration slips | A module misses its week | Mock-data mode keeps UI moving; drop *depth* inside the module (not the module) and log it; use buffer days |
| API access/quota | Keys fail or quota exhausted | Cached answers, simulator fallback, switch provider via registry |
| Local model too heavy | RAM/latency over budget | Lite mode; smaller models; precompute embeddings in batch |
| Fatigue | Bug rate rises, handoffs missed | Enforce rest; shrink scope inside the sprint; pair on risky code |
| Evaluation not ready | Ground truth < target by Day 14 | Increase overnight runs; narrow topics; report smaller-n with wider CIs honestly |
| Demo failure | Live dependency breaks | Recorded demo, cached results, "demo mode" with frozen data |

## 8. Deliverables (v2 additions to the list below)

1. Running platform: 21 pages, Modules 0–24, Power BI reports (4).
2. Validation report: simulator-vs-reality results, calibration/conformal coverage, defect benchmark, ablations.
3. Benchmark report: *State of GEO Readiness* (industry percentiles, Pakistan subset).
4. Fix Pack examples and measured-lift case studies (≥ 3 real pages).
5. MCP server, Chrome extension, ticket integrations (demonstrated).
6. Updated documents: this docs set + final project report + slide deck + 3-minute recorded demo.

## 9. Phase 2 (after freeze — to be planned with the team)
Authentication and roles, secret manager UI, multi-user separation, hosted deployment, security hardening, formal project-management process, and any deferred stretch items (GA4, Roman Urdu improvements).
