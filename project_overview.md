# AI-Augmented SEO & GEO Audit Platform — Complete Overview (v2.1)

## Complete Project Overview

> **v2 (October 2026):** this document keeps all v1 content and adds **Part 2 (end of file)** describing Modules 11–24, Pages 12–21, new scores and the 30-day plan.

---

## What Is This Project?

This is a **locally-running, AI-powered web application** that audits any webpage and tells you exactly how visible it is to both traditional search engines (Google Search) and AI-powered answer engines (ChatGPT, Perplexity, Gemini, Google AI Overviews).

It does two things no other tool does simultaneously:

1. **Retrieval Audit (GEO):** It builds a miniature AI search engine locally on your laptop, feeds it your webpage and your competitors' pages, and then simulates hundreds of AI searches to measure how often your content gets retrieved as a source.

2. **Content Gap Audit:** It decomposes your topic into 10–25 sub-questions, checks which ones your page answers and which ones it misses, and shows you exactly what your competitors wrote that you didn't.

The final output is a prioritized action plan with evidence-backed recommendations, exportable as a PDF, JSON, or CSV report.

**Cost: $0.** Everything runs locally. No cloud APIs required.

---

## The Problem This Project Solves

### The Old World (SEO)
In traditional SEO, you optimize for Google's blue links. You target keywords, build backlinks, and check your PageRank. Tools like Ahrefs and SEMrush have solved this problem.

### The New World (GEO)
In 2024–2026, the way people find information fundamentally changed. Instead of clicking 10 blue links, users now ask:
- *"Hey ChatGPT, what's the best CRM for small businesses?"*
- *"Perplexity, explain cloud pricing models"*
- *Google AI Overview automatically summarizes the answer at the top of search*

These AI engines use **Retrieval-Augmented Generation (RAG)**:
1. They **retrieve** relevant text chunks from the web
2. They **generate** an answer using those chunks
3. They **cite** the source URLs

**The problem:** If your content is poorly structured, missing key information, or not "chunkable" by AI systems, these engines will retrieve your competitor's content instead — and your website becomes invisible.

**No existing tool audits for this.** SEMrush doesn't check if your paragraphs survive AI chunking. Ahrefs doesn't simulate stochastic retrieval. This project does.

---

## Who Is This For?

- Content marketers who want their articles cited by AI engines
- SEO professionals adapting to the GEO era
- Website owners who notice declining traffic from AI-powered search
- Researchers studying AI information retrieval
- Academic teams exploring the intersection of NLP, IR, and SEO

---

## System Architecture (7 Modules)

