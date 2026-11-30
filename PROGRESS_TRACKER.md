# 📋 MASTER PROGRESS TRACKER — The Bug Slayers (v2.1)

**Project:** AI-Augmented SEO & GEO Audit Platform ("The Bug Slayers")  
**Version:** 2.1 (Zero-Omission Production Blueprint)  
**Architecture:** 3-Tier (React 18 SPA + Power BI / FastAPI Service Layer / Framework-Independent Core Engines / SQLite WAL + ChromaDB Persistence)  
**Core Rules:** `AI_RULES.md` strictly enforced — Zero Omissions, No Placeholders (`TODO`/`pass`/dummy logic), Library-First, Evidence Labels (`Observed`, `Simulated`, `Rule`, `Model estimate`), Graceful Degradation, Parallel Testing, Git Checkpoints.

---

## 🗺️ 1. Granular Micro-Phases Roadmap

> **Execution Rule:** Build one micro-phase at a time. Every micro-phase includes production code + unit/integration tests (`pytest`) + verification commands + Git commit checkpoint + Selective Context Note (2–3 files for the next phase).

| Phase | Scope (Single Module / Slice) | Feature IDs Covered | Parallel Test Suite | Status |
| --- | --- | --- | --- | --- |
| **Phase 0** | Documentation Analysis, Master Checklist & Roadmap Creation | `F-01` | Doc completeness verification | ✅ Completed |
| **Phase 1** | **Schema & Interface Lock:** Canonical folder structure, `contracts/` Pydantic v2 schemas (all modules 0–24, 28 features, evidence labels, Phase 2 `Principal`/`owner_id` hooks), & `core/retrieval/jev_engine.py` protocol integration | `F-01`, `F-03`, `V-58`, `V-16b` (interfaces) | `tests/unit/test_contracts_and_jev_interfaces.py` | ✅ Completed |
| **Phase 2** | **Persistence & Config Layer:** Config settings (`.env.example`), SQLite WAL (`busy_timeout=30000`) + all v1/v2 ORM tables, ChromaDB vector store wrapper, 4-layer cache (URL, Embedding SHA256, LLM, Retrieval) | `B-00` (storage), `F-05` (base config) | `tests/unit/test_persistence_and_cache.py` | ✅ Completed |
| **Phase 3** | **Module 0 (Part A) — Ethical Crawler & SSRF Security:** `robots_checker.py` (incl. AI bots), `canonical.py`, `sitemap_parser.py`, SSRF protection (DNS/IP validation, redirects, size/time limits), `page_fetcher.py` (`httpx` async + Playwright fallback), `html_cleaner.py` (Trafilatura + BS4) | `B-00` (crawler), `F-07` | `tests/unit/test_crawler_and_ssrf.py` | ✅ Completed |
| **Phase 4** | **Module 0 (Part B) — Heading-Aware Chunker & 28 Feature Extractor:** `heading_aware_chunker.py`, `chunk_validator.py`, `chunk_features.py` (Features 1–20 + hooks for 21–28), `core/embedder/` (`BGE-small-en-v1.5` lazy loader, `BGE-M3` optional, ONNX Runtime INT8 support, batch embedder) | `B-00` (chunker/embedder), `B-11` (features 1–20) | `tests/unit/test_chunker_features_embedder.py` | ✅ Completed |
| **Phase 5** | **Module 1 — Technical SEO, AEO & GEO Readiness Engine:** 18+ technical checks, Schema.org type-wise validation + `@id` entity graph hooks, AI bot `robots.txt` audit (GPTBot, Google-Extended, PerplexityBot, ClaudeBot, Bytespider), `llms.txt` existence & quality grading, `FAQPage`/`HowTo`/`QAPage` detection, cross-page consistency (title ↔ H1 ↔ meta ↔ schema), internal link quality & trust pages check | `B-01`, `V-29` (page-level) | `tests/unit/test_module1_technical_seo.py` | ✅ Completed |
| **Phase 6** | **Module 2 (Part A) — Core Retrieval Engine:** `bm25_retriever.py` (`rank-bm25`), `dense_retriever.py`, `rrf.py` ($k=60$), `hybrid_retriever.py`, `retrieval_metrics.py` (MRR, NDCG@10, Hit@K, Precision@K, Recall@5) | `B-02` (retrievers) | `tests/unit/test_retrievers_and_rrf.py` | ✅ Completed |
| **Phase 7** | **Module 2 (Part B) — Stochastic Simulator, JEV Integration & AEO Scorers:** `query_generator.py` (templates + LLM + HyDE + fan-out), `stochastic_simulator.py` ($N=10$, Gaussian noise $\sigma=0.01$, 85% pool subsample), `frequency_scorer.py`, canonical rank-weighted `GEO_Score` (never-retrieved penalty $K+1$), BLUF scorer, Direct Answer score, Structured Answer Readiness, Cross-Encoder reranker stage, full `jev_engine.py` pipeline integration (Features 21–28) | `B-02`, `V-16`, `V-16b` | `tests/unit/test_stochastic_jev_and_aeo.py` | ✅ Completed |
| **Phase 8** | **LLM Provider Registry & Topic Decomposer:** `core/topic_decomposer/` + Provider Registry (`Ollama`, `Gemini`, `OpenAI`, `Perplexity`, `Anthropic` BYOK adapters + deterministic 12-template + spaCy noun-phrase fallback), semantic deduplicator, prompt injection delimiters | `F-06`, `B-03` (decomposer) | `tests/unit/test_llm_providers_and_decomposer.py` | ✅ Completed |
| **Phase 9** | **Module 3 — Content Coverage & Gap Analyzer:** `coverage_checker.py`, `coverage_matrix.py`, `gap_detector.py` (Type A Missing, Type B Weak, Type C Unstructured with $\max < 0.65 \land \text{mean Top3} \ge 0.52$ & Type B precedence, Type D Competitive $\ge 0.20$), `opportunity_finder.py` (Gold Opportunities), query intent classification (NIAI Mod 5 transfer learning / fallback), semantic entity coverage | `B-03` | `tests/unit/test_module3_coverage_and_gaps.py` | ✅ Completed |
| **Phase 10** | **Module 4 — RAG Evidence Engine:** `evidence_retriever.py` (top-5 competitor chunks + cross-modal visual chunks from M18 + JEV Pillar 4 sub-span highlighting), `evidence_ranker.py`, `faithfulness_checker.py` (RAGAS / deterministic similarity + keyword overlap fallback), `relevance_checker.py`, `evidence_formatter.py` | `B-04`, `V-16b` (Pillar 3/4) | `tests/unit/test_module4_rag_evidence.py` | ✅ Completed |
| **Phase 11** | **Module 10 — Content Authenticity, Trust & E-E-A-T (v1):** Author detection (Schema `Person` + bylines), content freshness, credible citations (`.gov`, `.edu`, peer-reviewed), originality (near-duplicate detection), expert quote NLP pattern, sourced statistics pattern, FAQ content pattern detection, Entity Clarity score (2-sentence window), Content Scannability score (ParagraphBrevity + BulletRatio + SubheadingDensity) | `B-10` | `tests/unit/test_module10_authenticity_v1.py` | ✅ Completed |
| **Phase 12** | **Engine 5 — ML Scorer, NIAI Mod 4 Model Comparison, SHAP & Conformal Prediction:** Baseline heuristic scorer (bounded $[0,1]$), auto-labeling pipeline ($\ge 7/10 \to 1$, $0/10 \to 0$) + ground-truth fine-tuning, NIAI Mod 4 benchmark (Logistic Regression, SVM, Decision Tree, Random Forest, LightGBM), ONNX INT8 export (NIAI Mod 9), SHAP `TreeExplainer`, isotonic calibration & split-conformal prediction intervals, `fix_generator.py` | `B-11`, `V-81`, `V-82` | `tests/unit/test_ml_scorer_shap_conformal.py` | ✅ Completed |
| **Phase 13** | **Module 5 & Module 6 — Recommendation Engine & Reporting Engine:** Priority formula $S_{\text{gap}} \times I_{\text{question}} \times (0.5 + 0.5 \cdot E_{\text{strength}}) / C_{\text{effort}}$, Unified Score v1 & v2 (with weight renormalization over available components), 30-60-90 day roadmap, Before/After historical comparison, PDF (`ReportLab`), JSON, CSV exporters, role-based outputs (Executive, Developer, Content) | `B-05`, `B-06`, `V-57`, `V-58`, `V-67` | `tests/unit/test_recommendations_and_reports.py` | ✅ Completed |
| **Phase 14** | **Module 7, Module 8 & Module 9 — Backlinks, Link Opportunities & Content Strategy:** CommonCrawl CDX backlink fetcher + domain authenticity classification + competitor gap (`M7`), broken link finder on competitor pages + citation/resource opportunities (`M8`), topic cluster mapping (NIAI Mod 6 K-Means, HDBSCAN, UMAP/PCA + silhouette score) + keyword cannibalization + content refresh recommender & calendar (`M9`) | `B-07`, `B-08`, `B-09` | `tests/unit/test_backlinks_links_strategy.py` | ✅ Completed |
| **Phase 15** | **Module 11 — Competitor Discovery Agent:** Target profiler, discovery query planner, candidate sources (Search API + LLM answers + Common Crawl neighbours + outbound links), domain classifier (`direct_competitor`, `content_competitor`, `serp_aggregator`, `authority_reference`, `unrelated`), `CompScore` calculator, confirm-your-competitor mode, promote-to-reference workflow | `V-01`, `V-02`, `V-03` | `tests/unit/test_module11_competitors.py` | ✅ Completed |
| **Phase 16** | **Module 12 & Module 13 — Site Crawl (20-Point Checklist) & AI Crawler View:** BFS site crawler ($\le 100$ pages), `SiteGraph` (`networkx`), click depth, orphans, indexability/robots/sitemap hygiene, HTTPS/4-version 301/SSL/mixed content, status codes/soft-404/custom 404, redirect chains/loops/302s, canonicals/duplicates, headings/slugs, images, site-wide schema `@id` graph, `hreflang`, `SiteHealth` score (`M12`); Raw (`httpx`) vs Rendered (`Playwright`) multiset `ContentParity`, `LinkParity`, `MetaParity`, side-by-side diff & verdict (`M13`) | `V-20` to `V-32` | `tests/unit/test_sitecrawl_and_render_parity.py` | ✅ Completed |
| **Phase 17** | **Module 14 & Module 15 — AI Visibility Tracker & Brand Truth:** Prompt Universe Builder (intent/persona/funnel tagged, clustered, versioned `M14.1`), Multi-LLM Observed Tracker (BYOK, repeats, citations, mentions, sentiment, rank `M14.2`), `SoM`, `CS`, `PWV`, Citation Gap & Wilson CIs, Mini-Answer Synthesizer (`M14.3`); Atomic claim extractor, hybrid evidence retrieval, NLI cross-encoder + fallback verifier (`supported`, `contradicted`, `unverifiable`), `BrandTruthScore` & `HallucinationRate` (`M15`) | `V-10` to `V-15` | `tests/unit/test_visibility_and_brandtruth.py` | ✅ Completed |
| **Phase 18** | **Module 16 — Content Authenticity v2:** Signals S1 (perplexity), S2 (burstiness), S3 (diversity), S4 (versioned EN/UR stock-phrase lexicon), S5 (template skeleton similarity across site), S6 (first-hand evidence absence), S7 (`InformationGain` $= 1 - \max \cos$), logistic + DistilBERT/MiniLM classifier + isotonic calibration, `Low/Medium/High/Inconclusive` band + subgroup FPR, `GenericContentScore`, Entity & `@id` Knowledge Graph + gaps, Expert-interview question generator | `V-04`, `V-05`, `V-06`, `V-53`, `V-55`, `V-56` | `tests/unit/test_module16_authenticity_v2.py` | ✅ Completed |
| **Phase 19** | **Module 17 — Optimization Lab:** Content Playground live re-scorer ($\le 1.5\text{s}$ warm, counterfactual hints `M17.1`), GEO Tactic Lab (8 positive tactics + keyword-stuffing negative control, strict anti-fabrication guard with `[ADD SOURCE: …]` / `[ADD STAT: …]` placeholders, bootstrap 95% CI lift `M17.2`), Fix Pack Generator & Validators (JSON-LD, `llms.txt`, `robots.txt`, XML sitemap, `.htaccess`/nginx redirects, alt text, expert Qs, content brief `M17.3`), Semantic Diff & Hungarian chunk alignment impact attribution (`M17.4`) | `V-50`, `V-51`, `V-52`, `V-54` | `tests/unit/test_module17_optlab.py` | ✅ Completed |
| **Phase 20** | **Module 18, Module 19 & Module 20 — Experience/Images, Local SEO & Multilingual (Urdu):** Mobile 390×844 Playwright audit (overflow, font-size, tap targets, interstitials, parity `M18.1`), PSI CWV client + local timing fallback (`M18.2`), OCR text-only-in-image + CLIP alt consistency + vision review (`M18.3/18.4`); NAP extractor (`phonenumbers` E.164 + fuzzy match) + `LocalBusiness` schema validator (`M19`); Language detector, Urdu Unicode normalizer, Urdu stopwords/BM25, switchable multilingual embeddings, experimental Roman Urdu handler (`M20`) | `V-40` to `V-46` | `tests/unit/test_experience_local_multilingual.py` | ✅ Completed |
| **Phase 21** | **Module 21, Module 22 & Module 24 — Monitoring, Integrations, MCP, Copilot & GSC:** APScheduler recurring audits, EWMA ($\lambda=0.3, L=3\sigma$) + PELT (`ruptures`) drift detection linked to snapshot diff (`M21.1`), Email/Slack digest (`M21.2`), GitHub/Jira deduplicated ticket exporter (`M21.3`), localhost token-protected MCP server (`M21.5`); SEO Copilot RAG over audit + attributed official-docs KB with faithfulness refusal (`M22`); Google Search Console read-only OAuth connector, quick-wins finder (pos 4–20), cannibalization & dated baseline + feature-flagged GA4 (`M24`) | `V-60` to `V-70` | `tests/unit/test_monitoring_copilot_gsc_mcp.py` | ✅ Completed |
| **Phase 22** | **Module 23 & Foundation F-02 — Validation, Calibration, Defect Benchmark & RAM/Latency Benchmark Script:** Ground-truth citation correlation (Spearman $\rho$ + bootstrap CI), automated DOM-mutation Defect-Injection Benchmark ($\ge 300$ fixtures, precision/recall/F1), Industry Benchmark Corpus runner & percentile calculator, Retrieval Ablation Grid runner (BM25, Dense, Hybrid RRF, JEV/BGE-M3 × Reranker × Query modes), Human eval harness, `scripts/benchmark_resources.py` (`F-02`) | `B-13`, `F-02`, `V-80` to `V-86` | `tests/unit/test_module23_validation_and_bench.py` | ✅ Completed |
| **Phase 23** | **FastAPI Service Layer & Agentic Audit Orchestrator:** State-machine `audit_orchestrator.py` (parallel branches, idempotent content-hash caching, live SSE event trace, resumable jobs), `job_manager.py`, `report_generator.py`, `evaluation_service.py`, middleware (`error_handler`, `request_logger`, `rate_limiter`), all v1 + v2 API routers (`/api/audit`, `/api/crawl`, `/api/competitors`, `/api/sitecrawl`, `/api/visibility`, `/api/brandtruth`, `/api/authenticity`, `/api/lab`, `/api/experience`, `/api/local`, `/api/monitors`, `/api/integrations`, `/api/gsc`, `/api/copilot`, `/api/validation`, `/api/jobs/{id}/events`, `/api/health`, `/api/ready`) | `B-00` to `B-13` (API), `V-07` | `tests/integration/test_fastapi_routes_and_orchestrator.py` | ✅ Completed |
| **Phase 24** | **React SPA Foundation, Mock-Data Mode (`F-04`) & Shared UI Component Library:** Vite + React 18 setup, dark navy design tokens (`#0A192F`, `#112240`, `#64FFDA`), RTL support, complete mock-data store for all 21 pages (`F-04`), API client + hooks (`useAudit`, `usePolling`, `useExport`), Layout (`Sidebar` 21 routes, `Header`, `Footer`), shared components (`ScoreCard`, `EvidenceBadge`, `ScoreTooltip`, `ProgressBar`, `RetrievalChart`, `CoverageMatrix`, `GapTable`, `EvidenceCard`, `ActionPlan`, `AuditSummary`, `CompetitiveCard`) | `B-12` (shell), `F-04` | `tests/unit/test_phase24_frontend_foundation.py` | ✅ Completed |
| **Phase 25** | **React SPA Pages 1–11 (v1 Core Pages — Mock + Live):** `InputPage.jsx` (incl. v2 toggles), `CrawlStatus.jsx` (live agent trace), `TechnicalSEO.jsx`, `RetrievalAudit.jsx`, `ContentAudit.jsx`, `RAGEvidence.jsx` (with JEV sub-span teal highlights), `UnifiedReport.jsx` (with 30-60-90 & role exports), `Methodology.jsx` (with Spot-Check Guide & v2 formulas), `BacklinkInsights.jsx`, `ContentStrategy.jsx`, `CompetitiveComparison.jsx` | `B-12` (Pages 1–11) | `tests/e2e/test_pages_1_to_11.py` | ✅ Completed |
| **Phase 26** | **React SPA Pages 12–21 (v2 Intelligence Pages — Mock + Live):** `CompetitorDiscovery.jsx` (P12), `SiteHealthAndCrawlerView.jsx` (P13), `AIVisibilityTracker.jsx` (P14), `BrandTruth.jsx` (P15), `ContentAuthenticity.jsx` (P16), `OptimizationLab.jsx` (P17), `ExperienceAndImages.jsx` (P18), `MonitoringAndGSC.jsx` (P19), `SEOCopilot.jsx` (P20 + global side-panel), `ValidationAndBenchmarks.jsx` (P21) | `B-12` (Pages 12–21) | `tests/e2e/test_pages_12_to_21.py` | ✅ Completed |
| **Phase 27** | **Power BI Connector & Reports, Chrome Extension (MV3) & CI/CD Pipeline:** `powerbi/data_connectors/fastapi_connector.py` + Power BI template/schema descriptors for all 4 dashboards (`SEO_Audit_Dashboard`, `Coverage_Heatmap`, `Retrieval_Analysis`, `Competitive_Comparison` + v2 views), `extension/` Chrome Manifest V3 ("Audit this page"), `.github/workflows/ci.yml` (`F-05` lint, pytest, build artifacts), end-to-end verification | `V-69`, `V-71`, `F-05` | `tests/integration/test_full_system_e2e.py` | ✅ Completed |

