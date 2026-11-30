# Project Scope & Dataset — AI-Augmented SEO & GEO Audit Platform (v2.1 Unified)

> **v2 UPDATE (October 2026):** Nothing below has been removed. Modules 11–24, new pages, datasets, validation and a 1-month 24/7 plan are added in **Part 3 (end of this file)** and detailed in `v2_modules_spec.md`, `feature_register.md` and `validation_and_evaluation_plan.md`. Rows in §1.3/§1.4 carry a **→ v2** note where scope changed.

**Group Name:** The Bug Slayers  
**Team Size:** 3 (Muhammad Noman Zafar, Iqra Shahzadi, Humaira Sehar)  
**Duration:** ~30 days, 24/7 in shifts  

## Complete Specification Document

---

## Table of Contents

1. [Project Scope](#1-project-scope)
   - 1.1 [Project Objective](#11-project-objective)
   - 1.2 [Problem Statement](#12-problem-statement)
   - 1.3 [Scope Boundaries — What Is IN Scope](#13-scope-boundaries--what-is-in-scope)
   - 1.4 [Scope Boundaries — What Is OUT of Scope](#14-scope-boundaries--what-is-out-of-scope)
   - 1.5 [Target Users](#15-target-users)
   - 1.6 [Project Deliverables](#16-project-deliverables)
   - 1.7 [Success Criteria & KPIs](#17-success-criteria--kpis)
   - 1.8 [Assumptions & Constraints](#18-assumptions--constraints)
   - 1.9 [Risk Assessment](#19-risk-assessment)
   - 1.10 [Timeline & Milestones](#110-timeline--milestones)
2. [Dataset](#2-dataset)
   - 2.1 [Dataset Philosophy](#21-dataset-philosophy)
   - 2.2 [Data Sources](#22-data-sources)
   - 2.3 [Data Acquisition Pipeline](#23-data-acquisition-pipeline)
   - 2.4 [Raw Data Structures](#24-raw-data-structures)
   - 2.5 [Derived Data Structures](#25-derived-data-structures)
   - 2.6 [Feature Engineering](#26-feature-engineering)
   - 2.7 [Vector Embeddings Dataset](#27-vector-embeddings-dataset)
   - 2.8 [Auto-Labeled Training Dataset](#28-auto-labeled-training-dataset)
   - 2.9 [Query Dataset](#29-query-dataset)
   - 2.10 [Coverage Matrix Dataset](#210-coverage-matrix-dataset)
   - 2.11 [Evidence Dataset](#211-evidence-dataset)
   - 2.12 [Report & Scoring Dataset](#212-report--scoring-dataset)
   - 2.13 [Historical & Tracking Dataset](#213-historical--tracking-dataset)
   - 2.14 [Data Volume Estimates](#214-data-volume-estimates)
   - 2.15 [Data Quality & Validation](#215-data-quality--validation)
   - 2.16 [Data Storage Architecture](#216-data-storage-architecture)
   - 2.17 [Data Lifecycle & Retention](#217-data-lifecycle--retention)
   - 2.18 [Ethical & Legal Considerations](#218-ethical--legal-considerations)

---

## 1. Project Scope

### 1.1 Project Objective

Build a **locally-running, AI-powered web application** that audits any webpage for its visibility across two dimensions:

| Dimension | Description |
|-----------|-------------|
| **Traditional SEO Visibility** | How well the page is optimized for Google Search's crawlers and ranking algorithms (technical health, on-page elements, structured data) |
| **Generative Engine Optimization (GEO) Visibility** | The **Simulated AI Retrieval Readiness** of the page's content under the project's simulated retrieval environment — ChatGPT, Perplexity, Gemini, and Google AI Overviews |

The platform simulates AI retrieval locally using industry-standard algorithms (BM25, dense embeddings, Reciprocal Rank Fusion) and produces a **prioritized, evidence-backed action plan** to improve both SEO and GEO performance.

**Cost Target: $0** — The entire system runs on a local machine with no mandatory cloud API usage.

---

### 1.2 Problem Statement

#### The Shift from SEO to GEO

Between 2024 and 2026, the way users find information on the internet fundamentally changed:

| Era | How Users Search | What Matters |
|-----|-----------------|--------------|
| **SEO Era** (pre-2024) | Type keywords → Click blue links | Keywords, backlinks, PageRank, meta tags |
| **GEO Era** (2024+) | Ask AI → Read synthesized answer with citations | Content chunkability, semantic completeness, retrieval robustness |

AI-powered answer engines use **Retrieval-Augmented Generation (RAG)**:
1. **Retrieve** — Pull relevant text chunks from the web using embedding similarity and keyword matching
2. **Generate** — Synthesize an answer using an LLM grounded in the retrieved chunks
3. **Cite** — Attribute sources by linking back to the original URLs

**The Gap:** No existing tool audits a webpage for GEO readiness. Traditional SEO tools (Ahrefs, SEMrush, Moz, Screaming Frog) measure keyword rankings, backlinks, and on-page elements — but they do not:

- Simulate how AI retrieval systems chunk, embed, and retrieve content
- Measure the *retrieval frequency* and *consistency* of individual content chunks
- Identify content gaps by decomposing topics into sub-questions
- Provide evidence from competitor pages proving what's missing
- Use ML/SHAP to explain *why* certain chunks perform better

This project fills that gap.

---

### 1.3 Scope Boundaries — What Is IN Scope

#### Functional Scope

| Module | Feature | Description |
|--------|---------|-------------|
| **Module 0** | Web Crawling & Indexing | Fetch, parse, chunk, embed, and index webpages from user-provided URLs |
| **Module 1** | Technical SEO, AEO & GEO Readiness Audit | 18+ automated checks (HTTP status, canonical, meta tags, headings, schema.org, images, links) + E-E-A-T signals, author detection, credible citation check + **GEO checks:** AI bot `robots.txt` audit (GPTBot, PerplexityBot, Google-Extended blocked?), **`llms.txt` existence & quality check** (HTTP GET `domain.com/llms.txt`, grade structure and page coverage) + **AEO checks:** **FAQ Schema detection** (`FAQPage`, `HowTo`, `QAPage` JSON-LD markup), **cross-page information consistency** (title ↔ H1 ↔ meta description ↔ Schema.org `name`/`headline` alignment) + **AIO checks:** **internal link quality analysis** (anchor text descriptiveness, link relevance, distribution pattern) |
| **Module 2** | GEO & AEO Retrieval Audit | Stochastic multi-run retrieval simulation using BM25, dense embeddings, and hybrid (RRF) search — measuring retrieval frequency, rank, and consistency per chunk; **BLUF structure scorer** (does each H2 section open with a ≤75-word standalone answer?); **direct answer scoring** (AEO: does the page directly answer each sub-question within the first 2 sentences of the matching section?); **structured answer readiness** (AEO: ratio of lists, tables, and definition patterns formatted for answer-engine extraction) |
| **Module 3** | Content Coverage Audit | Topic decomposition into 10–25 sub-questions with **query intent classification** (informational/navigational/transactional); semantic coverage scoring; gap detection (Type A/B/C/D); **semantic entity coverage** tracking |
| **Module 4** | RAG Evidence Engine | For each content gap, retrieve and present the exact competitor paragraphs that answer the missing sub-question, with faithfulness verification |
| **Module 5** | Recommendation Engine | Combined unified score, prioritized action plan (`Priority = Severity × Importance × Evidence ÷ Effort`), 30-60-90 day roadmap. |
| **Module 6** | Reporting & Tracking | Unified report generation with PDF/JSON/CSV export; before/after comparison for repeat audits; historical score tracking |
| **Module 7** | Free Backlink Insights | Backlink discovery via **CommonCrawl CDX API** (free); domain authenticity classification (`.gov`, `.edu`, Wikipedia, News, Blog, Spam); competitor backlink gap detection |
| **Module 8** | Link Building Opportunities | **Broken link finder** on competitor pages (via httpx HEAD requests); citation opportunity detection (Wikipedia/news pages on the same topic with no external sources); resource page discovery |
| **Module 9** | Content Strategy | **Topic cluster mapping** (pillar → cluster visualization using existing embeddings); **keyword cannibalization detection**; **content refresh recommender** using freshness signals; content calendar suggestions based on gap analysis |
| **Module 10** | Content Authenticity, Trust & AI Readiness | **Author detection** (Schema.org `Person`, byline HTML patterns); **content freshness scoring** (date extraction from HTML); **credible source citation scoring** (count links to `.gov`, `.edu`, peer-reviewed domains); **originality score** (near-duplicate detection using existing embeddings); **expert quote detection** (NLP: `"quote" — Name, Title, Org` pattern); **sourced statistics detection** (number + timeframe + source attribution sentences); **FAQ content pattern detection** (AEO: identify Q&A formatted sections — question-heading → direct-answer paragraph pairs); **entity clarity score** (AIO: NER entities checked for contextual definition within 2 sentences — are key people, orgs, and products properly introduced?); **content scannability score** (SXO: paragraph length distribution, bullet-to-text ratio, clear subheading coverage for user reading engagement) |
| **Module 11** | Competitor Discovery Agent *(v2)* | Auto-discover competitors (search API + LLM answers + Common Crawl neighbours), classify, score (CompScore), confirm user-supplied competitors, promote to reference pages |
| **Module 12** | Site Crawl & Site-Level Health *(v2)* | Crawl ≤ 100 pages; 20-point checklist engine: indexability, robots/sitemap hygiene, HTTPS versions, status codes, redirects, canonicals, click depth, orphans, headings/slugs, images, schema, hreflang; Site Health Score |
| **Module 13** | AI Crawler View *(v2)* | Raw vs JavaScript-rendered HTML parity (content, links, meta, schema) with diff and verdict |
| **Module 14** | AI Visibility Tracker *(v2)* | Prompt Universe Builder; multi-LLM observed tracking (BYOK, official APIs); Share of Model, citation share, position-weighted visibility, citation gap; Mini-Answer Synthesizer (simulated) |
| **Module 15** | Brand Truth *(v2)* | Claim extraction, evidence retrieval, NLI verification, Brand Truth Score, Hallucination Rate |
| **Module 16** | Content Authenticity v2 *(v2)* | AI-likeness signals/band (no raw "% AI" claim), Information Gain, Generic Content Score, entity/knowledge-graph view, expert-interview questions |
| **Module 17** | Optimization Lab *(v2)* | Content Playground (live what-if), GEO Tactic Lab (closed-loop, anti-fabrication), Fix Pack Generator, semantic diff & impact attribution |
| **Module 18** | Experience & Visual Audit *(v2)* | Mobile/UX via Playwright emulation, PageSpeed/CWV via API, image intelligence (OCR, alt consistency), optional vision review |
| **Module 19** | Local SEO & NAP *(v2)* | NAP extraction/consistency, LocalBusiness validation, local keyword placement |
| **Module 20** | Multilingual (Urdu/Roman Urdu) *(v2)* | Language detection, multilingual embeddings, Urdu BM25 normalisation, RTL UI |
| **Module 21** | Monitoring, Automation & Integrations *(v2)* | Scheduler, drift/change-point alerts, Slack/email, GitHub/Jira tickets, role-based outputs, MCP server, Chrome extension |
| **Module 22** | SEO Copilot *(v2)* | RAG chatbot over audit results + official-docs knowledge base, cited, refuses without evidence |
| **Module 23** | Validation, Calibration & Benchmarking *(v2)* | Ground-truth citation set, simulator-vs-reality validation, conformal intervals, defect-injection benchmark, industry benchmark corpus, ablations |
| **Module 24** | Search Console & Analytics Connector *(v2)* | GSC (read-only OAuth), quick-wins finder, baseline snapshots, optional GA4 |
| **Dashboard** | React UI + Power BI Analytics (11 pages) | React SPA for interactive audit workflow (input, crawl status, real-time progress) + Power BI dashboards for analytics visualization (coverage heatmaps, retrieval charts, competitive comparison, reporting) + **AI citation spot-check guide** **→ v2: 21 pages (Pages 12–21 added) + Power BI reports for executive overview, competitor benchmark, visibility trend, site health.** |
| **Evaluation** | Experiment Framework | Compare BM25 vs. Dense vs. Hybrid; ablation studies; parameter sensitivity analysis; reproducible experiment tracking |
| **ML Scoring** | LightGBM + SHAP | Predict chunk retrievability using 20+ features; explain predictions with SHAP feature importance |

#### Non-Functional Scope

| Attribute | Requirement |
|-----------|-------------|
| **Deployment** | Runs locally on a single machine (laptop/desktop) |
| **OS Support** | Windows 10/11, macOS, Linux |
| **Performance** | Full audit completes in < 45 seconds (3 pages, uncached) **→ v2: applies to the core pipeline; site crawl, observed-visibility runs and the full v2 audit are asynchronous jobs with progressive results (see architecture §9.6).** |
| **Memory** | ≤ 500 MB total RAM usage (including Python runtime, embedding model, ChromaDB, FastAPI, and Streamlit) (with models loaded) **→ v2: the 500 MB figure applies to the core configuration only; full v2 (reranker, multilingual model, OCR/vision, local LLM) plans for 8–16 GB RAM with lite mode; real numbers measured in task F-02.** |
| **Startup** | Server starts in < 1 second (models lazy-loaded) |
| **Offline** | Core functionality works entirely offline (LLM features degrade gracefully) |
| **Data Privacy** | No data leaves the user's machine unless they explicitly use a cloud LLM |
| **Scalability** | Handles audits of up to 10 reference pages per run **→ v2: up to 10 explicit references + up to 25 auto-discovered candidates; site crawl up to 100 pages; benchmark corpus 300–500 sites via batch jobs.** |
| **Caching** | Repeated audits of same URLs skip crawl/embed stages |
| **API** | Full REST API (FastAPI) — frontend and backend decoupled |

---

### 1.3.1 Formal System Boundary

The system accepts one target webpage URL, an optional topic, and up to 10 user-provided reference/competitor URLs. It crawls and analyzes the provided webpages, extracts and chunks their textual content, generates embeddings, simulates information retrieval using BM25, dense retrieval and hybrid RRF, evaluates semantic content coverage, retrieves supporting evidence, and generates recommendations and reports.

The system **does not** access proprietary ranking or retrieval signals from Google, ChatGPT, Gemini, Perplexity, or other commercial AI systems. Therefore, its GEO metrics represent local retrieval-simulation measurements, not actual AI-engine citation or ranking measurements.

### 1.4 Scope Boundaries — What Is OUT of Scope

| Excluded Feature | Reason |
|-----------------|--------|
| **Actual search engine ranking predictions** | We measure *retrieval readiness*, not Google/ChatGPT rankings. We do not access or simulate proprietary ranking algorithms. |
| **Real-time paid backlink data** | Ahrefs, Moz, and Semrush APIs are paid ($49–$99/mo). Free CommonCrawl-based backlink discovery IS in scope (Module 7). |
| **Domain Authority (DA/DR) scores** | These are proprietary metrics from Moz/Ahrefs — paid APIs only. Free alternative: domain authenticity classification by TLD type (`.gov`, `.edu`, Wikipedia) IS in scope. |
| **SERP tracking** | Tracking actual search engine result pages requires scraping or paid APIs. **→ v2: still no scraping of search-result pages; partial coverage through search-API sampling (M11), observed LLM answers (M14) and Search Console for owned sites (M24).** |
| **Multi-language support** | Initial release supports English content only. Embedding model (BGE-small-en) is English-specific. **→ v2: IN SCOPE as Module 20 (Urdu, English; Roman Urdu experimental).** |
| **User authentication / multi-tenancy** | Local tool — single-user access only. **→ v2: deferred to Phase 2 after feature freeze; architecture hooks prepared (architecture §9.7).** |
| **Cloud deployment** | No cloud hosting (AWS/GCP/Azure) setup included. |
| **Social media analysis** | No Twitter/LinkedIn/Facebook visibility auditing. |
| **Paid keyword research** | No integration with Google Keyword Planner, SEMrush, or Ahrefs APIs. |
| **Automated AI citation share monitoring** | Requires paid AI share-of-voice tracking tools (Profound, Aiera, Otterly — $99–$299/mo). Free alternative: **manual AI citation spot-check guide** IS in scope (Methodology page). **→ v2: IN SCOPE as Module 14 using bring-your-own-key official APIs (no paid monitoring tools, no UI scraping); manual spot-check guide retained.** |
| **Real-time monitoring / scheduling** | No automated recurring audits or alerting system. **→ v2: IN SCOPE as Module 21 (scheduled re-audits, drift alerts).** |
| **Content generation / rewriting** | The system *recommends* changes but does not write the content for the user. **→ v2: IN SCOPE as Module 17 with an anti-fabrication rule (placeholders instead of invented facts) and measured-lift verification.** |
| **Mobile rendering audit** | No mobile-specific rendering checks (would require headless browser instrumentation). **→ v2: IN SCOPE as Module 18 via Playwright emulation.** |
| **Page speed / Core Web Vitals** | No Lighthouse or performance auditing (separate concern). **→ v2: IN SCOPE as Module 18 via the PageSpeed Insights API (field data first) with a local fallback probe.** |
| **Outreach campaign management** | Sending emails and tracking link acquisition campaigns is out of scope. Link *opportunities* are identified (Module 8); outreach is manual. |

---

### 1.5 Target Users

| User Persona | Use Case | Key Value |
|-------------|----------|-----------|
| **Content Marketer** | Audit blog posts and landing pages before/after optimization | Evidence-backed content gaps with competitor examples |
| **SEO Professional** | Adapt existing SEO workflows to include GEO readiness | Quantified GEO retrieval scores and chunk-level analysis |
| **Website Owner** | Diagnose declining traffic from AI search | Identify why AI engines skip their content |
| **Digital Agency** | Offer GEO auditing as a new service to clients | Exportable PDF/JSON/CSV reports for client delivery |
| **Academic Researcher** | Study AI information retrieval and content optimization | Reproducible experiments with controlled variables |
| **Student / Learner** | Learn about RAG, embeddings, BM25, and NLP in practice | Interactive dashboard showing every step of the pipeline |

---

### 1.6 Project Deliverables

| # | Deliverable | Format | Description |
|---|-----------|--------|-------------|
| 1 | **Working Application** | Python package | Fully functional locally-running audit platform |
| 2 | **REST API** | FastAPI | Complete API with OpenAPI/Swagger documentation |
| 3 | **Interactive Dashboard** | Streamlit | 11-page UI for running audits, GEO readiness, backlink insights, and viewing results |
| 4 | **Technical Documentation** | Markdown | Architecture, methodology, user guide, API reference |
| 5 | **Project Report** | PDF/Markdown | Academic-style write-up covering problem, methodology, results, evaluation |
| 6 | **Evaluation Results** | JSON + Charts | Reproducible experiments comparing retrieval methods and parameters |
| 7 | **Export Templates** | PDF/JSON/CSV | Formatted audit reports for external use |
| 8 | **Source Code** | Git Repository | Clean, documented, tested Python codebase |
| 9 | **Test Suite** | pytest | Unit and integration tests for all core engines |
| 10 | **Methodology Transparency Page** | Streamlit page | In-app documentation of every score and algorithm used |

---

### 1.7 Success Criteria & KPIs

| Criterion | Target | Measurement Method |
|-----------|--------|-------------------|
| **Audit Completion** | ≥ 95% of valid URLs audited without error | Track success/failure rate across test URLs |
| **Retrieval Differentiation** | Hybrid (RRF) outperforms BM25-only and Dense-only in ≥ 60% of tested queries | Controlled experiment with MRR/NDCG metrics |
| **Coverage Detection Accuracy** | ≥ 80% of detected gaps are genuine (A gap is genuine if ≥2 independent human evaluators agree that the target page insufficiently answers the sub-question) | Manual review of 50+ detected gaps |
| **Evidence Relevance** | ≥ 75% of retrieved evidence passages are faithful to the gap | Faithfulness score ≥ 0.65 (measured via semantic similarity to the sub-question) |
| **Pipeline Speed** | ≤ 45 seconds for 1 target + 3 reference pages on the project's reference hardware, excluding Playwright startup and initial model download | Benchmark timing across 10 test runs |
| **ML Model Utility** | Trained LightGBM model outperforms baseline scoring by ≥ 10% | AUC-ROC comparison on held-out test set |
| **Report Usability** | Action plan contains ≥ 5 actionable recommendations per audit | Count recommendations across test audits |
| **Export Functionality** | PDF/JSON/CSV exports generate without error | Automated test of export for each format |

---

### 1.8 Assumptions & Constraints

#### Assumptions

| # | Assumption |
|---|-----------|
| 1 | The user has Python 3.11+ installed on their machine |
| 2 | Target and competitor webpages are publicly accessible (no login walls) |
| 3 | Webpages contain primarily English-language textual content |
| 4 | The user has ≥ 4 GB of available RAM |
| 5 | The user has ≥ 2 GB of available disk space (for models and data) |
| 6 | An internet connection is available during crawling (offline mode uses cached data) |
| 7 | Websites respect standard robots.txt conventions |
| 8 | The BGE-small-en-v1.5 embedding model is a reasonable approximation of production AI retrieval systems |

#### Constraints

| # | Constraint | Impact |
|---|-----------|--------|
| 1 | **$0 budget** | No paid APIs, no cloud services, no commercial libraries |
| 2 | **Local execution** | Single-machine performance limits (CPU-bound embedding, SQLite single-writer) |
| 3 | **Team of 3, 2 months** | Feature prioritization required; no time for extensive UI polish |
| 4 | **English only** | BGE-small-en is English-specific; multilingual support deferred |
| 5 | **No access to real AI engine internals** | We simulate retrieval; we cannot observe ChatGPT/Perplexity's actual pipelines |
| 6 | **SQLite limitation** | Single-writer; no concurrent write operations |

---

### 1.9 Risk Assessment

| Risk | Probability | Impact | Mitigation |
|------|------------|--------|-----------|
| **Embedding model too slow on CPU** | Medium | High | Use BGE-small (fastest variant); batch processing; content-hash caching |
| **Target website blocks crawling** | Medium | Medium | Respect robots.txt; configurable User-Agent; graceful error handling with clear messaging |
| **JavaScript-heavy pages fail extraction** | Medium | Medium | Playwright fallback for JS rendering; Trafilatura as primary extractor |
| **LightGBM model overfits** | Low | Medium | Train/test split validation; minimum 100 labeled samples required; baseline always available |
| **Inconsistent retrieval results** | Low | High | Stochastic simulation (N runs) measures consistency explicitly; noise injection is configurable |
| **Large pages crash memory** | Low | Medium | Chunk size limits; maximum page count per audit (10); lazy model loading |
| **No LLM available for topic decomposition** | High | Low | Deterministic template fallback always works without any LLM |
| **ChromaDB corruption** | Low | High | Per-audit collections; audit isolation; rebuild from SQLite metadata |

---

### 1.10 Timeline & Milestones

| Phase | Duration | Milestone | Deliverables |
|-------|----------|-----------|-------------|
| **Phase 1: Foundation** | Weeks 1–2 | Core pipeline end-to-end (CLI) | Crawler, Chunker, Embedder, basic retrieval |
| **Phase 2: Audit Engines** | Weeks 3–4 | Retrieval + Coverage audits functional | BM25, Dense, Hybrid retrieval; topic decomposition; coverage matrix |
| **Phase 3: Intelligence** | Weeks 5–6 | ML scoring, evidence, recommendations | LightGBM, SHAP, RAG evidence, recommendation engine |
| **Phase 4: Dashboard** | Weeks 7–8 | Full Streamlit dashboard + reports | 11-page UI, PDF/JSON/CSV export, before/after tracking |
| **Phase 5: Evaluation** | Week 8 | Experiment results + project report | Controlled experiments, academic write-up, final testing |

**Team Structure & Responsibilities:**

| Person | Role | Core Modules | Phase 11 Extension |
|--------|------|-------------|--------------------|
| **Muhammad Noman Zafar — Project Lead, AI/ML Architect** | Conceived the project idea, authored all specification documents, designed the system architecture, and leads implementation of the core AI/ML pipeline — the technical heart of the platform. | Module 2 (Retrieval Engine: BM25, Dense, Hybrid RRF, Stochastic Simulation), ML Scorer (LightGBM + SHAP), Module 3 (Coverage Analysis + Topic Decomposition), Module 4 (RAG Evidence Engine), Evaluation Framework (all 7 experiments) | BLUF Structure Scorer (Module 2 extension), Expert Quote Detection, Sourced Statistics Detection (Module 10 NLP features), Competitive Comparison Dashboard Page |
| **Member 2 — Data Engineering & Infrastructure** | Builds the data ingestion pipeline, crawling infrastructure, and backend API layer under Noman's architectural guidance. | Module 0 (Web Crawler, Chunker, Embedder), Module 1 (Technical SEO & GEO Readiness Audit), FastAPI Backend (API routes, job manager, middleware), Database Layer (SQLite + ChromaDB setup) | Module 7 (Free Backlink Insights via CommonCrawl CDX), GEO Readiness Checks (AI bot robots.txt audit, llms.txt checker), Demo Mode Script |
| **Member 3 — Frontend & Reporting** | Builds the Streamlit dashboard, reporting pipeline, and content strategy features under Noman's design direction. | Modules 5–6 (Recommendation Engine, Unified Report, PDF/JSON/CSV Export), Streamlit Dashboard (all 11 pages), UI Components (charts, heatmaps, evidence cards) | Module 8 (Link Building Opportunities), Module 9 (Content Strategy), AI Citation Spot-Check Guide, Score Tooltips, Audit Summary Block |

> **Note:** Muhammad Noman Zafar independently conceived the project concept, conducted all preliminary research, authored the complete specification suite (architecture, methodology, scope, research notes), and designed the 10-module system architecture before onboarding Member 2 and Member 3. All technical decisions, algorithm choices (RRF, stochastic simulation, SHAP explanations), and the GEO auditing methodology are Noman's original contributions.

---

---


### 1.11 Scope Prioritization (1 Month / 3 People)

To ensure successful delivery within the 1-month timeframe, features are prioritized:

**Must Have (MVP):**
- Crawler & Content extraction
- Chunking & Embeddings
- BM25, Dense retrieval, Hybrid retrieval
- Coverage matrix & Evidence retrieval
- Technical SEO audit
- Basic recommendations
- React dashboard (core pages) + Power BI analytics dashboards

**Should Have:**
- Historical comparison
- PDF/CSV/JSON exports
- FastAPI
- Experiment framework
- AEO: FAQ Schema detection & FAQ content pattern detection
- AEO: Direct answer scoring & structured answer readiness
- AIO: Cross-page information consistency check

**Advanced / If Time Allows:**
- LightGBM & SHAP
- Human validation framework
- Stochastic simulation
- Ablation studies & Parameter sensitivity analysis
- AIO: Entity clarity score (NER + contextual definition check)
- SXO: Content scannability score (paragraph brevity, bullet ratio)
- AIO: Internal link quality analysis (anchor text, link relevance)
- AEO: llms.txt quality grading (beyond existence check)

---


## 2. Dataset

### 2.1 Dataset Philosophy

> The platform does not depend on a fixed external benchmark dataset for its primary audit operation. Audit data is dynamically generated from user-provided webpages. However, the system accumulates derived datasets for retrieval analysis, historical tracking, ML training, and evaluation. The system functions as a **data pipeline** — it crawls, parses, chunks, embeds, retrieves, scores, and reports on live web content. Every piece of data has a clear provenance chain:

```
User Input (URL) → Crawled HTML → Extracted Text → Content Chunks → Embeddings → 
Retrieval Results → Coverage Scores → Evidence Passages → Recommendations → Report
```

This is a key differentiator: the "dataset" is created fresh for each audit, ensuring results are always current and specific to the user's actual content.

---

### 2.2 Data Sources

| # | Data Source | Type | Acquisition Method | Format | Cost |
|---|-----------|------|-------------------|--------|------|
| 1 | **Target webpage** | External/Live | HTTP GET via `httpx` (async) | HTML | Free |
| 2 | **Competitor webpages** (1–10 URLs) | External/Live | HTTP GET via `httpx` (async) | HTML | Free |
| 3 | **robots.txt** | External/Live | HTTP GET (per domain) | Plain text | Free |
| 4 | **Schema.org / JSON-LD** | Embedded in HTML | Parsed from `<script type="application/ld+json">` tags | JSON | Free |
| 5 | **BGE-small-en-v1.5 model weights** | Pre-trained model | Downloaded once via `sentence-transformers` | PyTorch weights | Free |
| 6 | **spaCy en_core_web_sm model** | Pre-trained model | Downloaded once via `spacy download` | spaCy model | Free |
| 7 | **User configuration** | User input | Entered via Streamlit form or API request | JSON | Free |
| 8 | **LLM responses** (optional) | Generated | Ollama (local) or OpenAI API | Plain text | Free/Paid |

**Important:** Sources 1–4 are obtained ethically — the system checks `robots.txt`, uses a descriptive User-Agent, and enforces crawl delays.

---

### 2.3 Data Acquisition Pipeline

```
┌─────────────────────────────────────────────────────────────────────┐
│                     DATA ACQUISITION PIPELINE                       │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  Step 1: URL VALIDATION                                             │
│  ┌──────────────────────────────────────┐                          │
│  │ • Validate URL format (scheme + host)│                          │
│  │ • SSRF protection (block localhost,  │                          │
│  │   private IPs, internal networks)    │                          │
│  │ • Enforce allowed schemes (http/s)   │                          │
│  │ • Max URL length: 2048 chars         │                          │
│  └──────────────────┬───────────────────┘                          │
│                     ↓                                               │
│  Step 2: ROBOTS.TXT CHECK                                           │
│  ┌──────────────────────────────────────┐                          │
│  │ • Fetch /robots.txt for the domain   │                          │
│  │ • Parse allow/disallow directives    │                          │
│  │ • If disallowed → skip with warning  │                          │
│  │ • Extract crawl-delay if specified   │                          │
│  └──────────────────┬───────────────────┘                          │
│                     ↓                                               │
│  Step 3: CACHE CHECK                                                │
│  ┌──────────────────────────────────────┐                          │
│  │ • Compute URL hash                   │                          │
│  │ • Check SQLite cache for existing    │                          │
│  │   crawl within TTL (default: 24h)    │                          │
│  │ • If cached + fresh → return cached  │                          │
│  └──────────────────┬───────────────────┘                          │
│                     ↓                                               │
│  Step 4: HTTP FETCH                                                 │
│  ┌──────────────────────────────────────┐                          │
│  │ • Primary: httpx.AsyncClient         │                          │
│  │ • Timeout: 30 seconds               │                          │
│  │ • Retry: 3× with exponential backoff│                          │
│  │ • Concurrency: 3 parallel requests  │                          │
│  │ • Crawl delay: configurable per     │                          │
│  │   domain (default: 1s)              │                          │
│  │ • Fallback: Playwright (if JS needed)│                          │
│  └──────────────────┬───────────────────┘                          │
│                     ↓                                               │
│  Step 5: CONTENT EXTRACTION                                         │
│  ┌──────────────────────────────────────┐                          │
│  │ • Primary: Trafilatura               │                          │
│  │ • Fallback: BeautifulSoup4           │                          │
│  │ • Extracts: article body, title,     │                          │
│  │   headings (H1–H6), meta tags,      │                          │
│  │   Schema.org JSON-LD, images,        │                          │
│  │   internal/external links            │                          │
│  │ • Strips: navigation, footer, ads,   │                          │
│  │   sidebars, script/style tags        │                          │
│  └──────────────────┬───────────────────┘                          │
│                     ↓                                               │
│  Step 6: CHUNKING                                                   │
│  ┌──────────────────────────────────────┐                          │
│  │ • Split by H1/H2/H3 heading sections│                          │
│  │ • Sub-split with RecursiveCharacter  │                          │
│  │   TextSplitter (max 300 words,       │                          │
│  │   50-word overlap)                   │                          │
│  │ • Validate: ≥ 20 words, not          │                          │
│  │   boilerplate                        │                          │
│  │ • Extract 15+ features per chunk     │                          │
│  └──────────────────┬───────────────────┘                          │
│                     ↓                                               │
│  Step 7: EMBEDDING                                                  │
│  ┌──────────────────────────────────────┐                          │
│  │ • Model: BGE-small-en-v1.5           │                          │
│  │ • Output: 384-dimensional vectors    │                          │
│  │ • Batch size: 32 chunks              │                          │
│  │ • L2-normalized for cosine similarity│                          │
│  │ • Content hash caching (SHA256)      │                          │
│  └──────────────────┬───────────────────┘                          │
│                     ↓                                               │
│  Step 8: STORAGE                                                    │
│  ┌──────────────────────────────────────┐                          │
│  │ • ChromaDB: vectors + metadata       │                          │
│  │ • SQLite: structured metadata        │                          │
│  │ • File cache: raw HTML snapshots     │                          │
│  └──────────────────────────────────────┘                          │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

### 2.4 Raw Data Structures

#### 2.4.1 Crawled Page Data (`PageData`)

This is the raw data extracted from each webpage:

| Field | Type | Description | Example |
|-------|------|-------------|---------|
| `url` | string | Original URL | `https://example.com/blog/seo-guide` |
| `final_url` | string | URL after redirects | `https://www.example.com/blog/seo-guide` |
| `status_code` | integer | HTTP response code | `200` |
| `content_type` | string | MIME type | `text/html; charset=utf-8` |
| `html_raw` | string | Full raw HTML source | `<html>...` (typically 20–200 KB) |
| `title` | string | `<title>` tag content | `Complete SEO Guide 2026` |
| `meta_description` | string | `<meta name="description">` | `Learn everything about...` |
| `meta_robots` | string | `<meta name="robots">` | `index, follow` |
| `canonical_url` | string / null | `<link rel="canonical">` | `https://example.com/blog/seo-guide` |
| `h1_tags` | list[string] | All `<h1>` text content | `["Complete SEO Guide 2026"]` |
| `h2_tags` | list[string] | All `<h2>` text content | `["What is SEO?", "On-Page SEO", ...]` |
| `h3_tags` | list[string] | All `<h3>` text content | `["Title Tags", "Meta Descriptions", ...]` |
| `clean_text` | string | Extracted article body text | `SEO stands for Search Engine...` |
| `word_count` | integer | Word count of clean text | `2,847` |
| `images` | list[dict] | Image sources and alt text | `[{"src": "...", "alt": "..."}]` |
| `internal_links` | list[string] | Internal link URLs | `["/about", "/blog/another-post"]` |
| `external_links` | list[string] | External link URLs | `["https://google.com/..."]` |
| `schema_org` | list[dict] | JSON-LD structured data | `[{"@type": "Article", ...}]` |
| `has_https` | boolean | Uses HTTPS | `true` |
| `response_time_ms` | integer | Server response time | `342` |
| `content_hash` | string | SHA256 of clean_text | `a1b2c3d4e5f6...` |
| `crawled_at` | datetime | Timestamp of crawl | `2026-09-24T13:00:00Z` |
| `is_target` | boolean | Target page (vs. reference) | `true` |

#### 2.4.2 HTML Metadata (Technical SEO Data)

Extracted from the raw HTML for Module 1:

| Check | Field(s) Examined | Data Type | Pass/Fail Logic |
|-------|------------------|-----------|----------------|
| HTTP Status | `status_code` | int | Pass if 200 |
| HTTPS | `has_https` | bool | Pass if true |
| Indexability | `meta_robots` | string | Fail if "noindex" present |
| Canonical | `canonical_url` | string | Fail if missing or mismatched |
| Title Tag | `title` | string | Fail if empty or > 60 chars or < 10 chars |
| Meta Description | `meta_description` | string | Fail if empty or > 160 chars or < 50 chars |
| H1 Count | `h1_tags` | list | Fail if count ≠ 1 |
| Heading Hierarchy | `h2_tags`, `h3_tags` | list | Warn if H3 without H2 parent |
| Schema.org | `schema_org` | list | Warn if empty |
| Image Alt Text | `images[*].alt` | string | Warn for each image missing alt |
| Internal Links | `internal_links` | list | Warn if 0 internal links |
| External Links | `external_links` | list | Info only |
| FAQ Schema Markup | `schema_org` (type check) | list | Warn if no `FAQPage`, `HowTo`, or `QAPage` markup present |
| Cross-page Consistency | `title`, `h1_tags[0]`, `meta_description`, `schema_org.name` | string | Warn if title ≠ H1, or Schema.org `name`/`headline` contradicts title/H1 |
| Internal Link Quality | `internal_links`, anchor text | list | Warn if anchor text is generic ("click here", "read more") or links cluster to same target |
| llms.txt Quality | `llms.txt` content (HTTP GET) | text | Warn if exists but poorly structured (missing page list, missing descriptions, no clear hierarchy) |
| FAQ Content Patterns | `clean_text` (heading + paragraph analysis) | text | Warn if topic is question-oriented but page lacks Q&A formatted sections |
| Entity Clarity | NER entities in `clean_text` | text | Warn if key entities (people, orgs, products) lack contextual definition within 2 sentences of first mention |

---

### 2.5 Derived Data Structures

#### 2.5.1 Content Chunk (`ContentChunk`)

Each page is split into content chunks — the atomic unit of analysis throughout the system:

| Field | Type | Description | Example |
|-------|------|-------------|---------|
| `chunk_id` | UUID | Unique identifier | `550e8400-e29b-41d4-a716-446655440000` |
| `page_id` | UUID (FK) | Parent page reference | `...` |
| `text` | string | Chunk text content | `SEO stands for Search Engine Optimization. It is the practice of...` |
| `heading_text` | string | Parent heading text | `What is SEO?` |
| `heading_depth` | integer | Heading level (H1=1, H2=2, H3=3) | `2` |
| `heading_path` | string | Full heading ancestry | `Complete SEO Guide > What is SEO?` |
| `word_count` | integer | Word count | `127` |
| `sentence_count` | integer | Sentence count | `6` |
| `char_count` | integer | Character count | `743` |
| `position_ratio` | float | Position in document (0.0–1.0) | `0.15` |
| `has_list` | boolean | Contains bullet/numbered list | `false` |
| `has_table` | boolean | Contains table data | `false` |
| `has_code` | boolean | Contains code block | `false` |
| `has_question` | boolean | Contains question sentence | `true` |
| `keyword_density` | float | Topic keyword frequency | `0.042` |
| `avg_sentence_length` | float | Average words per sentence | `21.2` |
| `readability_score` | float | Flesch-Kincaid score | `52.3` |
| `unique_word_ratio` | float | Vocabulary diversity | `0.73` |
| `link_density` | float | Ratio of link text to total | `0.05` |
| `content_hash` | string | SHA256 of text | `f7a8b9c0...` |
| `chroma_id` | string | ChromaDB document ID | `chunk_550e8400...` |
| `source_url` | string | URL of the source page | `https://example.com/...` |
| `is_target` | boolean | Belongs to target page | `true` |

**Typical volume:** 20–80 chunks per page. For an audit with 1 target + 3 competitors = ~100–320 chunks total.

---

### 2.6 Feature Engineering

#### 2.6.1 Chunk-Level Features (20+ per chunk)

These features are extracted during the chunking phase and used by the ML scorer:

| # | Feature | Type | Range | Description | Why It Matters |
|---|---------|------|-------|-------------|---------------|
| 1 | `word_count` | int | 20–500 | Number of words in chunk | Chunk length is included to evaluate whether chunk size is associated with retrieval performance (~100–200 words) |
| 2 | `sentence_count` | int | 1–25 | Number of sentences | More sentences = more information density |
| 3 | `char_count` | int | 100–3000 | Character count | Raw size indicator |
| 4 | `heading_depth` | int | 0–6 | Heading level (0 = no heading) | Shallower headings signal more important content |
| 5 | `position_ratio` | float | 0.0–1.0 | Position in document | Position is included as an experimental feature to test whether document position correlates with retrieval performance |
| 6 | `has_list` | bool | 0/1 | Contains bulleted/numbered list | Lists are included as a feature to test their relationship with retrieval performance |
| 7 | `has_table` | bool | 0/1 | Contains table data | Tables provide structured, dense information |
| 8 | `has_code` | bool | 0/1 | Contains code block | Code blocks indicate technical depth |
| 9 | `has_question` | bool | 0/1 | Contains question sentence | Q&A format aligns with user queries |
| 10 | `keyword_density` | float | 0.0–1.0 | Topic keyword frequency | Higher density = more topically focused |
| 11 | `avg_sentence_length` | float | 5–50 | Average words per sentence | Shorter sentences are easier to retrieve |
| 12 | `readability_score` | float | 0–100 | Flesch-Kincaid readability | More readable = more retrievable |
| 13 | `unique_word_ratio` | float | 0.0–1.0 | Vocabulary diversity | Higher diversity = richer content |
| 14 | `link_density` | float | 0.0–1.0 | Ratio of link text to total | High link density = possible navigation, not content |
| 15 | `heading_relevance` | float | 0.0–1.0 | Cosine similarity of heading to topic | Relevant headings boost retrieval |
| 16 | `has_faq_pattern` | bool | 0/1 | Contains question-heading → answer-paragraph pattern | FAQ-formatted content aligns with answer engines (AEO) |
| 17 | `direct_answer_score` | float | 0.0–1.0 | First sentence directly answers the section's heading question | Direct answers are more retrievable by AI engines (AEO) |
| 18 | `entity_clarity` | float | 0.0–1.0 | Ratio of NER entities with contextual definitions within 2 sentences | Well-defined entities improve AI comprehension (AIO) |
| 19 | `scannability_score` | float | 0.0–1.0 | Composite: paragraph brevity + bullet ratio + subheading density | Scannable content is more easily chunked by AI (SXO) |
| 20 | `structured_answer_density` | float | 0.0–1.0 | Ratio of structured elements (lists, tables, definitions) to total content | Structured content is preferred by answer engines (AEO) |

#### 2.6.2 Retrieval-Derived Features (added after retrieval simulation)

| # | Feature | Type | Range | Description |
|---|---------|------|-------|-------------|
| 21 | `bm25_score` | float | 0.0–∞ | BM25 retrieval score |
| 22 | `dense_similarity` | float | 0.0–1.0 | Cosine similarity to query embedding |
| 23 | `hybrid_rrf_score` | float | 0.0–1.0 | Reciprocal Rank Fusion score |
| 24 | `retrieval_frequency` | float | 0.0–1.0 | Fraction of simulation runs where retrieved |
| 25 | `avg_rank` | float | 1.0–K | Mean rank across runs |
| 26 | `rank_consistency` | float | 0.0–∞ | Standard deviation of ranks (lower = more consistent) |\r
| 27 | `jev_colbert_maxsim` | float | 0.0–1.0 | ColBERT MaxSim token-level answer alignment (JEV mode only; see `methodology.md` §1.3D Pillar 2) |\r
| 28 | `jev_context_drift` | float | 0.0–1.0 | Cosine similarity between raw chunk and heading-fused JEV vector — measures heading–body coherence (JEV mode only) |\r
\r
---

### 2.7 Vector Embeddings Dataset

#### 2.7.1 Chunk Embeddings

| Property | Value |
|----------|-------|
| **Model** | BAAI/bge-small-en-v1.5 |
| **Dimensions** | 384 |
| **Normalization** | L2-normalized |
| **Similarity Metric** | Cosine (via dot product on normalized vectors) |
| **Storage** | ChromaDB (persistent, on-disk) |
| **Collection Naming** | `audit_{job_id}_chunks` |
| **Typical Size** | 100–320 embeddings per audit |
| **Metadata Per Embedding** | `page_id`, `url`, `heading`, `position`, `word_count` |

#### 2.7.2 Query Embeddings

| Property | Value |
|----------|-------|
| **Model** | Same as chunk embeddings (BAAI/bge-small-en-v1.5) |
| **Dimensions** | 384 |
| **Storage** | ChromaDB collection `audit_{job_id}_questions` |
| **Typical Size** | 10–25 sub-question embeddings per audit |
| **Metadata Per Embedding** | `category`, `source` (LLM/template) |

#### 2.7.3 Embedding Cache

| Property | Value |
|----------|-------|
| **Key** | SHA256 hash of text content |
| **Value** | 384-dim float vector |
| **TTL** | Permanent (content-addressed, immutable) |
| **Storage** | ChromaDB + optional in-memory LRU |
| **Purpose** | Avoid re-embedding unchanged content |

---

### 2.8 Auto-Labeled Training Dataset

The system auto-generates training data for the LightGBM model. **No manual annotation is required.**

#### How Auto-Labeling Works

```
┌────────────────────────────────────────────────────────────────┐
│                   AUTO-LABELING PIPELINE                        │
│                                                                │
│  1. Run stochastic retrieval simulation (N = 10 runs)          │
│  2. For each (query, chunk) pair:                              │
│     - If chunk appears in top-K in ≥ 7/10 runs → label = 1    │
│       (positively retrieved by the simulated retrieval pipeline)       │
│     - If chunk never appears in top-K → label = 0             │
│       (not retrieved by the simulated retrieval pipeline)             │
│     - If chunk appears in 1–6/10 runs → label excluded        │
│       (ambiguous — not useful for training)                   │
│  3. Training sample = (features, label)                        │
│                                                                │
│  Minimum requirement: 100 labeled samples before training      │
│  Accumulated across multiple audits                            │
└────────────────────────────────────────────────────────────────┘
```

#### Training Dataset Schema

| Field | Type | Description |
|-------|------|-------------|
| `query` | string | The search query used |
| `chunk_id` | UUID | Reference to the content chunk |
| `word_count` | int | Feature |
| `sentence_count` | int | Feature |
| `heading_depth` | int | Feature |
| `position_ratio` | float | Feature |
| `has_list` | bool | Feature |
| `has_table` | bool | Feature |
| `has_code` | bool | Feature |
| `has_question` | bool | Feature |
| `keyword_density` | float | Feature |
| `avg_sentence_length` | float | Feature |
| `readability_score` | float | Feature |
| `unique_word_ratio` | float | Feature |
| `link_density` | float | Feature |
| `heading_relevance` | float | Feature |
| `has_faq_pattern` | bool | Feature (AEO) |
| `direct_answer_score` | float | Feature (AEO) |
| `entity_clarity` | float | Feature (AIO) |
| `scannability_score` | float | Feature (SXO) |
| `structured_answer_density` | float | Feature (AEO) |
| `bm25_score` | float | Feature |
| `dense_similarity` | float | Feature |
| `label` | int (0/1) | Auto-generated label |
| `confidence` | float | Labeling confidence (frequency ratio) |
| `audit_id` | UUID | Source audit |
| `labeled_at` | datetime | Timestamp |

---

### 2.9 Query Dataset

Queries are used to simulate AI retrieval. They come from two sources:

#### 2.9.1 Deterministic Template Queries

Always available, no LLM needed:

| Template Pattern | Example (topic = "cloud pricing") |
|-----------------|-----------------------------------|
| `What is {topic}?` | What is cloud pricing? |
| `How does {topic} work?` | How does cloud pricing work? |
| `What are the benefits of {topic}?` | What are the benefits of cloud pricing? |
| `What are the limitations or risks of {topic}?` | What are the limitations or risks of cloud pricing? |
| `How to implement or use {topic}?` | How to implement or use cloud pricing? |
| `What are examples of {topic}?` | What are examples of cloud pricing? |
| `How does {topic} compare to alternatives?` | How does cloud pricing compare to alternatives? |
| `What does {topic} cost?` | What does cloud pricing cost? |
| `Who uses {topic} and why?` | Who uses cloud pricing and why? |
| `What are best practices for {topic}?` | What are best practices for cloud pricing? |
| `What tools or resources exist for {topic}?` | What tools or resources exist for cloud pricing? |
| `What is the future of {topic}?` | What is the future of cloud pricing? |

These templates are enhanced with topic-specific noun phrases extracted via spaCy NLP.

#### 2.9.2 LLM-Generated Queries (Optional)

When an LLM (Ollama local or cloud API) is available, the system generates more nuanced, topic-specific sub-questions. These are:
- Deduplicated semantically (no near-duplicates)
- Validated for quality (minimum length, relevance)
- Merged with template queries for broader coverage

**Typical count:** 10–25 queries per audit.

---

#### 2.9.3 Retrieval Experiment Configuration

To ensure reproducibility, the retrieval simulation is defined by the following configuration:
- **Simulation runs:** 10
- **Top-K retrieved:** 5
- **Random seed:** Configurable (default 42)
- **BM25 parameters:** k1=1.5, b=0.75
- **Dense retrieval:** Cosine similarity
- **Hybrid retrieval:** Reciprocal Rank Fusion (RRF)
- **RRF k:** 60

#### 2.9.4 Stochastic Simulation Definition

The retrieval process introduces randomness to measure the robustness of content chunks. A chunk's retrieval performance is stochastic because across the $N$ simulation runs:
- Small Gaussian noise ($\mu=0, \sigma=0.01$) is injected into the query embedding.
- A random 85% subsample of the total chunk pool is available in each run.
This simulates the variability of real AI engines where index updates and semantic variations cause ranking fluctuations.

### 2.10 Coverage Matrix Dataset

The coverage matrix is the core output of Module 3:

```
                    │ Target Page │ Competitor 1 │ Competitor 2 │ Competitor 3 │
────────────────────┼─────────────┼──────────────┼──────────────┼──────────────┤
What is {topic}?    │    0.92     │     0.88     │     0.76     │     0.81     │
How does it work?   │    0.71     │     0.85     │     0.79     │     0.65     │
What are benefits?  │    0.45  ⚠  │     0.82     │     0.77     │     0.80     │
What does it cost?  │    0.18  🔴 │     0.87     │     0.72     │     0.30     │
Best practices?     │    0.38  🔴 │     0.41     │     0.35     │     0.29     │ ← Gold Opp
────────────────────┴─────────────┴──────────────┴──────────────┴──────────────┘
```

#### 2.10.1 Coverage Score Calculation

The coverage score for a sub-question $Q$ against a page $P$ is formally defined as the maximum cosine similarity between the query embedding and any valid content chunk from the page:
`coverage_score = max(cosine_similarity(embedding(Q), embedding(chunk_i)))` for all `chunk_i` in `P`.

#### Coverage Result Schema

| Field | Type | Description |
|-------|------|-------------|
| `sub_question_id` | UUID (FK) | Reference to sub-question |
| `sub_question_text` | string | The sub-question text |
| `page_id` | UUID (FK) | Reference to page |
| `page_url` | string | URL of the page |
| `is_target` | boolean | Is this the target page? |
| `coverage_score` | float (0.0–1.0) | Semantic coverage score |
| `coverage_level` | enum | `STRONG` (≥0.80) / `PARTIAL` (≥0.65) / `WEAK` (≥0.50) / `NONE` (<0.50) |
| `best_matching_chunk_id` | UUID | Chunk with highest similarity |
| `best_matching_similarity` | float | Similarity score of best chunk |
| `gap_type` | enum / null | `TYPE_A` (Missing) / `TYPE_B` (Weak) / `TYPE_C` (Unstructured) / `TYPE_D` (Competitive) / null |
| `is_gold_opportunity` | boolean | All pages score < 0.50 on this question |

#### Gap Type Definitions

| Gap Type | Label | Condition | Action |
|----------|-------|-----------|--------|
| **Type A** | Missing | Target < 0.50 AND at least one reference ≥ 0.65 | Add entirely new content |
| **Type B** | Weak | Target 0.50–0.65 AND at least one reference ≥ 0.80 | Expand and deepen existing content |
| **Type C** | Unstructured | Target has relevant content but scattered across chunks (no single chunk ≥ 0.65) | Consolidate into one dedicated section |
| **Type D** | Competitive | Target < reference by ≥ 0.20 margin | Improve to match competitor quality |
| **Gold Opportunity** | Untapped | Target < 0.50 AND all references < 0.50 | Be the first to cover this — this is the only source available to the simulated retrieval pipeline |

---

### 2.11 Evidence Dataset

For each detected content gap, the RAG Evidence Engine retrieves supporting passages:

#### Evidence Passage Schema

| Field | Type | Description |
|-------|------|-------------|
| `evidence_id` | UUID | Unique identifier |
| `job_id` | UUID (FK) | Parent audit job |
| `sub_question_id` | UUID (FK) | Gap this evidence addresses |
| `sub_question_text` | string | The sub-question text |
| `gap_type` | enum | Type A/B/C/D |
| `chunk_id` | UUID (FK) | Source chunk |
| `chunk_text` | string | The evidence passage text |
| `source_url` | string | URL of the page containing the evidence |
| `page_title` | string | Title of the source page |
| `heading_path` | string | Heading ancestry of the evidence chunk |
| `similarity_score` | float (0.0–1.0) | Semantic similarity to the sub-question |
| `retrieval_method` | enum | `bm25` / `dense` / `hybrid` |
| `faithfulness_score` | float (0.0–1.0) | Does the evidence genuinely address the question? |
| `faithfulness_method` | enum | `ragas` / `similarity_keyword_fallback` |
| `rank` | integer | Rank among evidence passages for this gap |

**Typical volume:** 3–5 evidence passages per gap × 5–15 gaps per audit = 15–75 evidence passages per audit.

---

### 2.12 Report & Scoring Dataset

#### 2.12.1 Score Components

| Score | Source | Range | Weight (default) |
|-------|--------|-------|-------------------|
| **Technical SEO Score** | Module 1 (12 checks) | 0–100 | Standalone (not in unified) |
| **GEO Retrieval Score** | Module 2 (retrieval frequency) | 0–100 | 0.50 in unified |
| **Content Coverage Score** | Module 3 (coverage matrix) | 0–100 | 0.50 in unified |
| **Unified Visibility Score** | Weighted combination | 0–100 | — |

```
unified_score = (retrieval_weight × retrieval_score) + (coverage_weight × coverage_score)
Default: unified_score = 0.5 × retrieval_score + 0.5 × coverage_score
```

#### 2.12.2 Recommendation Schema

| Field | Type | Description |
|-------|------|-------------|
| `recommendation_id` | UUID | Unique identifier |
| `job_id` | UUID (FK) | Parent audit |
| `title` | string | Short action title |
| `description` | string | Detailed description |
| `priority` | enum | `HIGH` / `MEDIUM` / `LOW` |
| `priority_score` | float | `severity × relevance × evidence ÷ effort` |
| `source_module` | enum | `technical_seo` / `retrieval` / `coverage` |
| `gap_type` | enum / null | Type A/B/C/D if coverage-related |
| `evidence_ids` | list[UUID] | Supporting evidence |
| `affected_chunk_ids` | list[UUID] | Chunks impacted |
| `estimated_effort` | int (1–5) | 1=easy, 5=hard |
| `estimated_impact` | float (0.0–1.0) | Potential score improvement |

---

### 2.13 Historical & Tracking Dataset

When the same URL is audited multiple times, the system stores results for comparison:

#### Audit History Schema

| Field | Type | Description |
|-------|------|-------------|
| `job_id` | UUID | Audit job identifier |
| `target_url` | string | URL audited |
| `topic` | string | Topic audited |
| `technical_seo_score` | float | Score at this point in time |
| `retrieval_score` | float | Score at this point in time |
| `coverage_score` | float | Score at this point in time |
| `unified_score` | float | Score at this point in time |
| `total_chunks` | integer | Number of chunks |
| `total_gaps` | integer | Number of gaps detected |
| `total_recommendations` | integer | Number of recommendations |
| `created_at` | datetime | When the audit was run |
| `config_snapshot` | JSON | Full configuration used |

#### Before/After Comparison

```
┌────────────────────────────────────────────────────┐
│              BEFORE / AFTER COMPARISON              │
├──────────────────────┬──────────┬──────────┬────────┤
│ Metric               │  Before  │  After   │ Change │
├──────────────────────┼──────────┼──────────┼────────┤
│ Technical SEO Score  │   72     │   85     │ +13 ↑  │
│ Retrieval Score      │   65     │   78     │ +13 ↑  │
│ Coverage Score       │   58     │   74     │ +16 ↑  │
│ Unified Score        │   62     │   76     │ +14 ↑  │
│ Content Gaps         │   8      │   3      │ -5  ↓  │
│ Gold Opportunities   │   2      │   0      │ -2  ↓  │
└──────────────────────┴──────────┴──────────┴────────┘
```

---

### 2.14 Data Volume Estimates

For a **typical audit** (1 target URL + 3 competitor URLs):

| Data Type | Count | Size (per audit) |
|-----------|-------|------------------|
| Raw HTML files | 4 | ~200 KB – 2 MB |
| Clean text extractions | 4 | ~20–100 KB |
| Content chunks | 100–320 | ~50–160 KB (text) |
| Chunk embeddings (384-dim) | 100–320 | ~150–500 KB |
| BM25 index | 1 | ~10–50 KB |
| Query embeddings | 10–25 | ~15–40 KB |
| Retrieval results | 500–8,000 records | ~100 KB – 1 MB |
| Coverage matrix cells | 40–100 | ~5–15 KB |
| Evidence passages | 15–75 | ~20–80 KB |
| Recommendations | 5–20 | ~5–20 KB |
| PDF report | 1 | ~100–500 KB |
| **Total per audit** | — | **~1–5 MB** |

For **100 audits stored**, total storage: ~100–500 MB.

---

### 2.15 Data Quality & Validation

#### Input Validation

| Check | Rule | Action on Failure |
|-------|------|-------------------|
| URL format | Must have valid scheme + host | Reject with error message |
| SSRF protection | No localhost, private IPs, internal networks | Reject silently |
| URL length | ≤ 2048 characters | Reject with error |
| Topic length | ≤ 500 characters | Truncate with warning |
| Topic content | UTF-8 valid, no injection characters | Sanitize |
| Max reference URLs | ≤ 10 | Reject excess with error |
| Max concurrent audits | ≤ 3 | Queue or reject |

#### Content Validation

| Check | Rule | Action on Failure |
|-------|------|-------------------|
| HTTP status | Must be 200 | Log warning, skip page |
| Content type | Must be `text/html` | Skip non-HTML resources |
| Minimum content | Page must have ≥ 100 words of body text | Warn user, attempt audit |
| Chunk minimum | Chunks must have ≥ 20 words | Discard short chunks |
| Boilerplate detection | Filter navigation/footer/ads chunks | Discard boilerplate |
| Encoding | Must be valid UTF-8 | Force decode with fallback |

#### Output Validation (Pydantic v2)

All data structures are validated via Pydantic models:
- Scores constrained to 0.0–1.0 (or 0–100) ranges
- UUIDs validated on format
- Timestamps validated as ISO 8601
- Enum fields constrained to allowed values
- Optional fields properly typed with `None` defaults

---

### 2.16 Data Storage Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     DATA STORAGE LAYERS                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  LAYER 1: SQLite Database (WAL mode)                            │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ • Jobs table (audit lifecycle, status, config)          │   │
│  │ • Pages table (URL metadata, status codes, content hash)│   │
│  │ • Chunks table (text, features, heading path)           │   │
│  │ • SubQuestions table (text, category, source)           │   │
│  │ • RetrievalResults table (query, rank, score, method)   │   │
│  │ • CoverageResults table (sub-Q, page, score, gap type)  │   │
│  │ • Evidence table (passage text, source URL, similarity)  │   │
│  │ • AuditEvents table (stage transitions, timing)         │   │
│  │ • Crawl cache (URL → content hash → timestamp)          │   │
│  │ • LLM response cache (prompt hash → response)           │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
│  LAYER 2: ChromaDB (Persistent, On-Disk)                        │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ • Collection: audit_{job_id}_chunks                     │   │
│  │   - 384-dim embeddings + metadata + document text       │   │
│  │ • Collection: audit_{job_id}_questions                  │   │
│  │   - 384-dim embeddings + metadata + question text       │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
│  LAYER 3: File System Cache                                     │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ • Raw HTML snapshots (for re-processing)                 │   │
│  │ • Trained LightGBM model artifacts (.pkl)                │   │
│  │ • Generated PDF reports                                  │   │
│  │ • Export files (JSON, CSV)                               │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
│  LAYER 4: In-Memory (Per-Request)                               │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ • BM25 index (built fresh per audit from chunks)         │   │
│  │ • Retrieval result cache per (query, method, k)          │   │
│  │ • SHAP explanations (computed on demand)                 │   │
│  │ • Streamlit @st.cache_data (API response cache with TTL) │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

### 2.17 Data Lifecycle & Retention

| Data Type | Created | TTL | Cleanup |
|-----------|---------|-----|---------|
| Crawl cache | On first crawl of URL | 24 hours (configurable) | Auto-expire on next access |
| Chunk embeddings | During embedding phase | Permanent (content-addressed) | Purged only with explicit cleanup |
| LLM response cache | On LLM call | 1 hour (configurable) | Auto-expire on next access |
| Retrieval results | During simulation | Permanent per audit | Deleted with audit job |
| Coverage results | During analysis | Permanent per audit | Deleted with audit job |
| Evidence passages | During RAG phase | Permanent per audit | Deleted with audit job |
| Audit history | At audit completion | Permanent | User can delete via API |
| BM25 index | During retrieval | Per-audit session (memory) | Garbage collected after audit |
| PDF/JSON/CSV exports | On user request | Permanent on filesystem | User manages file cleanup |
| Training dataset | Accumulated per audit | Permanent | Grows over time |

---

### 2.18 Ethical & Legal Considerations

#### Web Crawling Ethics

| Principle | Implementation |
|-----------|---------------|
| **robots.txt compliance** | The crawler checks and respects `robots.txt` directives before fetching any page |
| **Descriptive User-Agent** | User-Agent identifies the tool: `AI-Augmented-SEO-Audit/1.0 (+research)` |
| **Crawl delay** | Configurable delay between requests to the same domain (default: 1 second) |
| **Rate limiting** | Maximum 3 concurrent requests; maximum 10 pages per domain |
| **No login bypass** | The system does not attempt to bypass authentication or paywalls |
| **No CAPTCHA solving** | CAPTCHAs are treated as access denial — the page is skipped |
| **Content-type checking** | Only HTML pages are fetched; binary files and media are ignored |

#### Data Privacy

| Principle | Implementation |
|-----------|---------------|
| **Local processing** | All data is processed and stored on the user's machine only |
| **No telemetry** | The application does not phone home or send usage data |
| **No data sharing** | Crawled content is never transmitted to external services (unless user opts into cloud LLM) |
| **Transparent data storage** | Users can inspect all stored data via SQLite and ChromaDB |
| **User-initiated deletion** | Users can delete any audit and its associated data via the API |

#### Intellectual Property

| Principle | Implementation |
|-----------|---------------|
| **Fair use** | Content is crawled for analysis purposes only, not reproduced or republished |
| **Source attribution** | All evidence passages include source URL and page title |
| **No content redistribution** | The system displays excerpts within the audit context only |
| **Competitor content** | Competitor text is shown as brief supporting evidence, not reproduced in full |

#### Score Transparency

| Principle | Implementation |
|-----------|---------------|
| **No ranking promises** | All scores are labeled as "Predicted AI Retrieval Readiness" — never as ranking predictions |
| **Methodology page** | The dashboard includes a dedicated page explaining every algorithm and formula |
| **Clearly labeled modes** | Baseline scores vs. ML scores are always clearly distinguished |
| **Reproducibility** | All experiment configurations are stored and reproducible |

---

> **Document Version:** 1.0  
> **Last Updated:** September 2026  
> **Project:** AI-Augmented SEO & GEO Audit Platform  
> **Team Size:** 3 people  
> **Duration:** 2 months  
> **Total Cost:** $0

### 2.19 Data Dictionary & Entity Relationships

| Entity | Purpose |
|--------|---------|
| `AuditJob` | Represents one audit session |
| `Page` | Represents a crawled webpage |
| `Chunk` | Atomic content unit |
| `Query` | Retrieval question |
| `Embedding` | Vector representation |
| `RetrievalResult` | Result of retrieval simulation |
| `CoverageResult` | Semantic coverage measurement |
| `Evidence` | Supporting competitor passage |
| `Recommendation` | Suggested action |
| `TrainingSample` | ML training example |
| `AuditHistory` | Historical audit result |

**Entity Relationships:**
```text
AuditJob
   ├── Pages ── Chunks ── Embeddings
   ├── Queries ── RetrievalResults
   ├── CoverageResults ── Evidence
   └── Recommendations
```

### 2.20 Dataset Inclusion / Exclusion Rules

**Include:** Article text, Headings, Lists, Tables, Relevant links, Structured data, Metadata.
**Exclude:** Navigation, Footer, Cookie banners, Advertisements, Scripts, Styles, Tracking pixels, Hidden content, Duplicate boilerplate.

### 2.21 Data Provenance & Versioning

Every dataset record maintains strict provenance to ensure reproducibility.
**Provenance chain:** `Recommendation -> Gap -> Sub-question -> Query -> Retrieval -> Chunk -> Page -> Original URL -> Crawl timestamp`.
**Versioning:** The system tracks versions for: `crawl_version`, `chunking_version`, `feature_version`, `embedding_model_version`, `retrieval_version`, `coverage_algorithm_version`, `scoring_version`.

### 2.22 Human Validation / Ground Truth Dataset

To avoid circularity in training, the auto-labeled dataset is supplemented with a Human Validation Dataset:
- 50–100 queries evaluated by 3–5 independent reviewers.
- Evaluators judge if a chunk genuinely answers the question (Yes/Partial/No).
- Used to benchmark the auto-labeling pipeline's accuracy.

### 2.23 Dataset Splitting & ML Evaluation

The ML training dataset is split strictly by `audit_id` (not by chunk) to prevent data leakage:
- **Training:** 70% of audits
- **Validation:** 15% of audits
- **Testing:** 15% of audits
(Alternatively, 5-fold cross-validation grouped by `audit_id`).

### 2.24 Missing Data & Failure Handling

| Situation | System Behavior |
|-----------|-----------------|
| `robots.txt` blocks page | Skip page entirely |
| HTTP 403 / 404 | Mark inaccessible / unavailable |
| JS-only page | Playwright fallback |
| No meaningful text | Mark extraction failure |
| No H1 | Record Technical SEO issue |
| No schema | Record Warning |
| No competitor pages | Coverage audit limited (only evaluates target) |
| LLM unavailable | Fallback to deterministic template queries |
| Embedding unavailable | Audit fails gracefully with clear error |

### 2.25 Dataset Lifecycle Diagram

```text
                 LIVE WEB
                    │
                    ▼
              ┌───────────┐
              │  Crawler  │
              └─────┬─────┘
                    │
                    ▼
              ┌───────────┐
              │ Page Data │
              └─────┬─────┘
                    │
                    ▼
              ┌───────────┐
              │  Chunks   │
              └─────┬─────┘
                    │
          ┌─────────┴─────────┐
          ▼                   ▼
     Embeddings           Features
          │                   │
          ▼                   ▼
      Retrieval          ML Dataset
          │
          ▼
       Coverage
          │
          ▼
       Evidence
          │
          ▼
   Recommendations
          │
          ▼
        Report
```

---

# Part 3 — v2 Scope, Datasets, KPIs and Risks (October 2026)

## 3.1 v2 Objective

Extend the platform from a **page-level SEO + GEO audit** into an **end-to-end AI-visibility intelligence platform**: it discovers competitors, audits whole sites, measures how real AI assistants mention/cite a brand (observed) alongside the local simulator (simulated), checks what AI says about the brand, estimates how generic/AI-like content is (honestly, with uncertainty), produces validated fixes, **proves** fixes by re-measuring, monitors change over time, and validates itself against real data.

**One-line pitch:** *Screaming Frog tells you what is broken, Ahrefs tells you who links to you — this platform tells you whether AI will cite you, shows the evidence, fixes it, proves the fix worked, and tells you how sure it is.*

## 3.2 Updated Boundaries (summary)

**Now in scope (previously out):** multi-language (Urdu), mobile/UX audit, page speed/CWV, content rewriting (with anti-fabrication), monitoring/scheduling, automated AI-citation tracking (BYOK, official APIs), partial SERP-style sampling through search APIs.
**Deferred to Phase 2:** authentication/multi-tenancy, secret-manager UI, hosted deployment.
**Still out of scope:** ranking guarantees; paid backlink APIs and DA/DR; Google SERP scraping; paid keyword APIs; social-media analysis; outreach campaigns; reading Google Business Profile without owner OAuth; competitor rankings from Search Console.
**Formal system boundary (updated):** the system accepts a target URL, optional topic/language, optional competitor URLs *or* discovers them, and (optionally) a site-crawl scope, API keys for providers, and a Search Console connection for owned sites. It does **not** access proprietary ranking signals of any search or AI vendor. *Observed* metrics are samples obtained through official APIs at a point in time; *Simulated* metrics come from the local retrieval simulator. Reports label which is which.

## 3.3 New Datasets (v2)

| Dataset | Key fields | Source | Approx. volume |
|---|---|---|---|
| **CompetitorCandidate** | domain, class, scores, evidence, sources, promoted | M11 | 25 / audit |
| **SiteGraph** (page, link) | url, status, depth, in-links, canonical, title, h1_count; src, dst, anchor | M12 | ≤ 100 pages, ≤ 5k links / crawl |
| **RenderParity** | content/link/meta parity, verdict, diff | M13 | 1 / page |
| **PromptSet / Prompt** | text, intent, persona, funnel, cluster, version | M14.1 | 50–200 / topic |
| **LLMAnswer** | provider, model, version, timestamp, prompt, run index, text, cited URLs, mentions, sentiment, first rank | M14.2 | prompts × providers × repeats (≈ 300–1,500 / run) |
| **VisibilityMetric** | brand, SoM, citation share, PWV, CI, n | M14.2 | per brand per run |
| **BrandClaim** | claim, evidence chunk, label, NLI confidence | M15 | 30–200 / brand |
| **AuthenticityResult** | signals S1–S6, band, confidence, IG, generic score | M16 | 1 / page |
| **StockPhraseLexicon** | phrase, language, version | M16 | versioned list |
| **Snapshot / SnapshotDiff** | content ref, aligned chunks, Δscore, edit type | M17.4 | 1 / page / audit |
| **TacticExperiment** | chunk, tactic, before/after frequency, CI, accepted | M17.2 | ~10 tactics × weak chunks |
| **FixPack** | artifact manifest, validation report | M17.3 | 1 / audit |
| **ExperienceResult** | mobile findings, PSI json, image findings, screenshots | M18 | 1 / page |
| **NAPRecord** | source, name, address, phone, normalised | M19 | few / site |
| **Monitor / MetricPoint / AlertEvent** | schedule, metric time series, alerts | M21 | grows weekly |
| **KBDoc / KBChunk** | official docs with attribution | M22 | ~500–2,000 chunks |
| **GroundTruthPair** | page, prompt, provider, cited, citation rate, label type | M23 | ≥ 2,000 pairs |
| **DefectCase** | fixture, injected defects manifest, detection result | M23 | ≥ 300 fixtures |
| **BenchmarkSite** | domain, industry, size bucket, metrics | M23 | 300–500 sites |
| **GSCRow** | property, date, query, page, clicks, impressions, CTR, position | M24 | per owned property |
| **AI-likeness labelled corpus** | text, label (human/LLM), language, writer type | team-built | ≥ 400 texts incl. non-native English and Urdu |
| **Urdu retrieval set** | query, relevant passage | team-built | ≥ 100 pairs |
| **Claim label set** | claim, evidence, gold label | team-built | ≥ 100 claims |

**Data provenance:** every row from an external system stores provider, model/version and timestamp. **Splits:** by site/domain only. **Retention:** raw LLM answers and screenshots are kept locally for the project duration; the benchmark corpus keeps derived metrics, not page copies.

## 3.4 v2 Success Criteria & KPIs

| Area | KPI | Target |
|---|---|---|
| Core | v1 KPIs from §1.7 | unchanged |
| Competitor discovery | Precision@5 (two raters) on 10 seed sites | ≥ 0.60 |
| Site checks | Per-check precision & recall on defect benchmark | ≥ 0.90 / ≥ 0.90 (deterministic checks) |
| Observed visibility | Prompt coverage per run; reproducibility | ≥ 50 prompts × ≥ 2 providers; seeded, cached |
| Validation | Spearman ρ simulator vs observed; AUROC scorer on held-out sites | reported with CI (no fixed pass mark; honesty over target-hitting) |
| Calibration | Conformal coverage at 90% | 87–93% |
| Brand Truth | Macro-F1 on 100 labelled claims | ≥ 0.75 (report actual) |
| AI-likeness | AUROC and false-positive rate on human text, per subgroup | reported; `Inconclusive` rule enforced |
| Tactic Lab | Placeholders instead of invented facts | 100% of test rewrites |
| Urdu | Recall@5 on Urdu set per model | reported |
| UX | Pages with mock-data mode and live mode | 21 / 21 |
| Delivery | Demo-ready build at the end of each week; feature freeze | Day 27 |
| Benchmark | Sites in benchmark corpus | 300–500 |

## 3.5 v2 Risk Assessment

| # | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| 1 | Scope/integration overload (24 modules, 3 people) | High | High | Shared Pydantic contracts (F-03), mock-data mode for every page (F-04), weekly demo-ready build, feature freeze Day 27, module "definition of done" |
| 2 | API quotas, price or terms change; keys unavailable | Medium | High | Provider registry + degradation matrix; caching; resumable jobs; simulator fallback; verify terms before use |
| 3 | LLM non-determinism and silent model updates | High | Medium | Repeats + CIs; date-stamped runs; store model versions |
| 4 | Simulator ≠ reality | Medium | High | M23 validation; label Simulated vs Observed; baseline-beating rule for ML |
| 5 | AI-likeness false positives harm credibility/fairness | Medium | High | Band + confidence + evidence; publish FPR per subgroup; `Inconclusive`; never "X% AI" |
| 6 | Crawling ethics / legal | Low | High | robots.txt compliance, rate limits, no login bypass, metrics-only corpus |
| 7 | Prompt injection via crawled content | Medium | Medium | Treat page text as data; delimiters; no tool access during content analysis |
| 8 | Hardware limits for local models | Medium | Medium | Lite mode; lazy load/unload; measured budget (F-02) |
| 9 | Team fatigue from 24/7 schedule | High | High | Written shift plan with mandatory rest, handoff notes, no solo overnight deploys (see `team_plan.md` v2) |
| 10 | Hallucinated or fabricated content in rewrites/fixes | Medium | High | Anti-fabrication guard; validators; human review before use |
| 11 | Documentation drift (again) | Medium | Medium | `feature_register.md` as single source of truth; changelog; one project name |
| 12 | Urdu/Roman Urdu quality | Medium | Low | Label experimental; separate evaluation |

## 3.6 v2 Assumptions & Constraints

1. Team of three works in shifts for ~30 days; scope is **additive** (nothing removed).
2. Core stays $0; optional provider APIs are bring-your-own-key and may cost money for the user.
3. Network access is available during development for APIs and benchmark crawls.
4. Hardware: at least one team machine with 16 GB RAM for local models (confirm in Week 1).
5. Authentication/security hardening is Phase 2.
6. The project name and team name must be unified (documents currently use both *The Bug Slayers* and *The RAG Pack*).

## 3.7 v2 Ethics & Legal Additions

- **Provider terms:** official APIs only; no scraping of chat interfaces or search result pages.
- **Fairness:** AI-likeness reporting includes subgroup error rates and never accuses a site of wrongdoing.
- **Privacy:** no personal data collection; GSC/GA4 are read-only and owner-authorised; tokens stored locally.
- **Transparency:** every score states evidence type, sample size, date and uncertainty where available.
- **Publication:** the benchmark report aggregates by industry; individual small-business scores are not published without consent.

## 3.8 v2 Timeline Pointer

See `team_plan.md` → "v2 Plan: 30-Day Extended Build" for the day-by-day structure. Original v1 weekly plan is kept for reference; v2 supersedes its dates.
