# v2 Extension Modules — Specification (Modules 11–24 + Extensions to Modules 1, 2, 5)

> **Status:** Approved direction. Nothing from v1 (Modules 0–10, 11 pages, ML scorer, RAG evidence) is removed. This document specifies everything **added** in v2.
> **Canonical module numbering:** Modules 0–10 as defined in `project_scope_and_dataset.md` §1.3; Modules 11–24 as defined here. (Section numbers inside `methodology.md` are local to that file.)
> **Conventions:** *Observed* = measured from a real external system (a real LLM API, Search Console, PageSpeed). *Simulated* = produced by our local retrieval simulator. The UI and every report must label which one a number is.

---

## 0. How v2 Fits Together

```
                           ┌────────────────────────────┐
   User input ───────────▶ │  AUDIT ORCHESTRATOR (agent) │ ◀── Scheduler (M21) / MCP (M21) / Chrome ext (M21)
                           └─────────────┬──────────────┘
        ┌──────────────┬────────────────┼───────────────────┬──────────────────┐
        ▼              ▼                ▼                   ▼                  ▼
   M11 Competitor   M0 Crawl +      M12 Site Crawl     M14 AI Visibility   M24 GSC / PSI
   Discovery        M13 AI-Crawler  (20-point health)  Tracker (observed)  Connector
        │           View                 │                   │                  │
        └──────────────┴───────┬────────┴───────────────────┴──────────────────┘
                               ▼
        M1 Tech/AEO/AIO ─ M2 Retrieval (+rerank) ─ M3 Coverage ─ M4 RAG Evidence
        M10/M16 Authenticity + AI-likeness + Information Gain ─ M15 Brand Truth
        M18 UX/Image ─ M19 Local ─ M20 Multilingual
                               ▼
        M5 Recommendations (+30-60-90) ─ M17 Optimization Lab (Playground, Tactic Lab, Fix Pack)
                               ▼
        M6 Reports ─ M21 Role-based outputs ─ M22 SEO Copilot ─ Power BI ─ M23 Validation & Benchmarks
```

---

## Module 11 — Competitor Discovery Agent

**Purpose:** Find the user's real competitors when the user does not know them, and verify user-supplied competitors by content similarity.

**Inputs:** Target URL (+ optional topic, country/language, user-supplied competitor URLs).

**Pipeline**
1. **Profile the target:** crawl target (M0), extract topic, entities (spaCy), top sub-questions (M3), and a *target centroid* (mean of chunk embeddings).
2. **Generate discovery queries (10–20):** LLM (or deterministic templates when no LLM) produces commercial, informational and comparison queries ("best X for Y", "X alternatives", "X vs Y", "X in <city>").
3. **Gather candidates from multiple sources** (each source is optional and degrades gracefully):
   - A web-search API (user-supplied key or free tier; verify current terms and quotas before relying on one).
   - LLM "who are the top providers of …" answers via official APIs (BYOK) — never by scraping a chat UI.
   - Domains that appear in the target's own outbound links and in Common Crawl neighbours (Module 7 data).
4. **Normalise to domains/pages**, drop the target itself, dedupe, and **classify** each candidate: `direct_competitor`, `content_competitor`, `serp_aggregator` (Reddit/Quora/marketplaces), `authority_reference` (Wikipedia/.gov/.edu/news), `unrelated`.
5. **Crawl top candidates** (cap 25) with M0, embed, then compute the **Competitor Score** (see `methodology.md` §6).
6. **Return a ranked list** with evidence: which queries surfaced it, which AI answers mentioned it, and the overlapping sub-questions. The user can promote any candidate to a *reference page* with one click; promoted pages feed M3/M4/M5 exactly like user-supplied references.

**Confirm-your-competitor mode:** if the user supplied competitor URLs, M11 reports whether each is truly a content competitor (score ≥ threshold) or only nominally one.

**Outputs:** `CompetitorCandidate[]` with score, class, evidence, sources. **UI:** Page 12. **API:** `POST /api/competitors/discover`, `POST /api/competitors/{id}/promote`.

**Acceptance criteria:** (a) on 10 seed sites with known competitors, ≥ 60% of the top-5 discovered domains are judged relevant by two team members; (b) works with zero API keys (templates + Common Crawl + user list) in a clearly labelled "limited" mode; (c) every candidate shows its evidence trail.

**Owner (proposed):** Noman (agent + scoring), Iqra (search/crawl connectors).

---

