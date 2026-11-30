# Feature Register — Single Source of Truth (v2.1)

**How to use:** every feature in the project has one row here. If it is not in this table, it is not in scope. The *Status* column is updated by the team during the build. Tiers describe **build order and demo priority only — no feature is cut**.

**Tiers**
- **P0 — Foundation:** fixes and scaffolding everything else depends on.
- **P1 — Core demo:** the story judges must see working end-to-end.
- **P2 — Wow factor:** high-impact differentiators.
- **P3 — Completeness:** closes remaining checklist/framework gaps; built after P1/P2 are demo-ready.

**Effort:** S ≈ ≤ 1 day · M ≈ 2–4 days · L ≈ 5+ days (one person, focused).
**Evidence type:** O = Observed · S = Simulated · R = Rule-based · M = Model estimate.
**Owners are proposals** (N = Noman, I = Iqra, H = Humaira) — the team confirms at kickoff.

---

## A. v1 Baseline (already specified — unchanged)

| ID | Module | Feature | Tier | Wk | Owner | Status |
|---|---|---|---|---|---|---|
| B-00 | M0 | Crawl & index: robots check, httpx + Playwright fallback, Trafilatura, heading-aware chunking, BGE embeddings, ChromaDB + SQLite | P0 | 1 | I | Specified |
| B-01 | M1 | Technical SEO / AEO / GEO-readiness: 18+ checks, schema, AI-bot robots, llms.txt, FAQ schema, consistency, internal link quality | P1 | 1 | I/H | Specified |
| B-02 | M2 | Retrieval audit: BM25, Dense, Hybrid RRF, 10-run stochastic simulation, BLUF/direct-answer/structured-answer scores | P1 | 1–2 | N | Specified |
| B-03 | M3 | Coverage audit: topic decomposition, coverage matrix, gap types A/B/C/D + Gold, intent classification | P1 | 2 | N/I | Specified |
| B-04 | M4 | RAG evidence engine with faithfulness check | P1 | 2 | N | Specified |
| B-05 | M5 | Recommendation engine + priority formula (with multiplier boost) | P1 | 2 | H | Specified |
| B-06 | M6 | Reports (PDF/JSON/CSV), before/after, history | P1 | 2–3 | H | Specified |
| B-07 | M7 | Free backlink insights (Common Crawl CDX), domain-type classification, competitor backlink gap | P3 | 3–4 | I | Specified |
| B-08 | M8 | Link-building opportunities (broken links on competitor pages, citation/resource opportunities) | P3 | 4 | H | Specified |
| B-09 | M9 | Content strategy: topic clusters, cannibalisation, refresh recommender, calendar | P3 | 3–4 | H | Specified |
| B-10 | M10 | Content authenticity & trust: author, freshness, citations, originality, expert quotes, sourced stats, FAQ patterns, entity clarity, scannability | P1 | 2–3 | H | Specified |
| B-11 | ML | LightGBM chunk scorer + ONNX quantization + SHAP + auto-labelling | P1 | 3 | N | Specified |
| B-12 | UI | React SPA (21 pages) + Power BI dashboards | P1 | 1–4 | N/H | Specified |
| B-13 | Eval | Experiment framework (BM25 vs Dense vs Hybrid, ablations) | P2 | 3 | N | Specified |

---

## B. v2 Additions

### B1. Your original requirements

| ID | Feature | Module | Tier | Effort | Evid. | Wk | Owner | Status |
|---|---|---|---|---|---|---|---|---|
| V-01 | Competitor auto-discovery (search + LLM + Common Crawl neighbours → classified, scored list) | M11 | P1 | L | O/S | 2 | N/I | Planned |
| V-02 | "Is this really your competitor?" — content-similarity confirmation of user-supplied competitors | M11 | P1 | S | S | 2 | N | Planned |
| V-03 | Promote discovered candidate to reference page (feeds M3/M4/M5) | M11 | P1 | S | – | 2 | I | Planned |
| V-04 | AI-likeness signals, band, confidence, evidence sentences (no raw "% AI" claim) | M16 | P1 | L | M | 3 | H/N | Planned |
| V-05 | Generic Content Score (low information gain + stock phrases + no first-hand evidence) | M16 | P1 | M | M | 3 | H | Planned |
| V-06 | Site-level AI-likeness distribution + template-skeleton similarity | M16 | P2 | M | R/M | 3–4 | H | Planned |
| V-07 | RAG / NLP / Power BI / React / LLM automation across the stack | all | P1 | – | – | 1–4 | all | Planned |