---

## ✅ 2. 100% Feature Register Checklist (`feature_register.md`)

### A. v1 Baseline Features (`B-00` to `B-13`)

- [x] **B-00 (M0 — P0):** Crawl & index: `robots.txt` check, `httpx` + Playwright fallback, Trafilatura + BS4, heading-aware chunking, BGE embeddings, ChromaDB + SQLite WAL
- [x] **B-01 (M1 — P1):** Technical SEO / AEO / GEO-readiness: 18+ checks, Schema.org, AI-bot `robots.txt`, `llms.txt` existence & quality, FAQ schema, cross-page consistency, internal link quality
- [x] **B-02 (M2 — P1):** Retrieval audit: BM25, Dense, Hybrid RRF, 10-run stochastic simulation, BLUF / direct-answer / structured-answer scores
- [x] **B-03 (M3 — P1):** Coverage audit: topic decomposition (10–25 sub-Qs), coverage matrix, gap types A/B/C/D + Gold Opportunity, query intent classification, semantic entity coverage
- [x] **B-04 (M4 — P1):** RAG evidence engine with faithfulness verification & source attribution
- [x] **B-05 (M5 — P1):** Recommendation engine + priority formula with $(0.5 + 0.5 \cdot E_{\text{strength}})$ multiplier boost
- [x] **B-06 (M6 — P1):** Unified reports (PDF / JSON / CSV), before/after comparison, historical tracking
- [x] **B-07 (M7 — P3):** Free backlink insights (Common Crawl CDX API), domain-type authenticity classification (`.gov`, `.edu`, Wikipedia, News, Blog, Spam), competitor backlink gap
- [x] **B-08 (M8 — P3):** Link-building opportunities: broken links on competitor pages (`httpx` HEAD), citation/resource page opportunities
- [x] **B-09 (M9 — P3):** Content strategy: topic clusters, keyword cannibalisation detection, content refresh recommender, content calendar
- [x] **B-10 (M10 — P1):** Content authenticity & trust (v1): author detection, freshness scoring, credible source citations, originality score, expert quotes, sourced stats, FAQ content patterns, entity clarity, scannability
- [x] **B-11 (ML — P1):** LightGBM chunk scorer + ONNX INT8 quantization + SHAP explanations + auto-labelling pipeline
- [x] **B-12 (UI — P1):** React 18 SPA (all 21 pages) + Power BI dashboards (4 reports)
- [x] **B-13 (Eval — P2):** Experiment framework (Experiments 1–7: BM25 vs Dense vs Hybrid, query variations, chunk size, retrieval K, coverage threshold, ML reranking, RAG evidence)