```
┌──────────────────────────────────────────────────────────┐
│                      USER INPUT                           │
│  Target URL + Topic + Competitor URLs + Configuration     │
└────────────────────────┬─────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────┐
│              MODULE 0: CRAWL & INDEX                      │
│                                                           │
│  For each URL:                                            │
│    1. Check robots.txt (ethical compliance)                │
│    2. Fetch HTML (httpx async, Playwright JS fallback)    │
│    3. Extract clean text (Trafilatura)                    │
│    4. Split into heading-aware chunks                     │
│    5. Extract 15+ features per chunk                      │
│    6. Generate embeddings (BGE-small-en, 384 dimensions)  │
│    7. Store vectors in ChromaDB                           │
│    8. Store metadata in SQLite                            │
└────────────────────────┬─────────────────────────────────┘
                         ↓
         ┌───────────────┴───────────────┐
         ↓                               ↓
┌────────────────┐              ┌──────────────────┐
│   MODULE 1:    │              │    MODULE 2:     │
│   TECHNICAL    │              │  GEO RETRIEVAL   │
│   SEO AUDIT    │              │     AUDIT        │
│                │              │                  │
│ • HTTP status  │              │ • Generate 10+   │
│ • noindex/     │              │   query          │
│   nofollow     │              │   variations     │
│ • Canonical    │              │ • Run 10-run     │
│ • Title tag    │              │   stochastic     │
│ • Meta desc    │              │   simulation     │
│ • H1 count     │              │ • BM25 (lexical) │
│ • H2/H3        │              │ • Dense          │
│   hierarchy    │              │   (semantic)     │
│ • Schema.org   │              │ • Hybrid (RRF)   │
│   detection    │              │ • Frequency      │
│ • Image alt    │              │   scoring        │
│   text         │              │ • ML/Baseline    │
│ • Internal/    │              │   chunk scoring  │
│   external     │              │ • SHAP           │
│   links        │              │   explanations   │
│ • HTTPS        │              │ • Fix generation │
└───────┬────────┘              └────────┬─────────┘
        │                                │
        └────────────────┬───────────────┘
                         ↓
┌──────────────────────────────────────────────────────────┐
│          MODULE 3: CONTENT COVERAGE AUDIT                 │
│                                                           │
│  1. Decompose topic into 10–25 sub-questions              │
│     (LLM or deterministic templates)                      │
│  2. For each sub-question × each page:                    │
│     Calculate semantic coverage score                     │
│  3. Build Coverage Matrix (heatmap)                       │
│  4. Detect gaps:                                          │
│     • Type A — Missing (you don't have it, they do)       │
│     • Type B — Weak (you mention it, they explain it)     │
│     • Type C — Unstructured (you have it, but scattered)  │
│     • Gold Opportunity — nobody covers it yet             │
└────────────────────────┬─────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────┐
│             MODULE 4: RAG EVIDENCE ENGINE                 │
│                                                           │
│  For each detected gap:                                   │
│    1. Retrieve the exact paragraphs from competitor pages  │
│       that answer the missing sub-question                │
│    2. Rank evidence by relevance score                    │
│    3. Verify faithfulness (does the evidence actually      │
│       address the question?)                              │
│    4. Format as evidence cards with source attribution     │
└────────────────────────┬─────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────┐
│           MODULE 5: RECOMMENDATION ENGINE                 │
│                                                           │
│  1. Combine Technical SEO Score + GEO Score + Coverage    │
│  2. For each issue, generate a specific recommendation    │
│  3. Rank recommendations by:                              │
│     Priority = Severity × Importance × Evidence ÷ Effort  │
│  4. Estimate potential improvement per recommendation     │
│  5. Output a prioritized action plan                      │
└────────────────────────┬─────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────┐
│           MODULE 6: REPORTING & TRACKING                  │
│                                                           │
│  1. Generate unified report (Technical + GEO + Coverage)  │
│  2. Export as PDF / JSON / CSV                            │
│  3. Before/After comparison:                              │
│     If same URL was audited before, show score changes    │
│  4. Store all results with timestamps for historical      │
│     tracking                                              │
└──────────────────────────────────────────────────────────┘
```

---

## What Data Does the System Use?

| Data Source | Type | How It's Obtained | Cost |
|-------------|------|-------------------|------|
| Target webpage HTML | Real-time | Fetched live from the URL via HTTP | Free |
| Competitor webpage HTML | Real-time | Fetched live from the URL via HTTP | Free |
| Clean article text | Derived | Extracted from HTML by Trafilatura | Free |
| Text chunks | Derived | Split from article text by heading-aware chunker | Free |
| Chunk embeddings (384-dim vectors) | Derived | Generated by BGE-small-en model running locally | Free |
| BM25 index | Derived | Built from chunk tokens using rank-bm25 | Free |
| Query variations | Generated | LLM (optional) or deterministic templates | Free |
| Schema.org data | Extracted | Parsed from `<script type="application/ld+json">` in HTML | Free |

**Key point:** We do not use any pre-built dataset. All data comes directly from the URLs the user provides, processed in real-time.

---

## AI, ML, and Advanced Concepts Used

### Artificial Intelligence
| Concept | Where It's Used | Purpose |
|---------|----------------|---------|
| Large Language Models (LLMs) | Topic Decomposition | Break a broad topic into specific sub-questions |
| Retrieval-Augmented Generation (RAG) | Evidence Engine | Retrieve supporting passages with source attribution |
| Transformer Embeddings | Everywhere | Convert text into mathematical vectors for semantic comparison |

### Machine Learning
| Concept | Where It's Used | Purpose |
|---------|----------------|---------|
| LightGBM (Gradient Boosting) | Chunk Scoring | Predict which chunks an AI engine will retrieve |
| SHAP (Shapley Values) | Explainability | Explain *why* a chunk scored well or poorly |
| Auto-Labeling | Training Data | The system labels its own training data from simulation results — no manual work |