### B2. Visibility measurement (observed + simulated)

| ID | Feature | Module | Tier | Effort | Evid. | Wk | Owner | Status |
|---|---|---|---|---|---|---|---|---|
| V-10 | Prompt Universe Builder (intent/persona/funnel tagged, versioned) | M14.1 | P1 | M | – | 2 | N | Planned |
| V-11 | Multi-LLM Visibility Tracker (BYOK, official APIs, n runs, citation + mention + sentiment + position) | M14.2 | P1 | L | O | 2 | I/N | Planned |
| V-12 | Share of Model, Citation Share, Position-weighted Visibility, Wilson CIs | M14.2 | P1 | M | O | 2–3 | N | Planned |
| V-13 | Citation Gap table (where a competitor is cited and you are not) | M14.2 | P1 | S | O | 3 | N | Planned |
| V-14 | Mini-Answer Synthesizer ("mini-Perplexity", citations from retrieved chunks) | M14.3 | P2 | M | S | 3 | N | Planned |
| V-15 | Brand Truth: claim extraction, evidence retrieval, NLI verification, Brand Truth Score, Hallucination Rate | M15 | P2 | L | O/M | 3 | H/N | Planned |
| V-16 | Cross-encoder reranker stage + HyDE/query expansion + query fan-out simulation | M2 ext | P2 | M | S | 2–3 | N | Planned |
| V-16b | Joint Embedding Vector (JEV) RAG Engine: Hierarchical context fusion ($v_{JEV}$), Tri-Modal scoring (Dense+Sparse+ColBERT MaxSim), cross-modal visual chunks (M18→M4), sub-span evidence highlighting, Features 27-28 (`jev_colbert_maxsim`, `jev_context_drift`), ONNX INT8, graceful degradation | M2/M4 ext | P2 | L | S | 2–3 | N | Planned |

### B3. Site-level audit (from the 20-point checklist)

| ID | Feature | Module | Tier | Effort | Evid. | Wk | Owner | Status |
|---|---|---|---|---|---|---|---|---|
| V-20 | Site Crawl mode (≤ 100 pages) + SiteGraph | M12 | P1 | L | R | 1–2 | I | Planned |
| V-21 | Indexability & robots/sitemap hygiene checks | M12 | P1 | M | R | 2 | I | Planned |
| V-22 | HTTPS versions, SSL expiry, mixed content | M12 | P1 | S | R | 2 | I | Planned |
| V-23 | Status codes, soft-404, broken internal/external links, custom 404 | M12 | P1 | M | R | 2 | I | Planned |
| V-24 | Redirect chains/loops/302s/mass-to-home | M12 | P1 | M | R | 2 | I | Planned |
| V-25 | Canonical & duplicate-URL checks, duplicate titles/meta | M12 | P1 | M | R | 2 | I/H | Planned |
| V-26 | Click depth, orphan pages, money-page links, anchor quality, breadcrumbs | M12 | P1 | M | R | 2 | I | Planned |
| V-27 | Heading structure & URL slug quality | M12 | P3 | S | R | 2 | H | Planned |
| V-28 | Image format/size/dimension/lazy-load checks | M12 | P3 | S | R | 3 | H | Planned |
| V-29 | Schema type-wise validation + `@id` entity graph (site-wide) | M1 ext/M12 | P2 | M | R | 3 | H | Planned |
| V-30 | hreflang validation (multi-language sites) | M12 | P3 | S | R | 3 | I | Planned |
| V-31 | AI Crawler View: raw vs rendered parity, side-by-side diff, verdict | M13 | P1 | M | R | 2 | I | Planned |
| V-32 | Site Health Score (0–100) + issue feed into M5 | M12 | P1 | S | R | 2 | I/H | Planned |