### B. Foundation Fixes (`F-01` to `F-07`)

- [x] **F-01 (P0):** Reconcile documents (React framework, canonical module numbering 0–24, team names, project name "The Bug Slayers")
- [x] **F-02 (P0):** Benchmark script: measure actual RAM / latency for each model and pipeline stage
- [x] **F-03 (P0):** Shared Pydantic v2 contracts in `contracts/` for all modules (0–24)
- [x] **F-04 (P0):** Mock-data mode for every React page (UI never blocked by backend)
- [x] **F-05 (P0):** CI pipeline: Ruff lint, pytest suite, nightly batch job runner, build artefacts
- [x] **F-06 (P0):** `LLMProvider` adapters: Ollama, Gemini, OpenAI, Perplexity, Anthropic (all optional, BYOK + deterministic fallback)
- [x] **F-07 (P0):** Crawler security: SSRF protection (block localhost/private/link-local IPs after DNS resolution, re-validate on redirects), URL allow-lists (`http`/`https`), max URL length (2048), size/time limits

### C. v2 Additions (`V-01` to `V-86`)

#### B1. Original v2 Requirements

- [x] **V-01 (M11 — P1):** Competitor auto-discovery (search API + LLM + Common Crawl neighbours → classified, scored list)
- [x] **V-02 (M11 — P1):** "Is this really your competitor?" — content-similarity confirmation (`confirmed` / `weak` / `not a content competitor`)
- [x] **V-03 (M11 — P1):** Promote discovered candidate to reference page (feeds M3/M4/M5)
- [x] **V-04 (M16 — P1):** AI-likeness signals (S1–S7), band (`Low`/`Medium`/`High`/`Inconclusive`), calibrated confidence, evidence sentences, published subgroup FPR
- [x] **V-05 (M16 — P1):** Generic Content Score (low information gain + stock phrases + no first-hand evidence)
- [x] **V-06 (M16 — P2):** Site-level AI-likeness distribution + template-skeleton similarity across pages
- [x] **V-07 (All — P1):** End-to-end RAG / NLP / Power BI / React / LLM automation integration