### Information Retrieval
| Concept | Where It's Used | Purpose |
|---------|----------------|---------|
| BM25 | Lexical Search | Find chunks matching exact keywords |
| Dense Retrieval | Semantic Search | Find chunks matching meaning, not just words |
| Reciprocal Rank Fusion (RRF) | Hybrid Search | Mathematically combine lexical + semantic results |
| Stochastic Simulation | Retrieval Testing | Run N searches with variations to measure consistency |

### Natural Language Processing
| Concept | Where It's Used | Purpose |
|---------|----------------|---------|
| Heading-Aware Chunking | Content Processing | Split text intelligently by headings, not arbitrarily |
| Flesch-Kincaid Readability | Feature Extraction | Measure how readable each chunk is |
| Keyword Density Analysis | Feature Extraction | Measure topic relevance per chunk |
| Named Entity Recognition | Feature Extraction | Identify key concepts in text |
| Entity Clarity Detection | Feature Extraction (AIO) | Check if NER entities are contextually defined within 2 sentences |
| FAQ Pattern Detection | Feature Extraction (AEO) | Detect question-heading → answer-paragraph patterns |
| Scannability Analysis | Feature Extraction (SXO) | Measure paragraph brevity, bullet ratio, subheading density |

### SEO / GEO / AEO / AIO / SXO Techniques
| Technique | Layer | Where It's Used | Purpose |
|-----------|-------|----------------|---------|
| Technical SEO Checks | SEO | Module 1 | Verify the page is crawlable and indexable |
| Schema.org / Structured Data | SEO | Module 1 | Check if machines can understand page metadata |
| Semantic Gap Analysis | SEO/GEO | Module 3 | Find missing topics vs. competitors |
| Content Structure Optimization | SEO/AEO | Recommendations | Suggest lists, tables, and Q&A formatting for AI |
| Before/After Tracking | SEO | Module 6 | Measure improvement over time |
| FAQ Schema Detection | AEO | Module 1 | Check for `FAQPage`, `HowTo`, `QAPage` JSON-LD markup |
| Direct Answer Scoring | AEO | Module 2 | Verify content directly answers sub-questions in first 2 sentences |
| Structured Answer Readiness | AEO | Module 2 | Measure ratio of lists/tables/definitions for answer-engine extraction |
| FAQ Content Pattern Detection | AEO | Module 10 | Identify Q&A formatted sections in body content |
| Cross-page Information Consistency | AIO | Module 1 | Verify title ↔ H1 ↔ meta description ↔ Schema.org alignment |
| Entity Clarity Scoring | AIO | Module 10 | Check if key entities are properly defined and introduced |
| Internal Link Quality Analysis | AIO | Module 1 | Analyze anchor text quality and link distribution |
| llms.txt Quality Grading | AIO/GEO | Module 1 | Grade llms.txt structure beyond existence check |
| Content Scannability Scoring | SXO | Module 10 | Measure paragraph brevity, bullet-to-text ratio, subheading coverage |

---

## Technology Stack (All Free)

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Language** | Python 3.11+ | Core runtime |
| **Backend** | FastAPI | REST API server |
| **Frontend** | React (Vite) + Power BI Desktop | Interactive SPA + analytics dashboards |
| **Database** | SQLite (WAL mode) | Metadata, jobs, results |
| **Vector DB** | ChromaDB | Embedding storage + similarity search |
| **Embeddings** | sentence-transformers + BGE-small-en-v1.5 | Text → 384-dim vectors |
| **Lexical Search** | rank-bm25 | BM25 keyword retrieval |
| **ML Scoring** | LightGBM | Chunk quality prediction |
| **Explainability** | SHAP | Feature importance |
| **Web Crawling** | httpx (async) | Fast HTTP fetching |
| **JS Rendering** | Playwright (optional) | JavaScript page support |
| **HTML Parsing** | BeautifulSoup4 | HTML tag extraction |
| **Content Extraction** | Trafilatura | Article text isolation |
| **Charts** | Recharts (React) + Power BI visuals | Interactive visualizations |
| **PDF Export** | ReportLab | Report generation |
| **NLP** | spaCy (small model) | Entity/noun extraction |
| **LLM (optional)** | Ollama (local) or Gemini free tier | Topic decomposition |
| **Validation** | Pydantic v2 | Data schema validation |
| **Testing** | pytest | Automated tests |
| **Linting** | Ruff | Code quality |