## Module 12 — Site Crawl & Site-Level Health (20-Point Checklist Engine)

**Purpose:** Close the gap between the page-level audit and a full site audit. Covers checklist points 01–08, 10, 11, 14, 15 (site part).

**Mode:** *Site Crawl* (new input option): crawl from the homepage and/or the sitemap, up to **100 pages** (configurable), respecting robots.txt, rate limits and depth limits.

**Checks (each returns pass / warn / fail + evidence + fix text)**

| Group | Checks |
|---|---|
| Indexability | robots.txt returns 200; no `Disallow: /`; CSS/JS not blocked; sitemap exists, is declared in robots.txt, contains only 200 + indexable + canonical URLs; `noindex` pages in sitemap; indexable-vs-sitemap mismatch |
| HTTPS & versions | All four versions (`http`, `http://www`, `https`, `https://www`) resolve to one URL via a single 301; valid SSL (expiry date); mixed content (http assets on https pages) |
| Status codes | Internal links to 4xx; 5xx; soft-404 heuristic (200 with "not found" template / near-empty body); custom 404 page returns real 404; broken external links |
| Redirects | Chains (A→B→C), loops, 302 used for permanent moves, mass redirects to homepage, internal links pointing at redirected URLs |
| Canonicals & duplicates | Self-referencing canonical; canonical pointing to 404/redirect/noindex; parameter and trailing-slash/case variants; duplicate title/meta across pages |
| Structure | Click depth (BFS from homepage); orphan pages (in sitemap but zero internal in-links); money-page in-link counts; descriptive vs generic anchors; breadcrumb presence |
| Headings & slugs | One H1; no skipped levels; headings used for styling only (heuristic); slug length, lowercase, hyphens, stop-word/param noise |
| Images | Format (WebP/AVIF vs large PNG/JPG), declared vs natural dimensions, estimated weight, `loading="lazy"` on below-fold only (hero not lazy), descriptive alt and file name |
| Schema (site-wide) | Organization/LocalBusiness present on home; page-type schema present (Article/Product/Service/BreadcrumbList); schema content matches visible text; validation against schema.org types and required properties |
| i18n | `hreflang` correctness and return links (only when multi-language is detected) |

**Output:** `SiteGraph` (nodes = pages, edges = links), per-check results, **Site Health Score (0–100)**, and an issue list that feeds M5 (Priority = Severity × Importance × Evidence ÷ Effort).

**UI:** Page 13 (health scorecard, click-depth histogram, orphan list, redirect-chain table, force-directed link graph). **API:** `POST /api/sitecrawl`, `GET /api/sitecrawl/{id}/graph`.

**Acceptance criteria:** crawl of a 100-page test site finishes in ≤ 5 minutes on a laptop; detection recall ≥ 0.9 and precision ≥ 0.9 on the defect-injection benchmark (M23) for each deterministic check.

**Owner:** Iqra (crawl, graph, checks), Humaira (schema/heading/image rules).

---

## Module 13 — AI Crawler View (Raw vs Rendered HTML)

**Purpose:** Most AI crawlers fetch raw HTML and do not execute JavaScript. Show the user exactly what an AI crawler sees.

**Method:** Fetch each page twice — (a) **raw** via httpx, (b) **rendered** via Playwright. Extract main content, links, headings, meta tags and JSON-LD from both, then compute **parity** (see `methodology.md` §8).

**Outputs:** Content Parity Ratio, Link Parity, Meta/Schema Parity, a side-by-side diff (green = in both, red = rendered-only, i.e. invisible to AI crawlers), and a verdict: `AI-visible`, `partially AI-visible`, `invisible without JS`. Recommends SSR/static rendering or prerendering when parity is low.

**UI:** Page 13 tab "AI Crawler View". **API:** `GET /api/pages/{id}/render-diff`.

**Acceptance criteria:** correctly flags a known client-side-rendered SPA fixture as `invisible without JS` and a static fixture as `AI-visible`.

**Owner:** Iqra.

---

## Module 14 — AI Visibility Tracker (Observed) + Mini-Answer Synthesizer (Simulated)

**Purpose:** Measure — not just simulate — whether AI assistants mention and cite the brand, and compare with competitors.

**14.1 Prompt Universe Builder**
- Generates 50–200 realistic prompts from the topic, entities, sub-questions (M3) and discovery queries (M11), tagged by **intent** (informational / comparison / transactional / local), **persona** (beginner / buyer / expert) and **funnel stage**.
- Deduplicates semantically, clusters, and ranks by estimated importance. The set is editable and saved as a versioned `PromptSet`.