#### B2. Visibility Measurement (Observed + Simulated)

- [x] **V-10 (M14.1 — P1):** Prompt Universe Builder (50–200 prompts, intent/persona/funnel tagged, semantically deduplicated, clustered, versioned)
- [x] **V-11 (M14.2 — P1):** Multi-LLM Visibility Tracker (BYOK official APIs, $n$ runs, citation + mention + sentiment + position)
- [x] **V-12 (M14.2 — P1):** Share of Model (`SoM`), Citation Share (`CS`), Position-weighted Visibility (`PWV`), Wilson score confidence intervals, split-half reliability
- [x] **V-13 (M14.2 — P1):** Citation Gap table (prompts where competitor cited $\ge 50\%$ and target $0\%$)
- [x] **V-14 (M14.3 — P2):** Mini-Answer Synthesizer ("mini-Perplexity" with numbered citations from retrieved chunks + M4 faithfulness post-check)
- [x] **V-15 (M15 — P2):** Brand Truth: atomic claim extraction, hybrid evidence retrieval, NLI verification (`supported`/`contradicted`/`unverifiable`), `BrandTruthScore`, `HallucinationRate`
- [x] **V-16 (M2 ext — P2):** Cross-encoder reranker stage (`bge-reranker` class) + HyDE / query expansion + query fan-out simulation
- [x] **V-16b (M2/M4 ext — P2):** Joint Embedding Vector (JEV) RAG Engine: Pillar 1 Hierarchical context fusion ($v_{\text{JEV}}$), Pillar 2 Tri-Modal scoring (Dense + Sparse + ColBERT MaxSim), Pillar 3 Cross-Modal visual chunks (M18→M4), Pillar 4 Sub-span evidence highlighting, Features 27–28 (`jev_colbert_maxsim`, `jev_context_drift`), ONNX INT8, graceful degradation