---

## What the Dashboard Looks Like

The application has two layers: a **React SPA** (11 interactive pages) for the audit workflow, and **Power BI dashboards** for deep analytics and reporting.

### React Pages

| Page | What It Shows |
|------|--------------|
| **1. Input** | Form to enter target URL, topic, competitor URLs, and configuration |
| **2. Crawl Status** | Real-time progress of URL fetching and processing |
| **3. Technical SEO, AEO & GEO Readiness** | Pass/fail checklist of 18+ technical checks + Schema.org + AI bot robots.txt audit + llms.txt quality check + FAQ schema detection + cross-page consistency + entity clarity + internal link quality |
| **4. Retrieval Audit** | Frequency charts, chunk scores, BLUF structure scores, direct answer scores, structured answer readiness, SHAP explanations, fix suggestions |
| **5. Coverage Audit** | Heatmap matrix showing coverage per sub-question per page |
| **6. RAG Evidence** | Evidence cards showing competitor paragraphs that answer your gaps |
| **7. Unified Report** | Combined scores, priority action plan, PDF/JSON/CSV export, Before/After comparison, shareable audit summary |
| **8. Methodology** | Explanation of how every score is calculated (transparency) + AI citation spot-check guide |
| **9. Backlink Insights** | CommonCrawl backlink count, domain authenticity chart, competitor backlink gap table |
| **10. Content Strategy** | Topic cluster map, keyword cannibalization detection, content refresh recommendations |
| **11. Competitive Comparison** | Side-by-side "Your Page vs Best Competitor" across all metrics with gap analysis |

---

## The Final Output

When a user runs an audit, they receive:

### 1. Three Core Scores
```
┌─────────────────────────────────────────────┐
│           WEBSITE VISIBILITY AUDIT           │
│                                              │
│   Technical SEO Health:        82 / 100      │
│   GEO Retrieval Readiness:     76 / 100      │
│   Content Coverage:            68 / 100      │
│                                              │
│   ─────────────────────────────────────      │
│   Unified Visibility Score:    75 / 100      │
└─────────────────────────────────────────────┘
```

### 2. A Prioritized Action Plan
```
🔴 HIGH   Add a section answering "What does X cost?"
           (Gap Type A — Missing. Competitor covers it at 87% relevance.)

🔴 HIGH   Fix canonical URL (currently pointing to wrong page)
           (Technical SEO — indexability risk)

🟠 MEDIUM Convert paragraph 3 into a bulleted list
           (SHAP: sentence_length = -0.15, has_list = -0.12)

🟠 MEDIUM Add Schema.org Article markup
           (No structured data detected)

🟢 LOW    Add alt text to 3 images
           (3 of 7 images missing alt attributes)
```

### 3. Exportable Reports
- **PDF:** Formatted document for clients or professors
- **JSON:** Machine-readable for integration with other tools
- **CSV:** Spreadsheet of all chunk scores and coverage metrics

---

## Important Disclaimer

> **This system does NOT guarantee search engine rankings.**
>
> It measures and improves factors associated with search and AI visibility. It simulates retrieval using industry-standard algorithms (BM25, dense embeddings, RRF) — it does not observe or control Google's, ChatGPT's, or Perplexity's actual retrieval systems.
>
> All scores are labeled as **"Predicted AI Retrieval Readiness"** or **"GEO Discoverability Score"**, never as ranking predictions.

---

## Team Structure (3 People, 2 Months)

| Person | Role | Core Modules | Phase 11 Extension |
|--------|------|-------------|--------------------|
| **Muhammad Noman Zafar** | **Project Lead & AI/ML Architect** — Conceived the project idea, authored all specification documents, designed the system architecture, leads implementation of the core AI/ML pipeline. | Module 2 (Retrieval: BM25, Dense, RRF, Stochastic Simulation), ML Scorer (LightGBM + SHAP), Module 3 (Coverage + Topic Decomposition), Module 4 (RAG Evidence), Evaluation Framework | BLUF Scorer, Expert Quote Detection, Sourced Statistics Detection, Competitive Comparison Page |
| **Iqra Shahzadi (Member 2)** | **Data Engineering & Infrastructure** — Builds the data pipeline and backend under Noman's architectural guidance. | Module 0 (Crawler, Chunker, Embedder), Module 1 (Technical SEO & GEO Readiness), FastAPI Backend, Database Layer | Module 7 (Backlinks), GEO Readiness Checks, Demo Mode |
| **Humaira Sehar (Member 3)** | **Frontend & Reporting** — Builds the dashboard and reporting under Noman's design direction. | Modules 5–6 (Recommendations, Report, Export), React Dashboard (11 pages; v1 text said Streamlit — React is the chosen framework), UI Components | Module 8 (Link Building), Module 9 (Content Strategy), AI Citation Guide, Tooltips |