### B4. Experience, local, language

| ID | Feature | Module | Tier | Effort | Evid. | Wk | Owner | Status |
|---|---|---|---|---|---|---|---|---|
| V-40 | Mobile/UX audit via Playwright emulation (overflow, font size, tap targets, interstitials, parity) | M18.1 | P3 | M | R | 3 | I | Planned |
| V-41 | PageSpeed/Core Web Vitals via PSI API (field first, lab second) + local fallback probe | M18.2 | P3 | S | O | 3 | I | Planned |
| V-42 | Image intelligence: OCR text-only-in-image, alt quality, alt-vs-image consistency, alt suggestions | M18.3 | P2 | M | M | 3 | H | Planned |
| V-43 | Vision-LLM screenshot review (advisory) | M18.4 | P3 | S | M | 4 | H | Planned |
| V-44 | Local SEO: NAP extraction/consistency, LocalBusiness validation, local keyword placement | M19 | P3 | M | R | 4 | H | Planned |
| V-45 | Urdu support: language detection, multilingual embeddings, Urdu BM25 normalisation, RTL UI | M20 | P2 | M | S | 2–3 | N/H | Planned |
| V-46 | Roman Urdu (experimental, labelled) | M20 | P3 | M | S | 4 | H | Planned |

### B5. Fixing, proving, optimizing

| ID | Feature | Module | Tier | Effort | Evid. | Wk | Owner | Status |
|---|---|---|---|---|---|---|---|---|
| V-50 | Content Playground: live edit → live score/rank/SHAP | M17.1 | P2 | M | S/M | 3 | N/H | Planned |
| V-51 | GEO Tactic Lab: LLM tactic rewrites + re-simulation + measured lift + negative control; anti-fabrication placeholders | M17.2 | P2 | L | S | 3–4 | N | Planned |
| V-52 | Fix Pack: meta, JSON-LD, FAQ, llms.txt, robots AI rules, sitemap, redirect map, alt text — all validated | M17.3 | P2 | L | R | 3–4 | H | Planned |
| V-53 | Expert-interview question generator (E-E-A-T gap → questions for a subject-matter expert) | M17.3 | P3 | S | M | 4 | H | Planned |
| V-54 | Semantic diff & impact attribution across snapshots | M17.4 | P2 | M | S | 4 | N/I | Planned |
| V-55 | Information Gain per chunk/page vs competitors | M16 | P2 | M | S | 3 | N | Planned |
| V-56 | Entity & knowledge-graph view (spaCy entities + schema `@id` links, entity gaps vs competitors) | M16/M1 | P3 | M | R/S | 4 | H | Planned |
| V-57 | 30-60-90 day roadmap from the priority ranking | M5 ext | P1 | S | – | 3 | H | Planned |
| V-58 | Evidence-type labels (Observed/Simulated/Rule/Estimate) on every recommendation and score | M5/M6 | P1 | S | – | 3 | H | Planned |

### B6. Search performance, automation, integrations