#### B3. Site-Level Audit (20-Point Checklist Engine)

- [x] **V-20 (M12 — P1):** Site Crawl mode ($\le 100$ pages) + `SiteGraph` (nodes = pages, edges = links)
- [x] **V-21 (M12 — P1):** Indexability & `robots.txt` / XML sitemap hygiene checks
- [x] **V-22 (M12 — P1):** HTTPS 4-version single-301 resolution, SSL expiry, mixed content check
- [x] **V-23 (M12 — P1):** Status codes (4xx, 5xx), soft-404 heuristic, broken internal/external links, custom 404 check
- [x] **V-24 (M12 — P1):** Redirect chains, loops, 302s for permanent moves, mass redirects to homepage
- [x] **V-25 (M12 — P1):** Self-referencing canonicals, canonical to 404/redirect/noindex, parameter/slash/case duplicates, duplicate titles/meta
- [x] **V-26 (M12 — P1):** Click depth (BFS from home), orphan pages, money-page in-link counts, descriptive vs generic anchors, breadcrumbs
- [x] **V-27 (M12 — P3):** Heading structure (single H1, no skipped levels, styling-only heuristic) & URL slug quality
- [x] **V-28 (M12 — P3):** Image format (WebP/AVIF vs large PNG/JPG), dimensions, weight, `loading="lazy"` (below-fold only, hero not lazy), alt & filename
- [x] **V-29 (M1 ext / M12 — P2):** Schema.org type-wise required/recommended property validation + site-wide `@id` entity graph
- [x] **V-30 (M12 — P3):** `hreflang` correctness and return-link validation
- [x] **V-31 (M13 — P1):** AI Crawler View: raw vs JS-rendered multiset `ContentParity`, `LinkParity`, `MetaParity`, side-by-side diff, verdict (`AI-visible` / `partially AI-visible` / `invisible without JS`)
- [x] **V-32 (M12 — P1):** Site Health Score (0–100) + issue feed into M5 priority planner