> **Note:** Muhammad Noman Zafar independently conceived this project, conducted all research, and authored the complete specification suite (architecture, methodology, scope, research notes) before onboarding the team. All core technical decisions are his original contributions.

| Timeline | Goal |
|----------|------|
| **Month 1** | Core pipeline working end-to-end via command line |
| **Month 2** | React dashboard, reports, evaluation, polish |

---

# Part 2 — v2: AI-Visibility Intelligence Platform (Extension)

> Everything above remains valid. v2 **adds** Modules 11–24, Pages 12–21, new scores, validation, and a 30-day 24/7 plan. Details: `v2_modules_spec.md` · `feature_register.md` · `validation_and_evaluation_plan.md`.

## What v2 Adds in One Page

| You asked for | v2 answer |
|---|---|
| Enter my URL + a competitor URL and compare | Already in v1 (coverage, evidence, comparison page). v2 adds **"is this really your competitor?"** confirmation by content similarity (M11) |
| If I don't know my competitor, find it for me | **Competitor Discovery Agent** (M11): search API + LLM answers + Common Crawl neighbours → classified, scored, evidence-backed list; promote to reference page |
| How AI-written is my site? | **AI-likeness signals** with band + confidence + evidence + published false-positive rate, plus **Generic Content Score** and **Information Gain** (M16). Deliberately *not* a raw "% AI" claim |
| Everything related to SEO | **Site Crawl + 20-point checklist engine** (M12), **AI Crawler View** (M13), mobile/speed/images (M18), local (M19), Search Console (M24) |
| RAG, NLP, Power BI, React, LLM automation | RAG: evidence engine, mini-answer synthesizer, Brand Truth, Copilot · NLP: claims, NLI, entities, AI-likeness · Power BI: executive/benchmark/trend/health reports · React: 21 pages · LLM automation: agent orchestrator, monitoring, tickets, MCP server |
| Advanced, impressive features | Observed AI visibility (Share of Model), Brand Truth, Content Playground, GEO Tactic Lab with measured lift, Fix Pack, conformal score intervals, defect-injection benchmark, Urdu support, industry benchmark report |

## v2 Module Map

```
          USER INPUT: Target URL · Topic · Language · (Competitors | auto-discover) · Options · API keys (optional)
                                   │
                    ┌──────────────▼──────────────┐
                    │   AUDIT ORCHESTRATOR (agent) │──── live trace in UI
                    └──────────────┬──────────────┘
   v1 Modules 0–10  ───────────────┤
   M11 Competitors  ───────────────┤
   M12 Site health  · M13 AI crawler view · M18 UX/images/speed · M19 Local · M24 GSC
   M14 AI visibility (observed) + mini-answer (simulated) · M15 Brand Truth
   M16 Authenticity v2 (AI-likeness, info gain, entity graph)
   M17 Optimization Lab (Playground · Tactic Lab · Fix Pack · Diff)
   M20 Multilingual · M21 Monitoring/Integrations/MCP · M22 Copilot · M23 Validation
                                   │
                    Unified Score v2 · Recommendations + 30-60-90 · Reports (Exec/Dev/Content) · Power BI
```

## Evidence Labels (new, applies everywhere)

| Label | Meaning | Example |
|---|---|---|
| **Observed** | Sampled from a real external system at a point in time | Share of Model from real LLM API answers; GSC clicks; PSI field data |
| **Simulated** | Produced by our local retrieval simulator | Retrieval frequency; mini-answer |
| **Rule** | Deterministic check | Canonical points to a 404 |
| **Model estimate** | Output of an ML/NLP model with stated uncertainty | AI-likeness band; ML chunk score |

## New Pages (12–21)