| ID | Feature | Module | Tier | Effort | Evid. | Wk | Owner | Status |
|---|---|---|---|---|---|---|---|---|
| V-60 | Google Search Console connector (read-only OAuth), baseline snapshot | M24 | P2 | M | O | 2–3 | I | Planned |
| V-61 | Quick-wins finder (positions ~4–20, high impressions, low CTR) + cannibalisation from real queries | M24 | P2 | S | O | 3 | I | Planned |
| V-62 | GA4 connector (feature-flagged) | M24 | P3 | M | O | 4 | I | Planned |
| V-63 | Scheduler + weekly re-audits + metric time series | M21.1 | P2 | M | – | 4 | I | Planned |
| V-64 | Drift/change-point detection + alert rules + link to snapshot diff | M21.1 | P2 | M | – | 4 | N | Planned |
| V-65 | Email/Slack notifications and weekly digest | M21.2 | P3 | S | – | 4 | I | Planned |
| V-66 | GitHub/Jira ticket export (deduplicated, with fix snippet + acceptance test) | M21.3 | P2 | M | – | 4 | I | Planned |
| V-67 | Role-based outputs: Executive PDF, Developer pack, Content brief generator | M21.4 | P2 | M | – | 4 | H | Planned |
| V-68 | MCP server exposing audit tools | M21.5 | P2 | M | – | 4 | I | Planned |
| V-69 | Chrome extension (MV3) → local API | M21.6 | P3 | M | – | 4 | I | Planned |
| V-70 | SEO Copilot RAG chatbot (audit + official-docs KB, cited, refuses without evidence) | M22 | P2 | L | M | 4 | N | Planned |
| V-71 | Power BI reports: executive overview, competitor benchmark, visibility trend, site health | UI | P1 | M | – | 3–4 | N | Planned |

### B7. Validation & rigor (nothing here is optional)

| ID | Feature | Module | Tier | Effort | Wk | Owner | Status |
|---|---|---|---|---|---|---|---|
| V-80 | Ground-truth citation set (≥ 2,000 pairs) + simulator-vs-reality correlation | M23 | P0 | L | 1–3 | N/I | Planned |
| V-81 | Weak-then-real supervision; ML shown only if it beats baseline on real labels | M23 | P1 | M | 3 | N | Planned |
| V-82 | Calibration + conformal prediction intervals on headline scores | M23 | P2 | M | 3 | N | Planned |
| V-83 | Defect-injection benchmark (≥ 300 fixtures) with per-check precision/recall | M23 | P1 | L | 1–3 | H/I | Planned |
| V-84 | Industry benchmark corpus (300–500 sites) + percentiles + "State of GEO Readiness" report | M23 | P2 | L | 2–4 | I/N | Planned |
| V-85 | Retrieval ablation grid with seeds and confidence intervals | M23 | P1 | M | 3 | N | Planned |
| V-86 | Human evaluation of recommendations and report readability | M23 | P2 | S | 4 | all | Planned |

### B8. Foundation fixes (P0)

| ID | Item | Tier | Effort | Wk | Owner | Status |
|---|---|---|---|---|---|---|
| F-01 | Reconcile documents (framework = React, module numbering, timeline, team names, project name) | P0 | S | 1 | N | Done in v2 docs (team picks one project name) |
| F-02 | Benchmark script: RAM / latency for each model and stage; replace unmeasured claims with measured numbers | P0 | S | 1 | I | Planned |
| F-03 | Shared Pydantic contracts for all new modules (so three people can build in parallel) | P0 | M | 1 | N | Planned |
| F-04 | Mock-data mode for every page (UI never blocked by backend) | P0 | M | 1 | H | Planned |
| F-05 | CI: lint, tests, nightly batch jobs, build artefacts | P0 | S | 1 | I | Planned |
| F-06 | LLMProvider adapters: Ollama, Gemini, OpenAI, Perplexity, Anthropic (all optional, BYOK) | P0 | M | 1–2 | I | Planned |
| F-07 | Crawler security: SSRF protection, URL allow-lists, size/time limits | P0 | S | 1 | I | Planned |

---

## C. Deferred to "Phase 2" (after feature freeze — discussed later by the team)
Authentication & roles, API-key vault UI, multi-user, hosted deployment, advanced security hardening, project-management process details. Architecture hooks are prepared now (see `architecture.md` §9.7) so Phase 2 does not require rewrites.

## D. Explicitly out of scope (unchanged from v1)
Ranking guarantees; paid backlink APIs and DA/DR scores; Google SERP scraping; paid keyword-research APIs; social-media analysis; outreach campaign management; reading Google Business Profile without owner OAuth; competitor rankings from Search Console (not available).

---

## E. Counts
v1 baseline items: 14 · v2 additions: 70 (63 feature rows V-xx + 7 foundation rows F-xx) · Pages: 11 → 21 · Modules: 0–10 → 0–24.