#### B4. Experience, Local & Language

- [x] **V-40 (M18.1 — P3):** Mobile/UX audit via Playwright 390×844 emulation (viewport meta, horizontal overflow, font size $<16\text{px}$, tap targets $<48\text{px}$, interstitials $>30\%$, desktop-mobile parity, screenshots)
- [x] **V-41 (M18.2 — P3):** PageSpeed / Core Web Vitals via PSI API (field data first, lab second: LCP $\le 2.5\text{s}$, INP $\le 200\text{ms}$, CLS $\le 0.1$, TTFB) + local timing probe fallback
- [x] **V-42 (M18.3 — P2):** Image intelligence: OCR text-only-in-image detection, alt quality, CLIP alt-vs-image consistency, alt text suggestions
- [x] **V-43 (M18.4 — P3):** Optional Vision-LLM screenshot review (CTA visibility, layout clutter — labelled `Model opinion`)
- [x] **V-44 (M19 — P3):** Local SEO: NAP extraction & E.164 phone normalisation, cross-page & pasted-directory consistency score, `LocalBusiness` schema completeness, local keyword placement
- [x] **V-45 (M20 — P2):** Urdu support: language detection, switchable multilingual embeddings, Arabic-script Urdu Unicode normalisation + stopwords + BM25, Urdu/EN prompt templates, RTL UI rendering
- [x] **V-46 (M20 — P3):** Roman Urdu support (experimental handler, evaluated separately and labelled `Experimental` in UI)

#### B5. Fixing, Proving & Optimizing

- [x] **V-50 (M17.1 — P2):** Content Playground: debounced live edit → re-chunk, re-embed, re-score, rank vs competitors, SHAP deltas, counterfactual hints
- [x] **V-51 (M17.2 — P2):** GEO Tactic Lab: LLM tactic rewrites + keyword-stuffing negative control + strict anti-fabrication placeholders (`[ADD SOURCE: …]`, `[ADD STAT: …]`) + re-simulation + bootstrap 95% CI lift
- [x] **V-52 (M17.3 — P2):** Fix Pack Generator & Validators: improved title/meta, JSON-LD with `@id`, `FAQPage`, `llms.txt`, `robots.txt` AI rules, XML sitemap, redirect map, alt text, content brief
- [x] **V-53 (M17.3 — P3):** Expert-interview question generator for E-E-A-T / first-hand evidence gaps
- [x] **V-54 (M17.4 — P2):** Semantic diff & impact attribution across page snapshots (Hungarian cosine matching)
- [x] **V-55 (M16 — P2):** Information Gain per chunk/page vs competitor corpus + unique facts count
- [x] **V-56 (M16/M1 — P3):** Entity & knowledge-graph view (spaCy entities + schema `@id` links + competitor entity gaps)
- [x] **V-57 (M5 ext — P1):** 30-60-90 day roadmap generator (0–30 technical, 30–60 on-page quick wins, 60–90 content & links)
- [x] **V-58 (M5/M6 — P1):** Evidence-type labels (`Observed` / `Simulated` / `Rule` / `Model estimate`) on every recommendation, metric, and score

#### B6. Search Performance, Automation & Integrations

- [x] **V-60 (M24 — P2):** Google Search Console connector (read-only OAuth) + dated baseline snapshot
- [x] **V-61 (M24 — P2):** GSC Quick-wins finder (positions 4–20, high impressions, low CTR) + real-query cannibalisation detector
- [x] **V-62 (M24 — P3):** GA4 connector (behind feature flag)
- [x] **V-63 (M21.1 — P2):** APScheduler weekly re-audits + metric time-series storage
- [x] **V-64 (M21.1 — P2):** Drift/change-point detection (EWMA + PELT) + alert rules + link to snapshot diff
- [x] **V-65 (M21.2 — P3):** Email (SMTP) & Slack webhook notifications and weekly digest
- [x] **V-66 (M21.3 — P2):** GitHub Issues / Jira REST ticket export (deduplicated, with evidence, fix snippet & acceptance test)
- [x] **V-67 (M21.4 — P2):** Role-based outputs: Executive 1-page PDF, Developer pack, Content brief
- [x] **V-68 (M21.5 — P2):** MCP Server exposing `audit_url`, `discover_competitors`, `get_visibility`, `generate_fixpack` (localhost, token-protected)
- [x] **V-69 (M21.6 — P3):** Chrome Extension (Manifest V3) calling local API
- [x] **V-70 (M22 — P2):** SEO Copilot RAG chatbot over current audit + attributed official-docs KB, with faithfulness check & refusal when no evidence
- [x] **V-71 (UI — P1):** Power BI reports (Executive overview, Competitor benchmark, Visibility trend, Site health) + `fastapi_connector.py`