| Page | Name | What It Shows |
|---|---|---|
| 12 | Competitor Discovery | Ranked candidates with class, CompScore, evidence (queries, AI mentions, overlapping sub-questions), promote button, confirm-your-competitor table |
| 13 | Site Health & AI Crawler View | Site Health Score, 20-point scorecard, click-depth histogram, orphan/redirect/canonical tables, link graph, raw-vs-rendered diff, NAP panel |
| 14 | AI Visibility Tracker | Share of Model per provider, citation gap table, prompt explorer, Observed vs Simulated side-by-side, mini-answer |
| 15 | Brand Truth | Claims table (supported / contradicted / unverifiable), Hallucination Rate, suggested fixes |
| 16 | Content Authenticity | AI-likeness band + evidence, Generic Content Score, Information Gain per section, entity/knowledge-graph view, expert-interview questions |
| 17 | Optimization Lab | Content Playground (live scoring), Tactic Lab results with measured lift, Fix Pack download, snapshot diff & impact attribution |
| 18 | Experience & Images | Mobile checks with screenshots, PSI field/lab data, image findings (OCR text-only-in-image, alt mismatch) |
| 19 | Monitoring & Search Console | Time-series trends, alerts with likely causes, schedules, GSC quick wins and baseline |
| 20 | SEO Copilot | Chat panel with cited answers over the audit and official docs |
| 21 | Validation & Benchmarks | Simulator-vs-reality correlation, calibration/conformal coverage, defect-benchmark results, ablations, industry percentiles |

## Scores in v2

```
┌──────────────────────────────────────────────────────────────────┐
│                    WEBSITE VISIBILITY AUDIT v2                    │
│                                                                    │
│   (v1) Technical SEO Health ........ 82 / 100   [Rule]            │
│   (v1) GEO Retrieval Readiness ..... 76 / 100   [Simulated]       │
│   (v1) Content Coverage ............ 68 / 100   [Simulated]       │
│   (v2) Site Health (site-wide) ..... 71 / 100   [Rule]            │
│   (v2) AI Visibility (Share of Model) 23 %      [Observed, n=240] │
│   (v2) Brand Truth ................. 84 / 100   [Observed/Model]  │
│   (v2) Generic Content Score ....... 41 / 100   (lower is better) │
│   ──────────────────────────────────────────────────────────────  │
│   Unified Visibility Score v2 ...... 70 ± 6                       │
│   (components missing API keys are excluded and weights renormed) │
└──────────────────────────────────────────────────────────────────┘
```

## v2 Technology Additions
Agent orchestrator (LangGraph-style), APScheduler, cross-encoder reranker, multilingual embeddings, NLI model, small local LM (perplexity), OCR/vision, `ruptures`, MLflow/JSON experiment log, networkx graphs, MCP server, Chrome MV3 extension, optional providers (LLM APIs, PageSpeed Insights, Search Console) — all optional and bring-your-own-key. Core remains **$0**.

## Disclaimer (v2 addition)
> v2 still **does not guarantee rankings or AI citations**. *Observed* numbers are dated samples from official APIs and can change when providers change models. *Simulated* numbers come from a local simulator whose agreement with reality is measured and reported in Module 23. AI-likeness is a probabilistic signal with a published error rate, not proof of how content was written.

## Team Structure and Timeline (v2, replaces the 2-month / "Member 2/3" wording above)

| Person | Role | v2 ownership (proposed) |
|---|---|---|
| **Muhammad Noman Zafar** | Project Lead & AI/ML Architect | Agent orchestrator, retrieval + reranker, ML scorer + conformal, M14 metrics/prompt universe, M15 integration, M17 Playground/Tactic Lab/diff, M20 models, M22 Copilot, M23 protocol, Power BI |
| **Iqra Shahzadi** | Data Pipeline & Integrations | Crawler, Site Crawl (M12), AI Crawler View (M13), provider adapters/job queue (M14), M18 Playwright/PSI, M21 scheduler/MCP/integrations/extension, M24 GSC, benchmark batch crawls |
| **Humaira Sehar** | NLP, Content & UI | Checks and schema validation, M10/M16 signals and lexicon, M15 claims/NLI, M17 Fix Pack validators, M19 local, role-based reports, React pages for content modules, labelling |

**Timeline:** ~30 days, 24/7 in shifts, weekly demo-ready builds, **feature freeze Day 27** — see `team_plan.md`.