**14.2 Multi-LLM Tracker (observed)**
- Runs the prompts against configured providers: local Ollama (free), Gemini free tier, OpenAI, Perplexity, Anthropic — **bring-your-own-key**, official APIs only, per-provider rate limiting and caching, run count `n` per prompt to capture non-determinism.
- For every answer stores: raw text, cited URLs (when the provider returns them), mentioned brands/domains (NER + domain matching), position of first mention, sentiment (local classifier), and provider/model/version/timestamp.
- Computes **Share of Model (SoM)**, **Citation Share**, **Position-weighted Visibility**, **Citation Gap** (prompts where a competitor is cited and the user is not) with Wilson confidence intervals (see `methodology.md` §9).

**14.3 Mini-Answer Synthesizer (simulated "mini-Perplexity")**
- For any prompt, runs our retrieval stack (BM25 → dense → RRF → optional cross-encoder rerank) over the target + competitor chunk pool, then asks a local/LLM generator to answer **using only retrieved chunks, with numbered citations**. Shows which source "wins" the citation. Always labelled *Simulated*.

**UI:** Page 14 (SoM bars per provider, citation-gap table, prompt explorer, side-by-side Observed vs Simulated). **API:** `POST /api/visibility/run`, `GET /api/visibility/{id}`, `POST /api/answer/synthesize`.

**Constraints:** no scraping of ChatGPT/Gemini/Perplexity web UIs (Terms of Service); API quotas and prices change — keep providers pluggable behind `LLMProvider`. If no keys exist, M14 runs only the simulator and the UI says so.

**Acceptance criteria:** reproducible run (seeded prompts, cached answers); SoM table for ≥ 3 brands × ≥ 2 providers; ≥ 50 prompts per run completes within the provider's rate limits with resumable job state.

**Owner:** Noman (prompt universe, metrics, synthesizer), Iqra (provider adapters, caching, job queue).

---

## Module 15 — Brand Truth (Hallucination & Fact Consistency)

**Purpose:** Check whether what AI systems say about the brand is true, using the brand's own pages as ground truth.

**Pipeline**
1. Take brand-focused answers from M14 (prompts such as "What is <Brand>?", "Where is <Brand> located?", "What does <Brand> charge?").
2. **Claim extraction:** split answers into atomic, checkable claims (LLM or sentence-level rules for fallback).
3. **Evidence retrieval:** hybrid search (M2) over the brand's crawled chunks (+ schema facts: address, phone, founding date, pricing).
4. **Verification:** a small NLI cross-encoder (entailment / contradiction / neutral) per claim–evidence pair; fallback: lexical overlap + numeric/entity matching.
5. **Label** each claim: `supported`, `contradicted`, `unverifiable`.
6. **Brand Truth Score** and **Hallucination Rate** (see `methodology.md` §10). Contradicted claims become high-priority fixes (e.g., "AI says you are in Karachi; your site says Lahore → make location explicit in schema + About page").

**Honesty rule:** `unverifiable` ≠ `false`. The UI shows all three counts and never reports a single "accuracy %" without them.

**UI:** Page 15. **API:** `POST /api/brandtruth/run`.

**Acceptance criteria:** on a hand-labelled set of 100 claims, macro-F1 ≥ 0.75 for supported/contradicted/unverifiable (report actual numbers, even if lower).

**Owner:** Humaira (claim extraction, NLI), Noman (integration with M14).

---

## Module 16 — Content Authenticity v2: AI-Likeness, Generic Content Score, Information Gain (extends Module 10)

**Purpose:** Answer "how AI-written is this site?" **honestly**, and — more usefully — "how generic is it?".

**What we will NOT claim:** a single "X% of this site is AI" truth. No detector is reliable enough, and detectors are known to be biased against non-native English writers. The product reports **signals, a band, a confidence, and evidence sentences**.

**Signals (all local, free)**
| ID | Signal | Notes |
|---|---|---|
| S1 | Perplexity under a small local language model | low = more predictable text |
| S2 | Burstiness (variance of sentence length and per-sentence perplexity) | humans tend to vary more |
| S3 | Lexical diversity & n-gram repetition | |
| S4 | Stock-phrase / "AI-slop" lexicon density | editable lexicon, versioned |
| S5 | Template skeleton similarity across pages of the same site | detects mass-produced pages |
| S6 | First-hand evidence absence | no original images/data, quotes, first-person experience statements, named author |
| S7 | Information Gain (below) | novelty versus references |