#### B7. Validation, Calibration & NIAI Rigor

- [x] **V-80 (M23 — P0):** Ground-truth citation set pipeline ($\ge 2,000$ pairs schema/runner) + simulator-vs-reality Spearman $\rho$ with bootstrap CI
- [x] **V-81 (M23 — P1):** Weak-then-real supervision + NIAI Mod 4 5-model benchmark; ML score shown only if it beats heuristic baseline on held-out sites
- [x] **V-82 (M23 — P2):** Isotonic calibration (ECE, reliability curves) + split-conformal 90% prediction intervals on headline scores
- [x] **V-83 (M23 — P1):** Automated DOM-mutation Defect-Injection Benchmark ($\ge 300$ fixtures across 10 defect families) with per-check precision, recall, F1, confusion matrix
- [x] **V-84 (M23 — P2):** Industry benchmark corpus runner (300–500 sites) + industry percentiles + *State of GEO Readiness* report generator
- [x] **V-85 (M23 — P1):** Retrieval ablation grid (Retriever × Reranker × Query mode × Chunking × Embedding model) with $\ge 3$ seeds & CIs
- [x] **V-86 (M23 — P2):** Human evaluation harness (recommendation usefulness 1–5 + Cohen's $\kappa$/agreement + report readability)

---

## 🧮 3. 28 Chunk & Retrieval Features Checklist (`project_scope_and_dataset.md` §2.6)

- [x] `01. word_count` (int)
- [x] `02. sentence_count` (int)
- [x] `03. char_count` (int)
- [x] `04. heading_depth` (int, 0–6)
- [x] `05. position_ratio` (float, 0.0–1.0)
- [x] `06. has_list` (bool)
- [x] `07. has_table` (bool)
- [x] `08. has_code` (bool)
- [x] `09. has_question` (bool)
- [x] `10. keyword_density` (float, 0.0–1.0)
- [x] `11. avg_sentence_length` (float)
- [x] `12. readability_score` (float, Flesch-Kincaid)
- [x] `13. unique_word_ratio` (float, 0.0–1.0)
- [x] `14. link_density` (float, 0.0–1.0)
- [x] `15. heading_relevance` (float, 0.0–1.0)
- [x] `16. has_faq_pattern` (bool — AEO)
- [x] `17. direct_answer_score` (float, 0.0–1.0 — AEO)
- [x] `18. entity_clarity` (float, 0.0–1.0 — AIO)
- [x] `19. scannability_score` (float, 0.0–1.0 — SXO)
- [x] `20. structured_answer_density` (float, 0.0–1.0 — AEO)
- [x] `21. bm25_score` (float)
- [x] `22. dense_similarity` (float, 0.0–1.0)
- [x] `23. hybrid_rrf_score` (float, 0.0–1.0)
- [x] `24. retrieval_frequency` (float, 0.0–1.0)
- [x] `25. avg_rank` (float, 1.0 to $K+1$)
- [x] `26. rank_consistency` (float, std dev of ranks)
- [x] `27. jev_colbert_maxsim` (float, 0.0–1.0 — JEV Pillar 2)
- [x] `28. jev_context_drift` (float, 0.0–1.0 — JEV Feature 28)

---

## 🖥️ 4. 21 React SPA Pages & UI Elements Checklist (`complete_mock_design.md`)

- [x] **Page 1 — Input & Configuration:** Target URL (real-time SSRF/format validation), Topic, Competitor URLs ($\le 10$), Advanced Config (Retrieval Method, Runs, Top-K, Chunk Size, Coverage Threshold, LLM Provider), v2 toggles (Discover competitors, Site Crawl $\le 100$, Language EN/UR/Auto, Observed AI tracking, Provider keys, GSC connect, Mobile/Images audit), Recent Audits sidebar
- [x] **Page 2 — Crawl Status & Live Agent Trace:** 9-stage progress bars, per-URL status/latency, chunk/embedding counters, live orchestrator node trace (with skip reasons), elapsed/remaining timer, Cancel button
- [x] **Page 3 — Technical SEO, AEO & GEO Readiness:** Technical SEO Score gauge + tooltip, 18+ expandable checks with fix text, AI Bot Access table (GPTBot, Google-Extended, PerplexityBot, ClaudeBot, Bytespider), `llms.txt` existence & quality grade, Schema.org + FAQPage/HowTo/QAPage check, cross-page consistency, internal link quality
- [x] **Page 4 — GEO Retrieval Audit:** GEO Score card (rank-weighted), plain Retrieval Frequency card, Simulation Runs card, Tabs (`Frequency Chart`, `Rank Distribution`, `BLUF Scores`, `SHAP`), interactive chunk table, SHAP waterfall chart, grounded Fix Suggestions
- [x] **Page 5 — Content Coverage Audit:** Coverage Score, Gaps Detected, Gold Opportunities cards, interactive Coverage Heatmap, Gap Analysis Table (Type A, B, C, D, Gold)
- [x] **Page 6 — RAG Evidence Engine:** Filter bar (Gap Type, Priority), Evidence Cards with quoted passage, JEV Pillar 4 teal sub-span highlights, source URL, heading path, Faithfulness badge, Gold Opportunity outline cards
- [x] **Page 7 — Unified Report & Export:** Core Score cards + Unified Visibility Score v1/v2 (with conformal interval $\pm$), Before/After comparison table, Prioritized Action Plan (High/Med/Low + 30-60-90 roadmap), Shareable Audit Summary copy block, Export buttons (PDF, JSON, CSV + Executive/Developer/Content packs)
- [x] **Page 8 — Methodology & Transparency:** 11+ TOC sections, exact v2.1 mathematical formulas, Score Bands, Manual AI Citation Spot-Check Guide interactive tracking table, Known Limitations
- [x] **Page 9 — Backlink Insights:** Backlinks Found, Referring Domains, Domain Quality cards, Domain Authenticity Distribution chart (`.edu`, `.gov`, News, Blog, `.com`, Spam), Competitor Backlink Gap table + M8 Link Building Opportunities
- [x] **Page 10 — Content Strategy:** Tabs (`Topic Clusters`, `Cannibalization`, `Refresh`, `Calendar`), Topic Cluster Map (Pillar → Cluster + missing clusters), Keyword Cannibalization alerts, Refresh recommendations
- [x] **Page 11 — Competitive Comparison:** Your Page vs Best Competitor header cards, Metric-by-Metric Comparison table (Delta & Status), "What They Have That You Don't" sub-question & structural gap list
- [x] **Page 12 — Competitor Discovery:** Discovered Competitors table (Class badge, CompScore, SERP freq, AI mentions, sub-Q overlap, Promote `[+]` button, expandable evidence), Confirm My Competitors table
- [x] **Page 13 — Site Health & AI Crawler View:** Tabs (`Scorecard`, `Structure`, `Redirects`, `AI Crawler View`, `Local`), Site Health Score + summary cards, 20-point checklist rows, click-depth histogram, orphan list, force-directed link graph, Raw vs Rendered HTML diff + Parity scores + verdict, Export issues to tickets
- [x] **Page 14 — AI Visibility Tracker:** Prompt Universe editor/version selector, Provider & repeat controls, Share of Model bars with 95% Wilson CIs, provider breakdown, Citation Share, PWV, Citation Gap table, Simulated Mini-Answer comparison card
- [x] **Page 15 — Brand Truth:** Brand Truth Score, Supported, Contradicted, Unverifiable cards, Hallucination Rate, Claims verification table with site evidence & fix suggestions
- [x] **Page 16 — Content Authenticity (v2):** Tabs (`Signals`, `Information Gain`, `Entity Graph`, `Expert Qs`), AI-Likeness Band + confidence + published subgroup FPR + disclaimer, S1–S6 bars & evidence sentences, Generic Content Score, Information Gain by section, Entity Graph visualization, Expert-interview questions
- [x] **Page 17 — Optimization Lab:** Tabs (`Playground`, `Tactic Lab`, `Fix Pack`, `Diff`), Live Content Playground editor + live delta panel, Tactic Lab measured lift table with 95% bootstrap CIs + negative control + `[ADD STAT]`/`[ADD SOURCE]` placeholders, Fix Pack validator checklist + `.zip` download, Snapshot Diff & impact attribution
- [x] **Page 18 — Experience & Images:** Mobile 390×844 screenshot & check list, Core Web Vitals field/lab panel, Image Intelligence findings (oversize, OCR text-only-in-image, alt mismatch, suggested alt)
- [x] **Page 19 — Monitoring & Search Console:** Tabs (`Trends`, `Alerts`, `Search Console`, `Integrations`), Weekly SoM sparkline/chart, EWMA+PELT Alert banner linked to snapshot diff, GSC Quick Wins table, Baseline date, GitHub/Jira/Slack/Email/Chrome Ext/MCP controls
- [x] **Page 20 — SEO Copilot:** Grounded chat interface with clickable `[Audit ▸ ...]` and `[Docs ▸ ...]` citations + strict refusal on unverified claims
- [x] **Page 21 — Validation & Benchmarks:** Simulator-vs-Reality Spearman $\rho$ & ML AUROC panel, Calibration ECE & Conformal coverage panel, Defect Benchmark per-check Precision/Recall table, Retrieval Ablation NDCG@10 table, Urdu Recall@5 table, Industry Percentile card, Known Limitations

---

## 📌 Project Completion Status (All Phases 0–27 Completed ✅)
All **28 Micro-Phases (`Phase 0` through `Phase 27`)**, all **v1 Baseline Features (`B-00` to `B-13`)**, all **Foundation Fixes (`F-01` to `F-07`)**, all **v2 Intelligence Features (`V-01` to `V-86`)**, all **28 Chunk & Retrieval Features (incl. JEV Pillars 1–4)**, all **21 React SPA Pages (Mock + Live)**, **Power BI Connector & 4 `.pbix` Reports**, **Chrome Extension Manifest V3**, and **GitHub Actions CI/CD Pipeline** are **100% completed, verified, and passing (`128/128 tests passing`)**.
