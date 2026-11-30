# 🔍 SEO Layers vs. Your Project — Full Comparison (v2.1)

Your project: **AI-Augmented SEO & GEO Audit Platform** ([project_scope_and_dataset.md](file:///c:/Users/lenovo/OneDrive/Desktop/NAVTEC TASK/Project/The Bug Slayers/docs/project_scope_and_dataset.md))

---

## Summary Verdict

| Layer | In Your Project? | v1 Coverage | v2 Additions | Final Status |
|-------|-----------------|-------------|--------------|-------|
| 01 – **SEO** | ✅ **YES — Strong** | Technical, on-page, backlinks | Site crawl, redirects/canonicals/orphans, GSC, quick wins, PSI | ✅ Strong |
| 02 – **AEO** | ✅ **YES — Strong** | Direct answers, structured answers, FAQ patterns | Answer-first rewrites in Tactic Lab; answer-first checks in Playground | ✅ Strong |
| 03 – **GEO** | ✅ **YES — Very Strong** | Retrieval simulation, coverage gaps, evidence | Observed SoM, citation gap, mini-answer, Brand Truth, reranker, fan-out | ✅ Very Strong |
| 04 – **AIO** | ✅ **YES — Strong** | Entity clarity, consistency | Entity graph, `@id` schema graph, Brand Truth, Information Gain | ✅ Strong |
| 05 – **SXO** | ✅ **YES — Strong** | Scannability | Mobile/UX audit, image intelligence, Core Web Vitals, vision review | ✅ Strong |

---

## Layer-by-Layer Breakdown

### 01 — SEO (Search Engine Optimization) ✅ Strong Coverage

> *"Build a strong foundation for organic discovery"*

| Work On (from image) | In Your Project? | Where? |
|----------------------|-----------------|--------|
| Search Intent | ⚠️ Partial — Query intent classification (informational/navigational/transactional) exists in Module 3, but not deep search-intent mapping for keyword targeting | Module 3: query intent classification |
| Site Architecture | ❌ Not covered — no crawl-depth, internal linking structure, or site-level architecture analysis | Out of scope |
| Keyword Clusters | ✅ Yes — Topic cluster mapping exists | Module 9: Content Strategy |
| Crawlability | ✅ Yes — robots.txt checks, HTTP status, meta robots | Module 1: Technical SEO Audit |
| Internal Linking | ⚠️ Partial — internal links are counted and warned if 0, but no PageRank flow or link equity analysis | Module 1 (basic count only) |
| Topical Depth | ✅ Yes — topic decomposition into 10-25 sub-questions + coverage scoring | Module 3: Coverage Audit |

| Key Signals (from image) | In Your Project? | Where? |
|--------------------------|-----------------|--------|
| Organic Impressions | ❌ No — requires Google Search Console API | Out of scope |
| Keyword Positions | ❌ No — requires SERP tracking (paid) | Explicitly out of scope |
| Search Traffic | ❌ No — requires analytics integration | Out of scope |
| Pages Indexed | ❌ No — requires Google Search Console | Out of scope |

> **Value-Add Potential: LOW** — Your project intentionally avoids live SERP data (paid APIs). The core SEO foundation you have is solid for an audit tool. Adding site architecture analysis (crawl depth, internal link graph) could add moderate value without requiring paid APIs.

---

### 02 — AEO (Answer Engine Optimization) ⚠️ Partial Coverage

> *"Make your content easy for answer engines"*

| Work On (from image) | In Your Project? | Where? |
|----------------------|-----------------|--------|
| Direct Responses | ⚠️ Partial — BLUF Structure Scorer checks if H2 sections open with a ≤75-word standalone answer | Module 2 extension |
| Ask & Engage | ❌ No — no FAQ or People Also Ask analysis | Not in scope |
| FAQ Sections | ❌ No — no detection of FAQ schema or FAQ-formatted content | Missing |
| Structured Answers | ⚠️ Partial — has_list, has_table, has_code detection per chunk + Schema.org detection | Module 1 + chunk features |

| Key Signals (from image) | In Your Project? | Where? |
|--------------------------|-----------------|--------|
| Answer Visibility | ✅ **YES — this is your GEO retrieval score** | Module 2 |
| Featured Results | ❌ No — no featured snippet tracking | Out of scope (requires SERP data) |
| Query Coverage | ✅ Yes — coverage matrix per sub-question | Module 3 |
| Brand Recognition | ❌ No — no brand mention tracking | Not in scope |

> [!TIP]
> **Value-Add Potential: MEDIUM-HIGH** — Adding these would strengthen your project significantly:
> 1. **FAQ Schema Detection** — Check if the page uses `FAQPage` schema markup (trivial to add in Module 1)
> 2. **FAQ Content Pattern Detection** — Detect Q&A formatted sections in content (question heading → direct answer paragraph)
> 3. **"People Also Ask" style sub-question matching** — Your sub-question decomposition already does this conceptually; framing it as AEO alignment would be valuable

---

### 03 — GEO (Generative Engine Optimization) ✅ This IS Your Project

> *"Increase the chances of your brand appearing in AI"*

| Work On (from image) | In Your Project? | Where? |
|----------------------|-----------------|--------|
| Original Insights | ✅ Yes — originality score via near-duplicate detection | Module 10 |
| Supporting Evidence | ✅ Yes — credible source citation scoring | Module 10 |
| Brand Authority | ⚠️ Partial — E-E-A-T signals, author detection, expert quote detection | Module 10 |
| Expert Contributions | ✅ Yes — expert quote detection + sourced statistics detection | Module 10 NLP features |

| Key Signals (from image) | In Your Project? | Where? |
|--------------------------|-----------------|--------|
| AI Mentions | ⚠️ Partial — simulated retrieval frequency measures this locally, but not actual AI engine mentions | Module 2 (simulated) |
| Brand Citations | ❌ No — no tracking of actual AI engine citations | Explicitly out of scope (would need Profound/Aiera — $99-299/mo) |
| Source References | ✅ Yes — evidence engine shows which sources get retrieved | Module 4: RAG Evidence Engine |
| Recommendations | ✅ Yes — prioritized action plan | Module 5 |

> **Value-Add Potential: ALREADY MAXED** — GEO is the core of your project. You're already ahead of the curve here. The only gap is *actual* AI citation monitoring, which you've deliberately excluded due to cost.

---

### 04 — AIO (AI Optimization) ⚠️ Partial Coverage

> *"Make your digital presence AI-ready and clear"*

| Work On (from image) | In Your Project? | Where? |
|----------------------|-----------------|--------|
| Clear Entities | ⚠️ Partial — semantic entity coverage tracking exists, but no structured entity disambiguation | Module 3: entity coverage |
| Consistent Information | ❌ No — no cross-page consistency checking (NAP, facts, claims) | Not in scope |
| Semantic Relationships | ✅ Yes — embedding-based semantic similarity, topic decomposition | Core of Modules 2-4 |
| Machine-Friendly Content | ✅ Yes — Schema.org detection, structured data audit, chunk readability scoring, llms.txt check | Module 1 + Module 2 |

| Key Signals (from image) | In Your Project? | Where? |
|--------------------------|-----------------|--------|
| Entity Recognition | ✅ Yes — NER via spaCy | Feature extraction |
| AI Discoverability | ✅ **YES — your GEO retrieval score IS this** | Module 2 |
| Information Accuracy | ❌ No — no fact-checking or accuracy verification | Not feasible without external knowledge base |
| Contextual Relevance | ✅ Yes — semantic coverage scoring per sub-question | Module 3 |

> [!TIP]
> **Value-Add Potential: MEDIUM** — Two feasible additions:
> 1. **Entity Clarity Score** — Check if key entities (people, orgs, products) mentioned in the page are clearly defined with context (not just named). Use your existing spaCy NER + a simple heuristic: "Is the entity followed by a defining clause within 2 sentences?"
> 2. **llms.txt Quality Check** — You already check for llms.txt existence. You could also grade its quality (is it well-structured? does it cover key pages?)

---

### 05 — SXO (Search Experience Optimization) ❌ Not Covered

> *"Turn search visitors into engaged users and clients"*

| Work On (from image) | In Your Project? | Where? |
|----------------------|-----------------|--------|
| Page Experience | ❌ No — no Core Web Vitals or page speed | Explicitly out of scope |
| Content Clarity | ⚠️ Partial — readability score (Flesch-Kincaid) exists per chunk | Feature extraction |
| Mobile Usability | ❌ No — no mobile rendering audit | Explicitly out of scope |
| Navigation Flow | ❌ No — no UX/navigation analysis | Out of scope |

| Key Signals (from image) | In Your Project? | Where? |
|--------------------------|-----------------|--------|
| Engagement | ❌ No — no user engagement metrics | Requires analytics |
| Time on Page | ❌ No — no dwell time data | Requires analytics |
| Lead Generation | ❌ No — no CTA or conversion analysis | Out of scope |
| Conversion Rate | ❌ No — no conversion tracking | Requires analytics |
| Returning Visitors | ❌ No — no retention metrics | Requires analytics |

> **Value-Add Potential: LOW for your project** — SXO is fundamentally about UX and conversion, which requires:
> - Google Analytics / user behavior data (paid/auth)
> - Core Web Vitals / Lighthouse (separate tooling)
> - Mobile rendering (headless browser instrumentation)
>
> This is a completely different domain from your SEO+GEO audit focus. **Not recommended for inclusion** — it would dilute your project's sharp focus.

---

## ✅ What You Already Cover Well

Your project's **strongest areas** align perfectly with layers 01 (SEO) and 03 (GEO):

| Strength | Modules |
|----------|---------|
| Technical SEO foundation (crawlability, indexability, structured data) | Module 1 |
| AI retrieval simulation (BM25 + Dense + Hybrid RRF) | Module 2 |
| Semantic content coverage & gap detection | Module 3 |
| Evidence-backed recommendations | Module 4 + 5 |
| Content authenticity & trust signals (E-E-A-T) | Module 10 |
| Machine-readability (Schema.org, llms.txt, robots.txt for AI bots) | Module 1 |

---

## 🎯 Recommended Additions (Feasible, High-Value, $0 Cost)

These additions from the **AEO** and **AIO** layers would genuinely strengthen your project without breaking scope:

| # | Addition | Source Layer | Effort | Impact | Where to Add |
|---|----------|-------------|--------|--------|-------------|
| 1 | **FAQ Schema Detection** — Check for `FAQPage` JSON-LD markup | AEO | 🟢 Low (1-2 hours) | Medium | Module 1 |
| 2 | **FAQ Content Pattern Detection** — Detect Q&A formatted sections | AEO | 🟡 Medium (3-4 hours) | Medium-High | Module 10 or new check |
| 3 | **Direct Answer Scoring** — Extend BLUF scorer to also check if the page directly answers the top 5 sub-questions in the first sentence of a section | AEO | 🟡 Medium (2-3 hours) | High | Module 2 extension |
| 4 | **Entity Clarity Score** — Are key entities properly defined/contextualized? | AIO | 🟡 Medium (3-4 hours) | Medium | Module 10 |
| 5 | **Cross-page Information Consistency** — Do title, meta desc, H1, and Schema.org `name` agree? | AIO | 🟢 Low (1-2 hours) | Medium | Module 1 |

---

## ❌ What to NOT Add (Deliberate Exclusions)

These are **correctly out of scope** for your $0-budget, local-only audit tool:

| Feature | Why Skip It |
|---------|------------|
| SERP tracking / keyword positions | Requires paid APIs ($49-99/mo) |
| Actual AI citation monitoring | Requires Profound/Aiera ($99-299/mo) |
| Core Web Vitals / Page Speed | Separate concern, needs Lighthouse |
| Mobile rendering audit | Needs headless browser instrumentation |
| User engagement / conversion metrics | Needs Google Analytics auth |
| Brand recognition tracking | Needs cross-platform monitoring |

---

## Final Assessment

> [!IMPORTANT]
> Your project already covers **3 out of 5 layers** (SEO, GEO, partial AIO) deeply. The image's "Layers of SEO" framework validates your project's direction — you're building exactly what the industry needs. The missing layers (AEO partially, SXO fully) are either **easy to partially address** (AEO — add FAQ detection) or **intentionally out of scope** (SXO — UX/conversion is a different product).
>
> **Bottom line:** Your project is strong where it matters most. Adding 2-3 AEO checks would round it out nicely without scope creep.

---

# Part 2 — v2 Coverage Update (October 2026)

> Part 1 above is unchanged. This part re-maps the project against every framework you collected: the 5 Layers of SEO, the 7-pillar SEO map, the 20-point SEO audit checklist, the checklists/cheatsheets (E-E-A-T, Technical, Link Building, AI SEO, Citations, Schema, Search Console, On-page), the AI SEO Periodic Table, and the Claude SEO-plugin skill list. Statistics quoted in the source posts were **not** independently verified; treat them as claims by their authors.

## A. The 5 Layers of SEO (after v2)

| Layer | v1 | v2 additions | Now |
|---|---|---|---|
| SEO | Technical, on-page, backlinks (partial) | Site crawl, redirects/canonicals/orphans, GSC, quick wins, PSI | ✅ strong |
| AEO | direct answers, structured answers, FAQ patterns | featured-snippet style answer-first rewrites in Tactic Lab; answer-first checks in Playground | ✅ strong |
| GEO | retrieval simulation, coverage gaps, evidence | Observed Share of Model, citation gap, mini-answer, Brand Truth, reranker, fan-out | ✅ very strong |
| AIO | entity clarity, consistency | entity graph, `@id` schema graph, Brand Truth, Information Gain | ✅ strong |
| SXO | scannability | mobile/UX audit, image intelligence, Core Web Vitals, vision review | ✅ now covered |

## B. The 7-Pillar SEO Map

| Pillar | Coverage | Where |
|---|---|---|
| 1 Keyword Research | ⚠️ Partial by design | Prompt Universe (intent/persona), intent classification (M3), topic clusters (M9), GSC queries (M24). No paid keyword volume/difficulty tools (still out of scope; difficulty scores differ across vendors) |
| 2 On-Page SEO | ✅ | M1, M12 (titles, meta, headings, slugs, images, internal links), Playground |
| 3 Technical SEO | ✅ | M0, M1, M12, M13, M18 |
| 4 Content Creation | ✅ | M3, M9, M10, M16, M17 (Tactic Lab, Fix Pack, content brief) |
| 5 Off-Page SEO | ⚠️ Partial | M7 backlinks, M8 link opportunities, M19 local/NAP; social and outreach remain out of scope |
| 6 Analytics & Monitoring | ✅ | M21, M24, baseline snapshots, drift alerts |
| 7 AI Search | ✅ | M2, M14, M15, M22, M23 |

## C. The 20-Point SEO Audit Checklist

| # | Point | Module(s) | Status |
|---|---|---|---|
| 01 | Indexing & coverage | M12 (sitemap/noindex), M24 (GSC/URL Inspection) | ✅ (indexation counts need owner GSC) |
| 02 | robots.txt & XML sitemap | M1, M12 | ✅ |
| 03 | HTTPS & site versions | M12 | ✅ |
| 04 | Status codes & broken pages | M12 | ✅ |
| 05 | Redirects | M12 | ✅ |
| 06 | Canonicals & duplicate URLs | M12 | ✅ (Google-selected canonical needs GSC) |
| 07 | Site structure & internal links | M12 | ✅ |
| 08 | Mobile-friendliness | M18 | ✅ (emulation-based) |
| 09 | Page speed & Core Web Vitals | M18 (PSI API) | ✅ |
| 10 | Image optimisation | M12, M18 | ✅ |
| 11 | Structured data | M1 ext, M12, M17 Fix Pack | ✅ |
| 12 | JavaScript & rendering | M13 | ✅ |
| 13 | Title tags & meta descriptions | M1, M12, M24 (low-CTR pages) | ✅ |
| 14 | Headings & URL slugs | M12 | ✅ |
| 15 | Keywords & search intent | M3, M9, M14.1, M24 | ✅ (no paid volume data) |
| 16 | Content quality & E-E-A-T | M10, M16 | ✅ |
| 17 | Backlink profile | M7 | ⚠️ free-data limits (Common Crawl); manual-actions need GSC |
| 18 | Google Business Profile & local | M19 | ⚠️ NAP/schema/consistency yes; GBP itself needs manual export |
| 19 | Analytics & tracking | M24, M21 | ✅ (GA4 behind feature flag) |
| 20 | Rankings & competitor gap | M3, M4, M11, M14, M24, M5 (30-60-90) | ✅ (competitor *rankings* not available from free sources) |

## D. Checklists / Cheatsheets from the Reels

| Source item | Where it lands |
|---|---|
| E-E-A-T checklist (experience, expertise, authoritativeness, trust) | M10, M16 (S6 first-hand evidence), expert-interview questions, trust pages check (contact, privacy, terms, refund) in M1 |
| Technical SEO checklist (crawl control, indexing, speed, structured data, tags, measurement, AI crawlability) | M1, M12, M13, M18, M24 |
| Link-building cheatsheet (ranked tactics, what to avoid) | M8 (opportunity types: digital PR, guest contributions, resource pages, broken-link, unlinked mentions); "avoid" list shown as warnings |
| AI SEO checklist (be crawlable, extractable, win both indexes, cover fan-out, build entity, measure grounding) | M1 (AI bots, llms.txt), M13, M2 fan-out, M16 entity graph, M14 |
| "Get cited" checklist (depth, extractable structure, named authorship, co-citation, freshness, let crawlers in) | M3, M10 (author/Person schema), M7/M14 (mentions), M9 (refresh), M1 |
| Schema cheatsheet (Article, LocalBusiness, Person, VideoObject, Product, Organization, BreadcrumbList, FAQPage; entity graph with `@id`) | M1 ext type-wise validation, M16 entity graph, M17 Fix Pack generators |
| Search Console cheatsheet (impressions, CTR, position 4–15 workflow, AI report, URL inspection, pages, CWV) | M24 |
| On-page checklist (titles, meta length, URL, images, internal links, structured data, readable content, keyword use) | M1, M12 |

Note: the schema post says FAQ rich results were deprecated in 2026 yet may still help AI; the product therefore treats FAQPage schema as an **AI-extractability aid, not a guaranteed rich result** — verify current search-engine documentation.

## E. AI SEO Periodic Table (terms → features)

| Term | Feature |
|---|---|
| CHK Chunking · VEC Vector embeddings | M0 |
| GRD Grounding · RAG | M2, M4, M14.3 |
| NDT Non-determinism | stochastic simulation, repeated observed runs, confidence intervals |
| FOQ Fan-out queries | M2 ext, M14.1 |
| SOM Share of Model · MEN Mention · CIT Citation · CGP Citation Gap | M14 |
| HAL Hallucination | M15 |
| IGN Information Gain | M16 |
| KGR Knowledge Graph · ENT Entity Recognition | M16 entity graph, M10 entity clarity |
| SCH Schema Markup | M1 ext, M17 |
| TPC Topic Cluster | M9 |
| EEAT | M10, M16 |
| BLUF Bottom Line Up Front | M2 (BLUF/direct-answer scores) |
| AIO / AIV AI Overviews/Visibility | M14, M24 |
| ORM / SEN Sentiment | M14 sentiment counts |
| GSC / GA / KPI / SOV | M24, M21, Power BI, M14 |
| CMT CiteMET framework | referenced in research notes for verification |
| AGS Agentic Search | orchestrator + MCP (agents can drive the tool) |
| llms.txt | M1 check, M17 generator |

## F. Claude SEO-plugin Skills (as seen in the screenshot) → Features

| Skill | Equivalent in our platform |
|---|---|
| `/page-audit` | Core audit (M1–M5) |
| `/eat-audit` | M10 + M16 |
| `/keyword-deep-dive` | M11 + M14.1 + M3 |
| `/topic-cluster-planning` | M9 |
| `/semantic-gap-analysis` | M3 + M4 |
| `/featured-snippet-optimizer` | Tactic Lab "answer-first" + Playground |
| `/content-brief` | M21.4 content output, Fix Pack |
| `/expert-interview` | M16 / M17 expert-interview questions |
| `/linkbuilding` | M7 + M8 |
| `/improve-content`, `/write-content` | M17 (with anti-fabrication rule; human fills facts) |

## G. What Remains Intentionally Out of Scope
Paid keyword volume/difficulty, paid backlink indexes and DA/DR, SERP scraping, social-media analytics, outreach automation, GBP management/reviews, competitor *rankings*, guarantees of ranking or citation.