**Outputs**
- **AI-Likeness Band:** `Low / Medium / High / Inconclusive`, with a **confidence** and the top evidence sentences per signal. Calibrated on a team-built labelled set (human vs LLM text, including non-native-English and Urdu samples). The report states the measured false-positive rate on human text.
- **Site-level view:** distribution of bands across crawled pages (M12) and the share of pages with template-skeleton similarity above threshold.
- **Information Gain:** novelty of each chunk versus the reference/competitor corpus (see `methodology.md` §11).
- **Generic Content Score:** combines low information gain, high stock-phrase density and absent first-hand evidence. This — not "AI-ness" — drives recommendations (add original data, quotes, case studies, named authors).

- **Entity & Knowledge-Graph view:** spaCy entities plus schema `@id` links drawn as a graph; highlights entities that competitors define clearly and the target does not (entity gaps) and entities named but never defined (ties to Entity Clarity in M10).
- **Expert-interview question generator:** when first-hand evidence is absent (S6), generates targeted questions for a subject-matter expert (Fix Pack content item, see M17.3).

**UI:** Page 16. **API:** `POST /api/authenticity/run`.

**Acceptance criteria:** report AUROC and false-positive rate on the labelled set; `Inconclusive` is returned when text is shorter than a minimum length or the language is unsupported.

**Owner:** Humaira (signals, lexicon, labelled set), Noman (calibration).

---

## Module 17 — Optimization Lab (Content Playground, GEO Tactic Lab, Fix Pack, Impact Attribution)

**Purpose:** Turn findings into fixes — and *prove* the fixes work by re-measuring.

**17.1 Content Playground (live what-if)**
- An in-browser editor for any chunk/section. On every pause in typing (debounced), the backend re-chunks, re-embeds and re-scores the edited text against the reference pool: retrieval frequency, rank vs competitors, structural features, and SHAP deltas.
- Shows a live "before → after" for each query variation. Target latency ≤ 1.5 s for a single chunk on a warm model.
- Counterfactual hints: "shorten sentences to ≤ 22 words → expected +0.08 score" (derived from the scorer, labelled *model estimate*).

**17.2 GEO Tactic Lab (closed loop)**
- Applies a fixed tactic set to a weak chunk via the LLM: cite credible sources, add statistics, add expert quotations, simplify language, improve fluency, add definitions, restructure as list/table/FAQ, answer-first rewrite, plus a **negative control** (keyword stuffing).
- **Anti-fabrication rule:** the generator may never invent facts, numbers, quotes or sources. Where a tactic needs one it must insert a visible placeholder (`[ADD SOURCE: …]`, `[ADD STAT: …]`) for the human to fill. Rewrites containing numbers/quotes not present in the original or in retrieved evidence are rejected automatically.
- Re-runs the stochastic simulation after each tactic and reports **measured lift** (Δ retrieval frequency with bootstrap confidence interval), then ranks tactics for *this* page.

**17.3 Fix Pack Generator**
Downloadable bundle of validated artifacts: improved title/meta options, JSON-LD (Organization/LocalBusiness/Article/Product/FAQPage/BreadcrumbList as applicable, with `@id` entity graph), `llms.txt`, robots.txt AI-bot rules, a clean sitemap, redirect map (`.htaccess`/nginx snippets), image alt-text suggestions, an expert-interview question list for E-E-A-T gaps, and a content brief (headings, questions to answer, evidence to add). Every artifact passes a validator before it is offered (JSON-LD against schema.org vocabulary and required properties; XML well-formedness; length limits).

**17.4 Semantic Diff & Impact Attribution**
Stores page snapshots; aligns old/new chunks by embedding similarity; reports per-chunk Δscore and attributes overall score change to concrete edits ("Added FAQ block → +6 retrieval; removed intro paragraph → −2").

**UI:** Page 17. **API:** `POST /api/lab/playground`, `POST /api/lab/tactics`, `POST /api/fixpack`, `GET /api/pages/{id}/diff`.

**Acceptance criteria:** tactic experiments are reproducible (fixed seeds); placeholders appear instead of invented facts in 100% of test rewrites; every Fix Pack artifact validates.

**Owner:** Noman (lab, attribution), Humaira (fix generators/validators), Iqra (snapshot storage).

---

## Module 18 — Experience & Visual Audit (Mobile, Speed, Image Intelligence)

**Purpose:** Cover checklist points 08, 09, 10 without Lighthouse infrastructure.

**18.1 Mobile / UX (Playwright, 390×844 emulation):** viewport meta present; horizontal overflow; computed body font-size (< 16 px flagged); tap-target size and spacing (< ~48 px flagged); full-screen interstitial/pop-up detection (fixed elements covering > 30% of viewport after load); same-content-as-desktop parity (headings, links, schema). Captures desktop + mobile screenshots.
**18.2 Speed / Core Web Vitals:** call the PageSpeed Insights API (free key; verify quotas) and show **field data first**, lab data second; LCP ≤ 2.5 s, INP ≤ 200 ms, CLS ≤ 0.1; TTFB. Falls back to a simple local timing probe (TTFB, transfer size, request count) when no key exists, labelled "limited".
**18.3 Image intelligence:** OCR (Tesseract/EasyOCR) on above-the-fold and large images to find **text that exists only inside images** (invisible to crawlers and AI); alt-text quality; alt-vs-image consistency via a vision-language/CLIP similarity score; suggested alt text; format/size/dimension checks (shared with M12).
**18.4 Optional vision-LLM review:** screenshot + rubric (is the CTA visible above the fold? is the layout cluttered?) — advisory, labelled *model opinion*.

**UI:** Page 18. **API:** `POST /api/experience/run`.

**Acceptance criteria:** correctly flags fixtures with horizontal overflow, 10-px text, a full-screen pop-up, and a text-only-in-image banner.

**Owner:** Iqra (Playwright, PSI), Humaira (OCR/vision, rules).

---

## Module 19 — Local SEO & NAP Consistency

**Purpose:** Cover checklist point 18 for local businesses.
- Extract **NAP** (name, address, phone) from visible text, `LocalBusiness` schema, footer/contact pages (NER + regex; phone normalisation with a phone-number library).
- Score consistency across the site's pages and across **user-supplied directory/listing URLs or pasted listings** (Google Business Profile data cannot be read without the owner's OAuth, so v2 accepts a manual export/paste).
- Validate `LocalBusiness` schema completeness (hours, geo, sameAs, area served); check city/location keywords in title/H1/text on local pages.
- Output: NAP Consistency Score, mismatch table (which field differs where), local schema errors, review-process checklist (manual items).

**UI:** panel on Page 13 + Page 18. **API:** `POST /api/local/run`. **Owner:** Humaira.

---

## Module 20 — Multilingual Support (Urdu, Roman Urdu, English)

**Purpose:** Remove the "English only" limit and serve the Pakistani market.
- **Language detection** per page/chunk.
- **Embeddings:** switchable multilingual model (e.g., a multilingual-e5 or BGE-M3 class model; chosen by benchmark in Week 1), with `bge-small-en` kept as the default for English-only audits.
- **BM25 for Arabic-script Urdu:** Unicode normalisation (letter variants, diacritics), Urdu stop-word list, sensible tokenisation.
- **Roman Urdu:** *experimental* — spelling variants make lexical matching unreliable; evaluated separately and labelled "experimental" in the UI.
- **Prompt Universe / query templates** in Urdu and English; RTL rendering in the React UI.
- Evaluation: a small Urdu retrieval test set (≥ 100 query–passage pairs) built by the team; report Recall@5 for each embedding model.

**UI:** language selector on Page 1; RTL support on all result pages. **Owner:** Noman (models/eval), Humaira (Urdu text handling).

---

## Module 21 — Monitoring, Automation & Integrations

**21.1 Scheduler & monitoring:** weekly (configurable) re-audits via APScheduler (n8n optional); metric time series; **drift/change-point detection** (EWMA control charts + PELT change-point) and alert rules ("visibility share dropped > 10 points"). Each alert links to the snapshot diff (M17.4) explaining likely causes.
**21.2 Notifications:** email and Slack webhooks (optional), daily/weekly digest.
**21.3 Ticket export:** auto-create GitHub Issues or Jira tickets with problem, evidence, fix snippet and acceptance test; one ticket per grouped issue, deduplicated.
**21.4 Role-based outputs:** *Executive* (1-page PDF, plain language), *Developer* (tickets + code snippets + validators), *Content* (content brief + gap list + tactic ranking).
**21.5 MCP server:** expose the engine as MCP tools (`audit_url`, `discover_competitors`, `get_visibility`, `generate_fixpack`) so any MCP-capable assistant can drive it. Local-only by default, token-protected.
**21.6 Chrome extension (Manifest V3):** "Audit this page" button calling the local API; shows the three core scores and a link to the full report.

**UI:** Page 19 (monitoring), settings pages. **API:** `/api/monitors/*`, `/api/integrations/*`, MCP endpoint. **Owner:** Iqra (scheduler, MCP, integrations), Humaira (role-based reports), Noman (drift detection).

---

## Module 22 — SEO Copilot (RAG Chatbot)

**Purpose:** Ask questions about the audit in natural language and get grounded answers.
- **Knowledge sources:** (1) the current audit's results and crawled content; (2) a curated knowledge base of **official documentation** (search-engine documentation, schema.org, web performance guidance) ingested with attribution and refreshed manually. Third-party social posts and paywalled content are not ingested.
- **Behaviour:** answers cite the exact audit item or documentation passage; says "I don't have evidence for that" instead of guessing; can open the relevant page/tab; can explain any score using the Methodology page.
- **Safety:** reuses M4's faithfulness check; no actions (no writes) in v2.

**UI:** Page 20 (side-panel chat on every page). **API:** `POST /api/copilot/chat`. **Owner:** Noman.

---

## Module 23 — Validation, Calibration & Benchmarking

**Purpose:** Make every claim defensible. Full protocol in `validation_and_evaluation_plan.md`. Components:
1. **Ground-truth citation set:** real AI answers (from M14 observed runs and manual spot-checks) linked to the cited pages.
2. **Simulator-vs-reality validation:** Spearman correlation between simulated retrieval frequency and observed citation; AUROC of the ML scorer against observed citations.
3. **Calibration & uncertainty:** reliability curves/ECE, isotonic calibration, **conformal prediction intervals** on every headline score.
4. **Defect-injection benchmark ("Auditor audit"):** synthetic pages with known injected defects; precision/recall per check.
5. **Industry benchmark corpus:** 300–500 public sites (robots-compliant) → percentile ranks and a publishable "State of GEO Readiness" summary.
6. **Retrieval ablations:** BM25 vs dense vs hybrid vs hybrid + rerank vs HyDE/query expansion.

**UI:** Page 21. **Owner:** Noman (protocol, ML), Iqra (batch crawl), Humaira (labelling, defect fixtures).

---

## Module 24 — Search Console & Analytics Connector

**Purpose:** Add real search performance for sites the user owns (checklist points 01, 19, 20).
- **Google Search Console API** (read-only OAuth; user's own verified property): queries, pages, clicks, impressions, CTR, position, index coverage via URL Inspection where permitted by quota.
- **Quick-wins finder:** queries at positions ~4–20 with high impressions and below-expected CTR → title/meta rewrite candidates; cannibalisation detection (several pages for one query).
- **Baseline snapshot:** saves a dated baseline before work begins (checklist 19) for before/after reporting.
- **GA4:** optional, deferred behind a feature flag (only if time allows).
- **Competitor positions:** not available from GSC; explicitly out of scope.

**UI:** Page 19 tab "Search Console". **API:** `/api/gsc/*`. **Owner:** Iqra.

---

## Extensions to Existing Modules (nothing removed)

### Module 1 — additions
Schema type-wise validation (required/recommended properties, `@id` entity graph links); robots/sitemap hygiene hooks shared with M12; slug quality; image format checks shared with M12.

### Module 2 — additions (retrieval realism)
- **Cross-encoder reranker** stage after RRF (e.g., a `bge-reranker` class model) — switchable, so ablations can compare with/without.
- **Query expansion & HyDE** as optional query-generation modes.
- **Query fan-out simulation:** expand each prompt into sub-queries (the way answer engines decompose questions) and measure retrieval across the whole fan-out.
- Retrieval pipeline variants are registered in a config so M23 can run ablations reproducibly.

### Module 5 — additions
- **30-60-90 day roadmap:** critical technical fixes (0–30), on-page quick wins (30–60), content & links (60–90), generated from the priority ranking and effort estimates.
- **Evidence-type labels** on every recommendation: `Observed` (real LLM / GSC / PSI data), `Simulated` (local retrieval), `Rule` (deterministic check), `Model estimate`.

### Module 6 — additions
Role-based outputs (M21.4), Observed-vs-Simulated sections, uncertainty intervals on scores, dated baseline comparison.
