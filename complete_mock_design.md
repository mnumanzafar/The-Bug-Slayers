# 🚀 AI-Augmented SEO & GEO Audit Platform — Complete Mock Design (v2.1)

## From Zero to GOAT: Full-Stack Experience Blueprint

> **Project:** AI-Augmented Precision Auditing  
> **Team:** The Bug Slayers (Led by Muhammad Noman Zafar along with team members Iqra Shahzadi and Humaira Sehar)  
> **Design Version:** 2.2 (Calm Enterprise Redesign) — November 2026  
> **Design Philosophy:** Calm Enterprise Analytics · Light Theme Default (Slate & Cobalt) with Dark Theme Toggle · Evidence-First UX  
> **Evidence Labels Everywhere:** Every metric card and score in the UI displays an explicit icon-backed badge: `Observed`, `Simulated`, `Rule`, `Model estimate`, or `Experimental`.

---

## 📐 Design System & Visual Identity

### Brand Colors (`src/styles/tokens.css`)
```
┌──────────────────────────────────────────────────────────┐
│  PRIMARY PALETTE — LIGHT (DEFAULT) & DARK OVERRIDES      │
│                                                          │
│  Canvas (Light / Dark)   #F6F8FB  /  #0B1220             │
│  Surface / Cards         #FFFFFF  /  #111A2B             │
│  Subtle Surface          #F1F4F9  /  #172136             │
│  Brand (Cobalt)          #2347C5  /  #7DA2FF             │
│  Text Primary            #0F172A  /  #E6EAF2             │
│  Text Secondary          #475569  /  #A7B3C7             │
│                                                          │
│  SEMANTIC COLORS                                         │
│                                                          │
│  Success / Good (≥70)    #15803D  /  #4ADE80             │
│  Warning / Fair (40–69)  #B45309  /  #FBBF24             │
│  Danger / Poor (<40)     #B91C1C  /  #F87171             │
│  Info                    #1D4ED8  /  #7DA2FF             │
└──────────────────────────────────────────────────────────┘
```

### Typography
```
Font Family:    IBM Plex Sans (UI), IBM Plex Mono (URLs/code/metrics), Noto Nastaliq Urdu (RTL)
Body Text:      14px, Regular, tabular-nums on tables and score metrics
Labels:         12px, Medium, #8892B0 (uppercase tracking)
Score Numbers:  48px, Bold, #64FFDA (hero metrics)
```

### UI Components Library
```
┌─ Card Component ─────────────────────────────────────────┐
│  Border: 1px solid rgba(100, 255, 218, 0.1)              │
│  Border-radius: 12px                                     │
│  Background: #112240                                     │
│  Shadow: 0 4px 24px rgba(0, 0, 0, 0.3)                  │
│  Padding: 24px                                           │
│  Hover: border-color rgba(100, 255, 218, 0.3)            │
└──────────────────────────────────────────────────────────┘

┌─ Button (Primary) ───────────────────────────────────────┐
│  Background: linear-gradient(135deg, #64FFDA, #00C896)   │
│  Text: #0A192F (dark on bright)                          │
│  Border-radius: 8px                                      │
│  Padding: 12px 32px                                      │
│  Hover: scale(1.02), shadow glow                         │
│  Active: scale(0.98)                                     │
└──────────────────────────────────────────────────────────┘

┌─ Score Gauge Component ──────────────────────────────────┐
│         ╭─────────╮                                      │
│       ╱   76/100   ╲         Ring gauge with gradient    │
│      │   ●●●●●●●○○  │         fill based on score.       │
│       ╲    GOOD    ╱         Red < 50, Yellow 50-75,     │
│         ╰─────────╯          Green > 75                  │
└──────────────────────────────────────────────────────────┘
```

---

## 🗺️ Complete User Journey Map

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        USER JOURNEY — END TO END                            │
│                                                                             │
│  ┌──────┐    ┌───────┐    ┌───────┐    ┌──────┐    ┌───────┐   ┌────────┐ │
│  │ARRIVE│───▶│ INPUT │───▶│ CRAWL │───▶│AUDIT │───▶│RESULTS│──▶│ EXPORT │ │
│  │      │    │ FORM  │    │STATUS │    │  ⚙️  │    │       │   │        │ │
│  └──────┘    └───────┘    └───────┘    └──────┘    └───────┘   └────────┘ │
│     │           │            │            │           │            │       │
│  Landing     Enter        Watch       System       Browse      Download   │
│  Page +      URL +      real-time    runs 7      scores,       PDF /     │
│  Previous    Topic +    progress     pipeline    heatmaps,    JSON /     │
│  Audits      Config     of crawl     stages      evidence     CSV        │
│                            bars      (20-45s)    & actions    reports     │
│                                                                           │
│  ◀══════════════════════════════════════════════════════════════════════▶  │
│                    TIME: ~ 60-90 seconds total                            │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 📱 Page-by-Page Mock Design (All 11 Pages)

---

### PAGE 1: 🏠 Input & Configuration

> **Purpose:** Single entry point. The user provides a URL, topic, and optionally competitor URLs.

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  ┌─ Sidebar ─────────────────┐  ┌─ Main Content ──────────────────────────┐ │
│  │                           │  │                                         │ │
│  │  🧭 AI SEO & GEO          │  │  ┌─────────────────────────────────┐   │ │
│  │     Audit Platform        │  │  │   🎯 NEW AUDIT                   │   │ │
│  │                           │  │  │                                  │   │ │
│  │  ─────────────────        │  │  │   Target URL *                   │   │ │
│  │                           │  │  │   ┌──────────────────────────┐   │   │ │
│  │  📋 Pages:                │  │  │   │ https://example.com/blog │   │   │ │
│  │                           │  │  │   └──────────────────────────┘   │   │ │
│  │  1. ▶ Input  ◀ (active)   │  │  │                                  │   │ │
│  │  2.   Crawl Status        │  │  │   Topic *                        │   │ │
│  │  3.   Technical SEO       │  │  │   ┌──────────────────────────┐   │   │ │
│  │  4.   Retrieval Audit     │  │  │   │ cloud pricing models     │   │   │ │
│  │  5.   Coverage Audit      │  │  │   └──────────────────────────┘   │   │ │
│  │  6.   RAG Evidence        │  │  │                                  │   │ │
│  │  7.   Unified Report      │  │  │   Competitor URLs (optional)     │   │ │
│  │  8.   Methodology         │  │  │   ┌──────────────────────────┐   │   │ │
│  │  9.   Backlink Insights   │  │  │   │ https://competitor1.com  │   │   │ │
│  │  10.  Content Strategy    │  │  │   │ https://competitor2.com  │   │   │ │
│  │  11.  Competitive Compare │  │  │   │ https://competitor3.com  │   │   │ │
│  │                           │  │  │   └──────────────────────────┘   │   │ │
│  │  ─────────────────        │  │  │   [ + Add Another URL ]          │   │ │
│  │                           │  │  │                                  │   │ │
│  │  ⚡ Recent Audits:        │  │  │   ─────────────────────────────  │   │ │
│  │                           │  │  │                                  │   │ │
│  │  🟢 example.com/blog      │  │  │   ⚙️ ADVANCED CONFIGURATION      │   │ │
│  │     Score: 76 · 2h ago    │  │  │   ┌──────────────────────────┐   │   │ │
│  │                           │  │  │   │ Retrieval Method:        │   │   │ │
│  │  🟡 mysite.com/pricing    │  │  │   │  ○ BM25  ○ Dense  ● Hybrid│  │   │ │
│  │     Score: 58 · 1d ago    │  │  │   │                          │   │   │ │
│  │                           │  │  │   │ Simulation Runs: [10] ▼  │   │   │ │
│  │  🔴 startup.io/features   │  │  │   │ Top-K Retrieved: [5]  ▼  │   │   │ │
│  │     Score: 34 · 3d ago    │  │  │   │ Chunk Size:      [300] ▼ │   │   │ │
│  │                           │  │  │   │ Coverage Threshold: 0.65 │   │   │ │
│  │                           │  │  │   │ LLM Provider:  [None] ▼  │   │   │ │
│  │                           │  │  │   └──────────────────────────┘   │   │ │
│  │                           │  │  │                                  │   │ │
│  │                           │  │  │  ┌──────────────────────────────┐│   │ │
│  │                           │  │  │  │                              ││   │ │
│  │                           │  │  │  │   🚀 START AUDIT             ││   │ │
│  │                           │  │  │  │                              ││   │ │
│  │                           │  │  │  └──────────────────────────────┘│   │ │
│  │                           │  │  │                                  │   │ │
│  │                           │  │  └─────────────────────────────────┘   │ │
│  │                           │  │                                         │ │
│  └───────────────────────────┘  └─────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────────────────────┘
```

**UX Notes:**
- URL field has **real-time validation** (format check, SSRF protection indicator)
- Topic auto-suggests based on URL title if left empty
- Competitor URLs have a **"+ Add"** button (max 10)
- Advanced config is **collapsed by default** — power users expand it
- Recent audits sidebar enables **one-click re-audit**
- `🚀 START AUDIT` button pulses with a subtle glow animation

---

### PAGE 2: 📡 Crawl Status

> **Purpose:** Real-time pipeline progress. User watches each stage complete.

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                                                                              │
│   📡 AUDIT IN PROGRESS                                   Job: a7f3c1...     │
│   ──────────────────────────────────────────────────────────────────────     │
│                                                                              │
│   ┌──────────────────────────────────────────────────────────────────────┐   │
│   │                                                                      │   │
│   │  Stage 1: URL Validation & Robots.txt        ✅ COMPLETE   (0.8s)   │   │
│   │  ████████████████████████████████████████████ 100%                   │   │
│   │                                                                      │   │
│   │  Stage 2: Fetching Pages                     ✅ COMPLETE   (8.2s)   │   │
│   │  ████████████████████████████████████████████ 100%                   │   │
│   │  └─ ✅ https://example.com/blog/seo-guide       200 OK (342ms)     │   │
│   │  └─ ✅ https://competitor1.com/seo-tips          200 OK (567ms)     │   │
│   │  └─ ✅ https://competitor2.com/seo-complete      200 OK (891ms)     │   │
│   │  └─ ✅ https://competitor3.com/guide             200 OK (234ms)     │   │
│   │                                                                      │   │
│   │  Stage 3: Content Extraction & Chunking      ✅ COMPLETE   (1.1s)   │   │
│   │  ████████████████████████████████████████████ 100%                   │   │
│   │  └─ 📄 247 chunks extracted across 4 pages                          │   │
│   │  └─ 📊 15+ features computed per chunk                              │   │
│   │                                                                      │   │
│   │  Stage 4: Embedding Generation               ✅ COMPLETE   (3.4s)   │   │
│   │  ████████████████████████████████████████████ 100%                   │   │
│   │  └─ 🧠 247 × 384-dim vectors (BGE-small-en-v1.5)                   │   │
│   │  └─ 💾 Stored in ChromaDB collection                               │   │
│   │                                                                      │   │
│   │  Stage 5: Technical SEO Audit                ✅ COMPLETE   (0.3s)   │   │
│   │  ████████████████████████████████████████████ 100%                   │   │
│   │                                                                      │   │
│   │  Stage 6: Retrieval Simulation               ⏳ RUNNING   (5.2s)   │   │
│   │  ██████████████████████████████░░░░░░░░░░░░░ 68%                    │   │
│   │  └─ 🔄 Run 7 of 10 · Query 4 of 15 · Hybrid (RRF)                 │   │
│   │                                                                      │   │
│   │  Stage 7: Coverage Analysis                  ⬚ PENDING              │   │
│   │  ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░ 0%                     │   │
│   │                                                                      │   │
│   │  Stage 8: RAG Evidence Retrieval             ⬚ PENDING              │   │
│   │  ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░ 0%                     │   │
│   │                                                                      │   │
│   │  Stage 9: Report Generation                  ⬚ PENDING              │   │
│   │  ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░ 0%                     │   │
│   │                                                                      │   │
│   └──────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│   ⏱️ Elapsed: 19.0s  │  📊 Estimated remaining: ~12s  │  [Cancel Audit]    │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

**UX Notes:**
- Progress bars animate in real-time via **polling** (Streamlit rerun every 2s)
- Each stage shows **sub-tasks** that expand as they complete
- Green checkmarks ✅ cascade down as stages finish
- Current running stage has a **pulsing cyan border**
- Cancel button available at all times
- Auto-navigates to **Technical SEO** page when complete

---

### PAGE 3: 🔍 Technical SEO & GEO Readiness

> **Purpose:** 12+ automated checks displayed as a clean pass/fail checklist with GEO-specific checks.

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                                                                              │
│   🔍 TECHNICAL SEO & GEO READINESS                                          │
│   ──────────────────────────────────────────────────────────────────────     │
│                                                                              │
│   ┌─────────────────────────────────────────┐                                │
│   │                                         │                                │
│   │      TECHNICAL SEO SCORE                │                                │
│   │                                         │                                │
│   │            ╭─────────╮                  │                                │
│   │          ╱    82      ╲                 │                                │
│   │         │   / 100      │                │                                │
│   │          ╲   GOOD     ╱                 │                                │
│   │            ╰─────────╯                  │                                │
│   │                                         │                                │
│   │    10 of 12 checks passed               │                                │
│   │    ⓘ Why this score?                    │                                │
│   └─────────────────────────────────────────┘                                │
│                                                                              │
│   ┌─ TRADITIONAL SEO CHECKS ───────────────────────────────────────────────┐ │
│   │                                                                        │ │
│   │   ✅  HTTP Status            200 OK                                    │ │
│   │   ✅  HTTPS                  Secure connection                         │ │
│   │   ✅  Indexability           No "noindex" detected                     │ │
│   │   ❌  Canonical URL          ⚠️ Missing! No <link rel="canonical">     │ │
│   │       └─ FIX: Add canonical tag pointing to this URL                   │ │
│   │   ✅  Title Tag              "Complete SEO Guide 2026" (28 chars) ✓    │ │
│   │   ✅  Meta Description       "Learn everything about..." (142 chars) ✓ │ │
│   │   ✅  H1 Tag                 1 H1 found ✓                             │ │
│   │   ⚠️  Heading Hierarchy      H3 without H2 parent at line 4           │ │
│   │       └─ FIX: Add an H2 before the orphaned H3 sections               │ │
│   │   ✅  Schema.org             Article schema detected ✓                 │ │
│   │   ✅  Image Alt Text         7/7 images have alt text ✓                │ │
│   │   ✅  Internal Links         12 internal links found ✓                 │ │
│   │   ✅  External Links         5 external links found (info)             │ │
│   │                                                                        │ │
│   └────────────────────────────────────────────────────────────────────────┘ │
│                                                                              │
│   ┌─ GEO READINESS CHECKS ────────────────────────────────────────────────┐ │
│   │                                                                        │ │
│   │   🤖 AI BOT ACCESS AUDIT                                              │ │
│   │   ┌────────────────────┬───────────┬────────────────────────────────┐  │ │
│   │   │ Bot                │ Status    │ robots.txt Directive           │  │ │
│   │   ├────────────────────┼───────────┼────────────────────────────────┤  │ │
│   │   │ GPTBot             │ ✅ ALLOWED│ No disallow rule found        │  │ │
│   │   │ Google-Extended    │ ❌ BLOCKED│ Disallow: /  (blocks Gemini)  │  │ │
│   │   │ PerplexityBot      │ ✅ ALLOWED│ No disallow rule found        │  │ │
│   │   │ ClaudeBot          │ ✅ ALLOWED│ No disallow rule found        │  │ │
│   │   │ Bytespider         │ ❌ BLOCKED│ Disallow: /                   │  │ │
│   │   └────────────────────┴───────────┴────────────────────────────────┘  │ │
│   │                                                                        │ │
│   │   📄 LLMS.TXT CHECK                                                    │ │
│   │   ❌ No /llms.txt found at https://example.com/llms.txt                │ │
│   │   └─ FIX: Create an llms.txt file to provide AI-friendly              │ │
│   │          site metadata and content summaries                           │ │
│   │                                                                        │ │
│   │   🏗️ STRUCTURED DATA FOR AI                                            │ │
│   │   ✅ JSON-LD Article schema with author, datePublished                 │ │
│   │   ⚠️ Missing: FAQPage schema (recommended for AI snippets)            │ │
│   │                                                                        │ │
│   └────────────────────────────────────────────────────────────────────────┘ │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

**UX Notes:**
- Each check row is **expandable** — click to see details and fix suggestions
- ✅ / ❌ / ⚠️ icons give instant visual status
- GEO section is **visually distinct** with a different card accent color (purple)
- **"ⓘ Why this score?"** tooltip explains the scoring formula
- AI bot table uses colored badges for ALLOWED/BLOCKED

---

### PAGE 4: 📊 GEO Retrieval Audit

> **Purpose:** The core GEO analysis — how well does your content survive AI retrieval simulation?

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                                                                              │
│   📊 GEO RETRIEVAL AUDIT                                                    │
│   ──────────────────────────────────────────────────────────────────────     │
│                                                                              │
│   ┌──────────────────────────────────────────────────────────────────────┐   │
│   │                                                                      │   │
│   │   ┌───────────┐    ┌───────────┐    ┌───────────┐                   │   │
│   │   │   GEO     │    │ RETRIEVAL │    │ SIMULATION│                   │   │
│   │   │  SCORE    │    │ FREQUENCY │    │   RUNS    │                   │   │
│   │   │           │    │           │    │           │                   │   │
│   │   │    76     │    │   64%     │    │   10/10   │                   │   │
│   │   │  / 100    │    │  avg hit  │    │ completed │                   │   │
│   │   │   GOOD    │    │   rate    │    │           │                   │   │
│   │   └───────────┘    └───────────┘    └───────────┘                   │   │
│   │                                                                      │   │
│   └──────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│   ┌─ Tab: [Frequency Chart] [Rank Distribution] [BLUF Scores] [SHAP] ────┐ │
│   │                                                                        │ │
│   │  📈 CHUNK RETRIEVAL FREQUENCY (Hybrid RRF — 10 simulation runs)       │ │
│   │                                                                        │ │
│   │  Retrieval                                                             │ │
│   │  Frequency                                                             │ │
│   │  (%)                                                                   │ │
│   │                                                                        │ │
│   │  100│ ██                                                               │ │
│   │   90│ ██ ██                                                            │ │
│   │   80│ ██ ██ ██                                                         │ │
│   │   70│ ██ ██ ██ ██                                                      │ │
│   │   60│ ██ ██ ██ ██ ██                                                   │ │
│   │   50│ ██ ██ ██ ██ ██ ██                                  ── Target     │ │
│   │   40│ ██ ██ ██ ██ ██ ██ ██                               ░░ Competitor │ │
│   │   30│ ██ ██ ██ ██ ██ ██ ██ ░░ ░░                                      │ │
│   │   20│ ██ ██ ██ ██ ██ ██ ██ ░░ ░░ ░░                                   │ │
│   │   10│ ██ ██ ██ ██ ██ ██ ██ ░░ ░░ ░░ ░░                                │ │
│   │    0└──┴──┴──┴──┴──┴──┴──┴──┴──┴──┴──┴──────────                      │ │
│   │      C1  C2  C3  C4  C5  C6  C7  C8  C9  C10 C11                     │ │
│   │                        Chunks (sorted by frequency)                    │ │
│   │                                                                        │ │
│   └────────────────────────────────────────────────────────────────────────┘ │
│                                                                              │
│   ┌─ CHUNK DETAIL TABLE ────────────────────────────────────────────────┐   │
│   │                                                                      │   │
│   │  #  │ Heading          │ Freq  │ Avg Rank │ BM25  │ Dense │ Score   │   │
│   │  ───┼──────────────────┼───────┼──────────┼───────┼───────┼──────── │   │
│   │  1  │ What is SEO?     │ 100%  │  1.2     │ 12.4  │ 0.91  │  0.94  │   │
│   │  2  │ On-Page SEO      │  90%  │  2.1     │ 10.8  │ 0.87  │  0.88  │   │
│   │  3  │ Keyword Research │  80%  │  3.4     │  9.2  │ 0.82  │  0.81  │   │
│   │  4  │ Link Building    │  70%  │  3.8     │  7.6  │ 0.76  │  0.74  │   │
│   │  5  │ Technical SEO    │  60%  │  4.2     │  6.1  │ 0.71  │  0.67  │   │
│   │  6  │ Content Strategy │  40%  │  4.8     │  4.3  │ 0.58  │  0.52  │   │
│   │  7  │ Cost Section     │  10%  │  5.0     │  1.2  │ 0.34  │  0.22  │   │
│   │                                                                      │   │
│   │  ⚠️ 3 chunks have retrieval frequency < 50% — at risk of AI drop   │   │
│   │                                                                      │   │
│   └──────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│   ┌─ SHAP FEATURE IMPORTANCE (Top Factors Affecting Retrieval) ──────────┐  │
│   │                                                                       │  │
│   │   keyword_density     ████████████████████████  +0.32                 │  │
│   │   heading_relevance   ██████████████████████    +0.28                 │  │
│   │   has_list            ██████████████            +0.18                 │  │
│   │   word_count          █████████████             +0.17                 │  │
│   │   readability_score   ████████████              +0.16                 │  │
│   │   position_ratio      ████████                  +0.11                 │  │
│   │   avg_sentence_length ██████                    -0.08                 │  │
│   │   link_density        ████                      -0.05                 │  │
│   │                                                                       │  │
│   │   Key Insight: Keyword density and heading relevance are the          │  │
│   │   strongest predictors. Long sentences hurt retrieval.                │  │
│   │                                                                       │  │
│   └───────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
│   ┌─ FIX SUGGESTIONS ───────────────────────────────────────────────────┐   │
│   │                                                                      │   │
│   │  🔧 Chunk "Cost Section" (Freq: 10%, Score: 0.22)                   │   │
│   │  ├─ Problem: heading_relevance = 0.12 (very low)                    │   │
│   │  ├─ Fix: Rename heading to "How Much Does SEO Cost?"                │   │
│   │  └─ Evidence: Competitor heading "SEO Pricing Guide" scores 0.89    │   │
│   │                                                                      │   │
│   │  🔧 Chunk "Content Strategy" (Freq: 40%, Score: 0.52)              │   │
│   │  ├─ Problem: avg_sentence_length = 34.2 (too long)                  │   │
│   │  ├─ Fix: Break into shorter sentences (target: 15-20 words)         │   │
│   │  └─ Evidence: Top-performing chunks avg 18.3 words/sentence         │   │
│   │                                                                      │   │
│   └──────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

**UX Notes:**
- **Tabs** switch between different visualization modes
- Chart is **interactive** (Plotly) — hover shows chunk text preview
- Chunk table is **sortable** and **filterable**
- SHAP waterfall chart shows red/green bars for positive/negative impact
- Fix suggestions include **competitor evidence** (grounded recommendations)

---

### PAGE 5: 🗺️ Content Coverage Audit

> **Purpose:** The coverage heatmap — what sub-questions does your page answer vs competitors?

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                                                                              │
│   🗺️ CONTENT COVERAGE AUDIT                                                │
│   ──────────────────────────────────────────────────────────────────────     │
│                                                                              │
│   ┌──────────────┐  ┌──────────────┐  ┌──────────────┐                      │
│   │   COVERAGE   │  │    GAPS      │  │    GOLD      │                      │
│   │    SCORE     │  │   DETECTED   │  │ OPPORTUNITIES│                      │
│   │     68%      │  │      5       │  │      2       │                      │
│   │   /100       │  │  3🔴 2🟠    │  │    ⭐⭐      │                      │
│   └──────────────┘  └──────────────┘  └──────────────┘                      │
│                                                                              │
│   ┌─ COVERAGE HEATMAP ─────────────────────────────────────────────────────┐ │
│   │                                                                         │ │
│   │                       │Your Page│ Comp 1  │ Comp 2  │ Comp 3  │        │ │
│   │  ─────────────────────┼─────────┼─────────┼─────────┼─────────┤        │ │
│   │  What is SEO?         │ ██ 0.92 │ ▓▓ 0.88 │ ▓▓ 0.76 │ ▓▓ 0.81│        │ │
│   │  How does SEO work?   │ ▓▓ 0.71 │ ██ 0.85 │ ▓▓ 0.79 │ ▓▓ 0.65│        │ │
│   │  Benefits of SEO?     │ ░░ 0.45 │ ██ 0.82 │ ▓▓ 0.77 │ ██ 0.80│ 🔴 A  │ │
│   │  What does SEO cost?  │ ░░ 0.18 │ ██ 0.87 │ ▓▓ 0.72 │ ░░ 0.30│ 🔴 A  │ │
│   │  SEO best practices?  │ ░░ 0.38 │ ░░ 0.41 │ ░░ 0.35 │ ░░ 0.29│ ⭐Gold │ │
│   │  SEO vs PPC?          │ ▓▓ 0.55 │ ██ 0.86 │ ██ 0.82 │ ▓▓ 0.68│ 🟠 B  │ │
│   │  SEO tools?           │ ▓▓ 0.62 │ ██ 0.91 │ ██ 0.85 │ ▓▓ 0.72│ 🟠 D  │ │
│   │  Future of SEO?       │ ░░ 0.42 │ ░░ 0.38 │ ░░ 0.44 │ ░░ 0.33│ ⭐Gold │ │
│   │  How to learn SEO?    │ ██ 0.88 │ ▓▓ 0.74 │ ▓▓ 0.69 │ ▓▓ 0.71│        │ │
│   │  SEO for e-commerce?  │ ██ 0.83 │ ▓▓ 0.78 │ ▓▓ 0.66 │ ▓▓ 0.70│        │ │
│   │                                                                         │ │
│   │  Legend: ██ Strong (≥0.80)  ▓▓ Partial (≥0.65)  ░░ Weak (<0.65)       │ │
│   │          🔴 Type A (Missing)  🟠 Type B/D (Weak/Competitive)           │ │
│   │          ⭐ Gold Opportunity (Nobody covers this!)                       │ │
│   │                                                                         │ │
│   └─────────────────────────────────────────────────────────────────────────┘ │
│                                                                              │
│   ┌─ GAP ANALYSIS TABLE ───────────────────────────────────────────────────┐ │
│   │                                                                         │ │
│   │  Priority │ Sub-Question        │ Type │ Your  │ Best  │ Action        │ │
│   │  ─────────┼─────────────────────┼──────┼───────┼───────┼────────────── │ │
│   │  🔴 HIGH  │ What does SEO cost? │  A   │ 0.18  │ 0.87  │ Add new       │ │
│   │           │                     │      │       │       │ section       │ │
│   │  🔴 HIGH  │ Benefits of SEO?    │  A   │ 0.45  │ 0.82  │ Add new       │ │
│   │           │                     │      │       │       │ section       │ │
│   │  🟠 MED   │ SEO vs PPC?         │  B   │ 0.55  │ 0.86  │ Expand and    │ │
│   │           │                     │      │       │       │ deepen        │ │
│   │  🟠 MED   │ SEO tools?          │  D   │ 0.62  │ 0.91  │ Match comp    │ │
│   │           │                     │      │       │       │ quality       │ │
│   │  ⭐ GOLD  │ SEO best practices? │ Gold │ 0.38  │ 0.41  │ Be FIRST to   │ │
│   │           │                     │      │       │       │ cover this!   │ │
│   │                                                                         │ │
│   └─────────────────────────────────────────────────────────────────────────┘ │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

**UX Notes:**
- Heatmap is a **Plotly interactive chart** — hover shows exact score + best matching chunk
- Color intensity represents coverage strength (green = strong, red = missing)
- Gap types are color-coded badges
- **Gold Opportunities** have a **star glow animation** — these are the highest-value actions
- Clicking any gap row navigates to the **Evidence page** for that gap

---

### PAGE 6: 🧾 RAG Evidence Engine

> **Purpose:** For each gap, show the EXACT competitor paragraphs that answer the missing question.

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                                                                              │
│   🧾 RAG EVIDENCE — Content Gap Proof                                       │
│   ──────────────────────────────────────────────────────────────────────     │
│                                                                              │
│   Filter: [All Gaps ▼]  [Type A ▼]  [Sorted by: Priority ▼]                │
│                                                                              │
│   ┌─ EVIDENCE CARD ─────────────────────────────────────────────────────┐   │
│   │                                                                      │   │
│   │  🔴 GAP: "What does SEO cost?"                                      │   │
│   │  Type A — Missing · Your coverage: 0.18 · Best competitor: 0.87     │   │
│   │                                                                      │   │
│   │  ── Evidence #1 ──────────────────────────── Similarity: 0.87 ────  │   │
│   │  │                                                                │  │   │
│   │  │  "SEO costs typically range from $500 to $5,000 per month for  │  │   │
│   │  │   small businesses. Enterprise SEO can cost $10,000+ monthly.  │  │   │
│   │  │   Key factors include: website size, competition level,        │  │   │
│   │  │   industry, and whether you hire an agency or do it in-house.  │  │   │
│   │  │   Most businesses see ROI within 6-12 months of consistent     │  │   │
│   │  │   SEO investment."                                             │  │   │
│   │  │                                                                │  │   │
│   │  │  📍 Source: competitor1.com/seo-tips                           │  │   │
│   │  │  📂 Section: "SEO Pricing Guide" (H2)                         │  │   │
│   │  │  ✅ Faithfulness: 0.91 (verified — directly answers question)  │  │   │
│   │  └────────────────────────────────────────────────────────────────┘  │   │
│   │                                                                      │   │
│   │  ── Evidence #2 ──────────────────────────── Similarity: 0.82 ────  │   │
│   │  │                                                                │  │   │
│   │  │  "The average SEO budget for small businesses in 2026 is       │  │   │
│   │  │   $1,500/month. Free SEO is possible but time-intensive:       │  │   │
│   │  │   expect 20-40 hours/month of DIY work. Paid tools like       │  │   │
│   │  │   Ahrefs ($99/mo) and SEMrush ($129/mo) are common expenses." │  │   │
│   │  │                                                                │  │   │
│   │  │  📍 Source: competitor2.com/seo-complete                       │  │   │
│   │  │  📂 Section: "What Does SEO Really Cost?" (H2)                │  │   │
│   │  │  ✅ Faithfulness: 0.88 (verified)                              │  │   │
│   │  └────────────────────────────────────────────────────────────────┘  │   │
│   │                                                                      │   │
│   │  💡 RECOMMENDATION: Add a dedicated "SEO Pricing & Cost" section    │   │
│   │     covering monthly budgets, DIY vs agency costs, and expected ROI │   │
│   │     timeline. Use the evidence above as a reference for content     │   │
│   │     completeness — do NOT copy.                                     │   │
│   │                                                                      │   │
│   └──────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│   ┌─ EVIDENCE CARD ─────────────────────────────────────────────────────┐   │
│   │                                                                      │   │
│   │  ⭐ GOLD OPPORTUNITY: "SEO best practices?"                         │   │
│   │  Nobody covers this well! · Your coverage: 0.38 · Best: 0.41       │   │
│   │                                                                      │   │
│   │  No strong evidence found in any competitor page.                    │   │
│   │  This is YOUR opportunity — be the first to create a comprehensive  │   │
│   │  "SEO Best Practices" section. AI engines will have no choice but   │   │
│   │  to cite you as the primary source.                                  │   │
│   │                                                                      │   │
│   │  ✨ Suggested outline:                                               │   │
│   │  • Define 5-10 actionable best practices                            │   │
│   │  • Include examples and data for each                               │   │
│   │  • Format as a numbered list (AI-friendly structure)                 │   │
│   │  • Add expert quotes or cited statistics                            │   │
│   │                                                                      │   │
│   └──────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

**UX Notes:**
- Evidence cards have a **quoted text style** with left border accent
- Source attribution always visible (URL + section heading)
- Faithfulness badge shows if evidence genuinely answers the question
- Gold Opportunity cards have a **special golden border glow**
- Filter bar at top lets users focus on specific gap types

---

### PAGE 7: 📄 Unified Report & Export

> **Purpose:** Combined final report with all scores, action plan, and export options.

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                                                                              │
│   📄 UNIFIED VISIBILITY REPORT                                              │
│   ──────────────────────────────────────────────────────────────────────     │
│                                                                              │
│   ┌──────────────────────────────────────────────────────────────────────┐   │
│   │                                                                      │   │
│   │      ┌───────────┐    ┌───────────┐    ┌───────────┐                │   │
│   │      │ TECHNICAL │    │    GEO    │    │  CONTENT  │                │   │
│   │      │    SEO    │    │RETRIEVAL  │    │ COVERAGE  │                │   │
│   │      │    82     │    │    76     │    │    68     │                │   │
│   │      │  / 100    │    │  / 100    │    │  / 100    │                │   │
│   │      └───────────┘    └───────────┘    └───────────┘                │   │
│   │                                                                      │   │
│   │                    ┌─────────────────┐                               │   │
│   │                    │    UNIFIED      │                               │   │
│   │                    │  VISIBILITY     │                               │   │
│   │                    │     SCORE       │                               │   │
│   │                    │                 │                               │   │
│   │                    │      72         │                               │   │
│   │                    │    / 100        │                               │   │
│   │                    │                 │                               │   │
│   │                    │  = 0.5×76       │                               │   │
│   │                    │  + 0.5×68       │                               │   │
│   │                    └─────────────────┘                               │   │
│   │                                                                      │   │
│   └──────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│   ┌─ BEFORE / AFTER COMPARISON (Previous audit: Sep 15, 2026) ───────────┐  │
│   │                                                                       │  │
│   │   Metric              │  Before  │  After   │ Change                  │  │
│   │   ────────────────────┼──────────┼──────────┼────────                 │  │
│   │   Technical SEO       │    65    │    82    │  +17 ↑  🟢             │  │
│   │   GEO Retrieval       │    58    │    76    │  +18 ↑  🟢             │  │
│   │   Content Coverage    │    42    │    68    │  +26 ↑  🟢             │  │
│   │   Unified Score       │    50    │    72    │  +22 ↑  🟢             │  │
│   │   Content Gaps        │    8     │    5     │   -3 ↓  🟢             │  │
│   │   Gold Opportunities  │    4     │    2     │   -2 ↓  🟢             │  │
│   │                                                                       │  │
│   └───────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
│   ┌─ PRIORITIZED ACTION PLAN ────────────────────────────────────────────┐  │
│   │                                                                       │  │
│   │  🔴 HIGH PRIORITY                                                     │  │
│   │  ┌──────────────────────────────────────────────────────────────────┐ │  │
│   │  │ 1. Add "SEO Pricing" section          Impact: +8  Effort: ██░░ │ │  │
│   │  │    Gap Type A · Evidence from 2 competitors · Module: Coverage  │ │  │
│   │  ├──────────────────────────────────────────────────────────────────┤ │  │
│   │  │ 2. Add canonical URL tag              Impact: +3  Effort: █░░░ │ │  │
│   │  │    Technical SEO fix · 5 seconds to implement                   │ │  │
│   │  ├──────────────────────────────────────────────────────────────────┤ │  │
│   │  │ 3. Add "Benefits of SEO" section      Impact: +6  Effort: ██░░ │ │  │
│   │  │    Gap Type A · Evidence from 3 competitors · Module: Coverage  │ │  │
│   │  └──────────────────────────────────────────────────────────────────┘ │  │
│   │                                                                       │  │
│   │  🟠 MEDIUM PRIORITY                                                   │  │
│   │  ┌──────────────────────────────────────────────────────────────────┐ │  │
│   │  │ 4. Expand "SEO vs PPC" section        Impact: +4  Effort: ██░░ │ │  │
│   │  │ 5. Convert long paragraphs to lists   Impact: +3  Effort: █░░░ │ │  │
│   │  │ 6. Improve heading relevance (3 chunks)Impact: +5  Effort: █░░░│ │  │
│   │  └──────────────────────────────────────────────────────────────────┘ │  │
│   │                                                                       │  │
│   │  🟢 LOW PRIORITY                                                      │  │
│   │  ┌──────────────────────────────────────────────────────────────────┐ │  │
│   │  │ 7. Add FAQPage schema markup          Impact: +2  Effort: █░░░ │ │  │
│   │  │ 8. Create llms.txt file               Impact: +1  Effort: █░░░ │ │  │
│   │  └──────────────────────────────────────────────────────────────────┘ │  │
│   │                                                                       │  │
│   │  📊 Total Estimated Improvement: +32 points (72 → ~104 capped 100)  │  │
│   │                                                                       │  │
│   └───────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
│   ┌─ SHAREABLE AUDIT SUMMARY ────────────────────────────────────────────┐  │
│   │                                                                       │  │
│   │  📋 Copy-Paste Block:                                      [📋 Copy] │  │
│   │  ┌──────────────────────────────────────────────────────────────────┐ │  │
│   │  │ 🎯 AI Visibility Audit — example.com/blog/seo-guide            │ │  │
│   │  │ Topic: "Complete SEO Guide"                                     │ │  │
│   │  │ Date: Oct 2, 2026                                               │ │  │
│   │  │                                                                  │ │  │
│   │  │ Technical SEO: 82/100 ✅                                        │ │  │
│   │  │ GEO Retrieval: 76/100 🟡                                       │ │  │
│   │  │ Content Coverage: 68/100 🟡                                     │ │  │
│   │  │ Unified Score: 72/100                                           │ │  │
│   │  │                                                                  │ │  │
│   │  │ Top Action: Add "SEO Pricing" section (+8 est. impact)          │ │  │
│   │  │ Gaps Found: 5 (2 Gold Opportunities)                            │ │  │
│   │  └──────────────────────────────────────────────────────────────────┘ │  │
│   │                                                                       │  │
│   └───────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
│   ┌─ EXPORT OPTIONS ─────────────────────────────────────────────────────┐  │
│   │                                                                       │  │
│   │  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐      │  │
│   │  │  📑 Export PDF   │  │  📊 Export JSON  │  │  📈 Export CSV  │      │  │
│   │  │                 │  │                  │  │                 │      │  │
│   │  │  Full formatted │  │  Machine-        │  │  Spreadsheet    │      │  │
│   │  │  report for     │  │  readable        │  │  of all chunk   │      │  │
│   │  │  clients &      │  │  for tool        │  │  scores &       │      │  │
│   │  │  presentations  │  │  integration     │  │  coverage data  │      │  │
│   │  │                 │  │                  │  │                 │      │  │
│   │  │  [ Download ]   │  │  [ Download ]    │  │  [ Download ]   │      │  │
│   │  └─────────────────┘  └─────────────────┘  └─────────────────┘      │  │
│   │                                                                       │  │
│   └───────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

### PAGE 8: 📖 Methodology & Transparency

> **Purpose:** Full transparency on how every score is calculated. Builds trust.

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                                                                              │
│   📖 METHODOLOGY — How Every Score is Calculated                            │
│   ──────────────────────────────────────────────────────────────────────     │
│                                                                              │
│   ┌─ TABLE OF CONTENTS ─────────────────────────────────────────────────┐   │
│   │  1. Retrieval Score Formula                                          │   │
│   │  2. Coverage Score Formula                                           │   │
│   │  3. Unified Score Calculation                                        │   │
│   │  4. Gap Classification Logic (Type A/B/C/D/Gold)                     │   │
│   │  5. Priority Score Formula                                           │   │
│   │  6. BM25 vs Dense vs Hybrid (RRF) Explained                         │   │
│   │  7. Stochastic Simulation Methodology                                │   │
│   │  8. ML Scoring (LightGBM) vs Baseline                               │   │
│   │  9. SHAP Feature Importance Explained                                │   │
│   │  10. Faithfulness Verification                                       │   │
│   │  11. AI Citation Spot-Check Guide                                    │   │
│   └──────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│   ┌─ EXAMPLE: RETRIEVAL SCORE FORMULA ───────────────────────────────────┐  │
│   │                                                                       │  │
│   │   GEO_Score = 100 × Σ (freq_c × w_c) / Σ w_c                          │  │
│   │                                                                       │  │
│   │   where:                                                              │  │
│   │   • freq_c = times_in_top_K / simulation_runs                         │  │
│   │   • w_c = 1 / avg_rank_c  (never retrieved → avg_rank = K + 1)        │  │
│   │   • Σ runs over ALL target-page chunks                                │  │
│   │   • 'Retrieval Frequency' card (Page 4) = plain mean of freq_c        │  │
│   │   • Full definition: methodology.md §1.5                              │  │
│   │                                                                       │  │
│   │   Score Bands:                                                        │  │
│   │   ██████ 80-100: Excellent — content robustly retrieved              │  │
│   │   ▓▓▓▓▓▓ 65-79:  Good — most content retrieved consistently         │  │
│   │   ░░░░░░ 50-64:  Fair — retrieval is inconsistent                    │  │
│   │   ▒▒▒▒▒▒  0-49:  Poor — content rarely retrieved by AI              │  │
│   │                                                                       │  │
│   └───────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
│   ┌─ AI CITATION SPOT-CHECK GUIDE ───────────────────────────────────────┐  │
│   │                                                                       │  │
│   │   🔍 How to manually verify if AI engines cite your page:            │  │
│   │                                                                       │  │
│   │   Step 1: Open ChatGPT / Perplexity / Google AI Overview             │  │
│   │   Step 2: Ask the exact sub-questions from your coverage audit        │  │
│   │   Step 3: Check if your URL appears in citations                      │  │
│   │   Step 4: Record results in the tracking table below                  │  │
│   │                                                                       │  │
│   │   ┌──────────────────┬──────────┬───────────┬──────────┐             │  │
│   │   │ Sub-Question     │ ChatGPT  │ Perplexity│ Google AIO│            │  │
│   │   ├──────────────────┼──────────┼───────────┼──────────┤             │  │
│   │   │ What is SEO?     │  ✅ Cited│  ✅ Cited │ ❌ Not   │             │  │
│   │   │ SEO cost?        │  ❌ Not  │  ❌ Not   │ ❌ Not   │             │  │
│   │   │ SEO benefits?    │  ❌ Not  │  ✅ Cited │ ❌ Not   │             │  │
│   │   └──────────────────┴──────────┴───────────┴──────────┘             │  │
│   │                                                                       │  │
│   │   ⚠️ Note: Actual AI citation depends on many factors beyond         │  │
│   │   retrieval readiness. This tool measures readiness, not guarantees.  │  │
│   │                                                                       │  │
│   └───────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

### PAGE 9: 🔗 Backlink Insights

> **Purpose:** Free backlink discovery via CommonCrawl with domain authenticity classification.

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                                                                              │
│   🔗 BACKLINK INSIGHTS (via CommonCrawl CDX — 100% Free)                    │
│   ──────────────────────────────────────────────────────────────────────     │
│                                                                              │
│   ┌─ BACKLINK SUMMARY ──────────────────────────────────────────────────┐   │
│   │                                                                      │   │
│   │   ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                │   │
│   │   │  BACKLINKS  │  │  REFERRING  │  │  DOMAIN     │                │   │
│   │   │   FOUND     │  │  DOMAINS    │  │  QUALITY    │                │   │
│   │   │    127      │  │     34      │  │   72/100    │                │   │
│   │   └─────────────┘  └─────────────┘  └─────────────┘                │   │
│   │                                                                      │   │
│   └──────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│   ┌─ DOMAIN AUTHENTICITY DISTRIBUTION (Pie Chart) ──────────────────────┐   │
│   │                                                                      │   │
│   │          ╭─────────╮                                                 │   │
│   │        ╱  .com 45%  ╲        🟢 .edu       8 (6.3%)                │   │
│   │       │  .edu 6.3%   │       🟢 .gov       3 (2.4%)                │   │
│   │       │  .gov 2.4%   │       🟡 News      12 (9.4%)                │   │
│   │       │  News 9.4%   │       🟡 Blog      28 (22.0%)               │   │
│   │        ╲  Blog 22%  ╱        ⚪ .com      57 (44.9%)               │   │
│   │          ╰─────────╯         🔴 Spam      19 (15.0%)               │   │
│   │                                                                      │   │
│   └──────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│   ┌─ COMPETITOR BACKLINK GAP ────────────────────────────────────────────┐  │
│   │                                                                       │  │
│   │  Domain            │ Your Links │ Comp 1 │ Comp 2 │ Comp 3 │ Gap    │  │
│   │  ──────────────────┼────────────┼────────┼────────┼────────┼─────── │  │
│   │  stanford.edu      │    0       │   3    │   1    │   0    │  -3 🔴 │  │
│   │  moz.com           │    1       │   5    │   4    │   2    │  -4 🔴 │  │
│   │  searchenginejournal│   2       │   2    │   3    │   1    │  -1 🟡 │  │
│   │  wikipedia.org     │    0       │   1    │   2    │   0    │  -2 🔴 │  │
│   │  hubspot.com       │    3       │   2    │   1    │   1    │  +1 🟢 │  │
│   │                                                                       │  │
│   │  💡 You're missing backlinks from stanford.edu and wikipedia.org      │  │
│   │     that your competitors have earned.                                │  │
│   │                                                                       │  │
│   └───────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

### PAGE 10: 🧠 Content Strategy

> **Purpose:** Topic cluster mapping, keyword cannibalization, content freshness, and calendar.

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                                                                              │
│   🧠 CONTENT STRATEGY                                                       │
│   ──────────────────────────────────────────────────────────────────────     │
│                                                                              │
│   ┌─ Tab: [Topic Clusters] [Cannibalization] [Refresh] [Calendar] ───────┐  │
│   │                                                                       │  │
│   │  🌐 TOPIC CLUSTER MAP                                                 │  │
│   │                                                                       │  │
│   │         ┌─────────────────┐                                           │  │
│   │         │   SEO Guide     │  ← PILLAR PAGE                            │  │
│   │         │   (Your Page)   │                                           │  │
│   │         └────────┬────────┘                                           │  │
│   │       ┌──────────┼──────────────────────────┐                         │  │
│   │       │          │          │                │                         │  │
│   │  ┌────▼───┐ ┌────▼───┐ ┌───▼────┐ ┌────────▼────────┐               │  │
│   │  │On-Page │ │Keyword │ │Link    │ │Technical SEO    │               │  │
│   │  │SEO     │ │Research│ │Building│ │                 │               │  │
│   │  │ ✅ 0.92│ │ ✅ 0.80│ │ 🟡 0.74│ │ ✅ 0.83         │               │  │
│   │  └────────┘ └────────┘ └────────┘ └─────────────────┘               │  │
│   │       │                     │                                         │  │
│   │  ┌────▼───┐           ┌────▼───┐     Missing clusters:               │  │
│   │  │Title   │           │Guest   │     🔴 SEO Pricing                   │  │
│   │  │Tags    │           │Posting │     🔴 SEO Benefits                  │  │
│   │  │ ✅ 0.88│           │ 🟡 0.61│     ⭐ SEO Best Practices            │  │
│   │  └────────┘           └────────┘                                      │  │
│   │                                                                       │  │
│   └───────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
│   ┌─ KEYWORD CANNIBALIZATION DETECTION ──────────────────────────────────┐  │
│   │                                                                       │  │
│   │  ⚠️ 2 potential cannibalization issues detected:                      │  │
│   │                                                                       │  │
│   │  1. "on-page SEO" appears in 3 pages with overlapping content        │  │
│   │     └─ Chunks from pages 1, 2, 4 compete for same queries            │  │
│   │     └─ Recommendation: Consolidate into one authoritative page       │  │
│   │                                                                       │  │
│   │  2. "keyword research" covered in 2 pages differently                │  │
│   │     └─ Similar embeddings (cosine sim: 0.87) suggest duplication     │  │
│   │     └─ Recommendation: Differentiate or merge content                │  │
│   │                                                                       │  │
│   └───────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

### PAGE 11: ⚔️ Competitive Comparison

> **Purpose:** Side-by-side your page vs the best competitor across all metrics.

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                                                                              │
│   ⚔️ COMPETITIVE COMPARISON — Your Page vs Best Competitor                  │
│   ──────────────────────────────────────────────────────────────────────     │
│                                                                              │
│   ┌──────────────────────────────────────────────────────────────────────┐   │
│   │                                                                      │   │
│   │    YOUR PAGE                              BEST COMPETITOR            │   │
│   │    example.com/blog/seo-guide             competitor1.com/seo-tips   │   │
│   │                                                                      │   │
│   │    ┌───────────┐         VS          ┌───────────┐                  │   │
│   │    │    72     │                      │    84     │                  │   │
│   │    │  Unified  │                      │  Unified  │                  │   │
│   │    └───────────┘                      └───────────┘                  │   │
│   │                                                                      │   │
│   └──────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│   ┌─ METRIC-BY-METRIC COMPARISON ────────────────────────────────────────┐  │
│   │                                                                       │  │
│   │  Metric               │ You    │ Comp   │ Delta  │ Status            │  │
│   │  ─────────────────────┼────────┼────────┼────────┼──────────         │  │
│   │  Technical SEO        │   82   │   79   │  +3    │ 🟢 You win       │  │
│   │  GEO Retrieval        │   76   │   88   │ -12    │ 🔴 Behind        │  │
│   │  Content Coverage     │   68   │   85   │ -17    │ 🔴 Behind        │  │
│   │  Word Count           │ 2,847  │ 4,231  │ -1,384 │ 🟡 Shorter       │  │
│   │  Chunks               │   62   │   78   │  -16   │ 🟡 Less depth    │  │
│   │  Schema.org Types     │    1   │    3   │   -2   │ 🔴 Behind        │  │
│   │  Avg Retrieval Freq   │  68%   │  82%   │  -14%  │ 🔴 Behind        │  │
│   │  Sub-Qs Covered       │  7/12  │ 11/12  │   -4   │ 🔴 Behind        │  │
│   │  Readability Score    │  52.3  │  61.7  │  -9.4  │ 🟡 Harder read   │  │
│   │  Lists & Tables       │    3   │    8   │   -5   │ 🔴 Behind        │  │
│   │                                                                       │  │
│   └───────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
│   ┌─ WHAT THEY HAVE THAT YOU DON'T ──────────────────────────────────────┐  │
│   │                                                                       │  │
│   │  📌 competitor1.com covers 4 sub-questions you don't:                 │  │
│   │                                                                       │  │
│   │  1. "What does SEO cost?" — Dedicated pricing section (H2)           │  │
│   │  2. "Benefits of SEO?" — 8-point bulleted list with data             │  │
│   │  3. "SEO vs PPC?" — Comparison table with pros/cons                  │  │
│   │  4. "SEO tools?" — Tool recommendation list with pricing             │  │
│   │                                                                       │  │
│   │  📌 Their structural advantages:                                      │  │
│   │  • 3× more lists and tables (AI-friendly formatting)                 │  │
│   │  • FAQPage + HowTo schema (you only have Article)                    │  │
│   │  • Shorter avg sentence length (18.3 vs 24.7 words)                  │  │
│   │  • More external citations to .edu and .gov sources                   │  │
│   │                                                                       │  │
│   └───────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

## 🆕 v2 Pages 12–21 (Added October 2026)

> Same design system as Pages 1–11 (dark navy, teal accent). Every metric shows an **evidence chip**: `[Observed]` `[Simulated]` `[Rule]` `[Estimate]`. Every page works in **mock-data mode** and **live mode**.

### PAGE 12: 🕵️ Competitor Discovery

> **Purpose:** Find and verify competitors; promote them to reference pages.

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  🕵️ COMPETITOR DISCOVERY            Mode: FULL (search + LLM + CommonCrawl)  │
│  ──────────────────────────────────────────────────────────────────────────  │
│  Target: acme-crm.pk   Topic: "CRM software for small business"   🌐 EN/UR   │
│                                                                              │
│  ┌─ DISCOVERED COMPETITORS ─────────────────────────────────────────────┐    │
│  │ #  Domain            Class         Score  SERP  AI-ment  Overlap       │    │
│  │ 1  zoho.com          🟢 Direct      0.81   9/12   7/10     72%  [＋]   │    │
│  │ 2  hubspot.com       🟢 Direct      0.78   8/12   9/10     69%  [＋]   │    │
│  │ 3  bitrix24.com      🟢 Direct      0.64   5/12   3/10     55%  [＋]   │    │
│  │ 4  pcmag.com         🟡 Content     0.52   6/12   2/10     41%  [＋]   │    │
│  │ 5  reddit.com        ⚪ Aggregator  0.30   7/12   1/10      —   [hide] │    │
│  │ 6  wikipedia.org     🔵 Authority   0.28   4/12   5/10      —   [hide] │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
│  Click a row ▶ evidence: queries that surfaced it · AI answers that named it │
│                · your sub-questions it also answers (12 of 17)               │
│                                                                              │
│  ┌─ CONFIRM MY COMPETITORS ─────────────────────────────────────────────┐    │
│  │ you entered: competitor-x.com → ✅ confirmed (0.71, overlap 48%)      │    │
│  │ you entered: random-blog.net  → ⚠️ weak (0.41)                        │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
│                          [ Promote selected → Reference pages ]              │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

### PAGE 13: 🩺 Site Health & AI Crawler View

> **Purpose:** 20-point site audit plus what AI crawlers can actually see.

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  🩺 SITE HEALTH   [ Scorecard | Structure | Redirects | AI Crawler View | Local ]
│  ──────────────────────────────────────────────────────────────────────────  │
│  ┌ SITE HEALTH ┐ ┌ PAGES ┐ ┌ ISSUES ┐ ┌ ORPHANS ┐ ┌ AVG DEPTH ┐             │
│  │   71/100    │ │  86   │ │ 23 ❗  │ │   7     │ │   2.8     │  [Rule]     │
│  └─────────────┘ └───────┘ └────────┘ └─────────┘ └───────────┘             │
│                                                                              │
│  01 Indexing ........ 🟡 3 pages noindex in sitemap                          │
│  02 Robots/Sitemap .. 🟢 OK            03 HTTPS/versions .. 🔴 http→https 2 hops │
│  04 Status codes .... 🔴 9 internal links → 404                              │
│  05 Redirects ....... 🟡 4 chains      06 Canonicals ...... 🟡 6 duplicates  │
│  07 Structure ....... 🟡 7 orphans     10 Images .......... 🟡 18 > 150 KB  │
│  11 Schema .......... 🟡 Org missing sameAs   14 Slugs/H1 ... 🟢 OK         │
│                                                                              │
│  Click depth:  0 ▏█   1 ▏████   2 ▏██████████   3 ▏█████   4+ ▏███ (flag)   │
│                                                                              │
│  ┌─ AI CRAWLER VIEW ───────────────────────────────────────────────────┐     │
│  │ RAW HTML (what AI crawlers read)  │ RENDERED (after JavaScript)      │     │
│  │ <h1>Acme CRM</h1>                 │ Acme CRM                         │     │
│  │ (pricing table missing)           │ 🔴 Pricing table  🔴 Reviews      │     │
│  │ ContentParity 0.58  LinkParity 0.71  MetaParity ✅                   │     │
│  │ Verdict: 🟡 PARTIALLY AI-VISIBLE → use SSR / prerender key pages     │     │
│  └─────────────────────────────────────────────────────────────────────┘     │
│  [ Link graph ◉ ]  [ Export issues → tickets ]                               │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

### PAGE 14: 📡 AI Visibility Tracker

> **Purpose:** Observed Share of Model + simulated mini-answer.

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  📡 AI VISIBILITY   Prompts: 84 (v3)   Providers: Gemini · OpenAI · Ollama   │
│  Repeats: 3   Last run: 15 Oct 2026   n = 756 answers          [ Run again ] │
│  ──────────────────────────────────────────────────────────────────────────  │
│  SHARE OF MODEL (mentions)     [Observed]       95% CI                       │
│  hubspot.com   ████████████████████ 41%         ±3.5                        │
│  zoho.com      ███████████████      33%         ±3.3                        │
│  acme-crm.pk   ██████               12%         ±2.3   ◀ you                 │
│  bitrix24.com  ████                  8%         ±1.9                        │
│                                                                              │
│  By provider:   Gemini 15% │ OpenAI 10% │ Ollama 11%                         │
│  Citation share: 6% │ Position-weighted visibility: 0.07                     │
│                                                                              │
│  ┌─ CITATION GAP (competitor cited, you are not) ─────────────────────────┐  │
│  │ "best CRM for small teams in Pakistan"   zoho ✔ hubspot ✔  you ✘      │  │
│  │ "CRM pricing comparison"                 hubspot ✔          you ✘      │  │
│  └────────────────────────────────────────────────────────────────────────┘  │
│  ┌─ MINI-ANSWER  [Simulated] ─────────────────────────────────────────────┐  │
│  │ Prompt: "CRM pricing comparison"                                       │  │
│  │ "…HubSpot offers a free tier [1]; Zoho starts at … [2] …"              │  │
│  │ Sources: [1] hubspot.com/pricing  [2] zoho.com/crm/pricing             │  │
│  │ Real providers cited you: 0/9 runs │ Simulated: not retrieved          │  │
│  └────────────────────────────────────────────────────────────────────────┘  │
│  ⚠ Small samples show wide intervals. Observed = dated sample, not a ranking.│
└──────────────────────────────────────────────────────────────────────────────┘
```

---

### PAGE 15: ✅ Brand Truth

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  ✅ BRAND TRUTH   What AI says about "Acme CRM" vs what your site says       │
│  ──────────────────────────────────────────────────────────────────────────  │
│  ┌ BRAND TRUTH ┐ ┌ SUPPORTED ┐ ┌ CONTRADICTED ┐ ┌ UNVERIFIABLE ┐             │
│  │  74 / 100   │ │    21     │ │      4  🔴    │ │      9       │ [Observed/Estimate]
│  └─────────────┘ └───────────┘ └──────────────┘ └──────────────┘             │
│  Hallucination rate: 11.8%   (unverifiable ≠ false)                          │
│                                                                              │
│  Claim (from AI answer)              Verdict       Evidence on your site     │
│  "Acme is based in Karachi"          🔴 Contradicted  About: "Lahore, PK"    │
│  "Plans start at $29/month"          🔴 Contradicted  Pricing: "from $19"    │
│  "Offers WhatsApp integration"       🟢 Supported     Features §4            │
│  "Founded in 2015"                   ⚪ Unverifiable  no founding date found │
│  💡 Fix: put city and founding year in Organization schema + About page      │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

### PAGE 16: 🧬 Content Authenticity

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  🧬 CONTENT AUTHENTICITY   [ Signals | Information Gain | Entity Graph | Expert Qs ]
│  ──────────────────────────────────────────────────────────────────────────  │
│  AI-LIKENESS BAND: 🟡 MEDIUM   confidence 0.64   [Estimate]                  │
│  Published false-positive rate on human text: 8% (non-native English: 12%)   │
│  ⚠ Probabilistic signal — not proof of how the text was written.             │
│                                                                              │
│  S1 predictability ▓▓▓▓▓▓░░░░ 0.61   S2 burstiness ▓▓▓▓░░░░░░ 0.38           │
│  S3 diversity      ▓▓▓▓▓░░░░░ 0.52   S4 stock phrases ▓▓▓▓▓▓▓░░░ 0.70       │
│  S5 template sim.  ▓▓▓▓▓▓▓▓░░ 0.81 (12 pages share one skeleton)             │
│  S6 first-hand evidence: ✘ no original data, ✘ no quotes, ✘ no named author  │
│  Top evidence sentences: "In today's fast-paced world…" "Unlock the power…"  │
│                                                                              │
│  GENERIC CONTENT SCORE: 58/100 (lower is better)   drives recommendations   │
│  INFORMATION GAIN by section:  Intro 0.12 🔴 │ Pricing 0.41 🟢 │ FAQ 0.09 🔴 │
│  ENTITY GRAPH:  [Acme]──offers──[WhatsApp CRM]   gap: "Urdu support" defined │
│                 by competitors, never defined by you                         │
│  Expert questions: "What was the biggest rollout problem for a Lahore client?"│
└──────────────────────────────────────────────────────────────────────────────┘
```

---

### PAGE 17: 🧪 Optimization Lab

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  🧪 OPTIMIZATION LAB   [ Playground | Tactic Lab | Fix Pack | Diff ]         │
│  ──────────────────────────────────────────────────────────────────────────  │
│  ┌─ PLAYGROUND ───────────────────────────┬─ LIVE SCORE ─────────────────┐   │
│  │ Section: "Pricing"                      │ Retrieval freq  3/10 → 7/10  │   │
│  │ Acme CRM costs $19 per user per month,  │ Rank vs comps   5th  → 2nd   │   │
│  │ billed annually. Free trial: 14 days.   │ Answer-first    ✘    → ✔     │   │
│  │ ▌                                       │ SHAP: +list +number −fluff   │   │
│  └────────────────────────────────────────┴───────────────────────────────┘   │
│  ┌─ TACTIC LAB (measured lift, 95% CI) ──────────────────────────────────┐   │
│  │ Answer-first rewrite      +2.8 [+1.9, +3.7] ✅                         │   │
│  │ Add statistic [ADD STAT]  +1.6 [+0.8, +2.4] ✅ (placeholder, fill real)│   │
│  │ Add table                 +1.2 [+0.3, +2.1] ✅                         │   │
│  │ Keyword stuffing (ctrl)   +0.1 [−0.6, +0.8] ➖ control OK              │   │
│  └───────────────────────────────────────────────────────────────────────┘   │
│  FIX PACK ▸ meta ✔ JSON-LD ✔ FAQ ✔ llms.txt ✔ robots ✔ sitemap ✔ redirects ✔ │
│  alt-text ✔ expert Qs ✔ content brief ✔              [ ⬇ Download .zip ]     │
│  DIFF: Added FAQ block +6 · Removed intro −2          (snapshot 08 Oct → 15 Oct)
└──────────────────────────────────────────────────────────────────────────────┘
```

---

### PAGE 18: 📱 Experience & Images

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  📱 EXPERIENCE & IMAGES                                                       │
│  ┌─ MOBILE (390×844) ──────────┐ ┌─ CORE WEB VITALS (field) ───────────────┐ │
│  │ [screenshot]                │ │ LCP 2.1 s 🟢   INP 280 ms 🔴   CLS 0.04 🟢│ │
│  │ ✘ horizontal scroll         │ │ TTFB 0.9 s 🟡   Lab: 74/100             │ │
│  │ ✘ body text 13 px           │ └──────────────────────────────────────────┘ │
│  │ ✘ 6 tap targets < 48 px     │ ┌─ IMAGES ────────────────────────────────┐ │
│  │ ✘ full-screen pop-up        │ │ 🔴 hero.png 2.4 MB (use WebP)            │ │
│  └─────────────────────────────┘ │ 🔴 banner has text only in image (OCR)   │ │
│                                  │ 🟡 alt "image1" ≠ image content          │ │
│                                  │ 💡 suggested alt: "Team using CRM dashboard"│ │
│                                  └──────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

### PAGE 19: 📈 Monitoring & Search Console

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  📈 MONITORING   [ Trends | Alerts | Search Console | Integrations ]         │
│  Visibility (Share of Model) weekly:  ▂▃▃▄▅▅▃▂  ← drop after 03 Oct          │
│  🔔 ALERT: SoM −9 pts (rule + change-point agree)                            │
│     Likely cause: snapshot diff 03 Oct — FAQ block removed (−6 retrieval)    │
│  ┌─ SEARCH CONSOLE QUICK WINS [Observed] ────────────────────────────────┐   │
│  │ Query                   Pos   Impr   CTR   Action                      │   │
│  │ crm for small business  7.2   4,100  0.9%  Rewrite title/meta          │   │
│  │ best crm pakistan       11.4  2,300  0.4%  Add answer-first section    │   │
│  └───────────────────────────────────────────────────────────────────────┘   │
│  Baseline saved: 08 Oct 2026   Digest: weekly → email + Slack                │
│  [ Create GitHub issues ] [ Install Chrome extension ] [ Connect MCP ]       │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

### PAGE 20: 💬 SEO Copilot

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  💬 SEO COPILOT   (answers cite audit items or official documentation)       │
│  You:  Why is my pricing section rarely retrieved?                           │
│  Copilot: Three reasons from your audit:                                     │
│   1. Answer is in paragraph 5, not the first sentence  [Audit ▸ Retrieval #12]│
│   2. Pricing is rendered only by JavaScript            [Audit ▸ AI Crawler View]│
│   3. Competitors state exact prices in a table         [Audit ▸ RAG Evidence] │
│   Official guidance on structured data: [Docs ▸ Structured data intro]       │
│  You:  Will this guarantee a citation?                                       │
│  Copilot: No. I have no evidence that any change guarantees citations; see   │
│           Validation (Page 21) for how well scores track observed citations. │
│  [ Ask something…                                              ]  ➤          │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

### PAGE 21: 🔬 Validation & Benchmarks

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  🔬 VALIDATION & BENCHMARKS                                                  │
│  SIMULATOR vs REALITY  (n = 2,140 page×prompt pairs, 9 topics)               │
│    Spearman ρ = 0.52 [0.46, 0.58]      ML scorer AUROC = 0.71 (held-out sites)│
│    ML vs baseline heuristic: +0.06 AUROC → ML shown ✅                       │
│  CALIBRATION  ECE 0.04 · Conformal coverage @90% = 89.4% ✅                  │
│  DEFECT BENCHMARK (312 fixtures)   Precision/Recall by check                 │
│    robots 1.00/1.00 · canonical 0.96/0.92 · redirects 0.98/0.95 · soft404 0.84/0.71 ⚠
│  ABLATION  NDCG@10:  BM25 0.61 · Dense 0.66 · Hybrid 0.70 · +Rerank 0.74     │
│  URDU  Recall@5:  e5-multi 0.78 · BGE-M3 0.82 · en-small 0.31                │
│  INDUSTRY PERCENTILE (n=412 sites): Site Health 71 → 64th percentile         │
│  Known limitations: provider drift · small n · Roman Urdu experimental       │
│  (example numbers shown for layout — real values come from Module 23)        │
└──────────────────────────────────────────────────────────────────────────────┘
```

> **Page 1 addendum (inputs added in v2):** ☐ Discover competitors · ☐ Site Crawl (cap 100) · Language: EN / UR / Auto · ☐ Observed AI tracking (needs keys) · Provider keys (optional) · ☐ Connect Search Console · Experience audit: ☐ Mobile ☐ Images. **Page 7 addendum:** role-based export (Executive / Developer / Content), Observed-vs-Simulated sections, uncertainty intervals, 30-60-90 roadmap. **Page 8 addendum:** methodology for Modules 11–24 and Known Limitations.

---
## ⚙️ Complete Backend Flow — Pipeline Architecture

### End-to-End System Flow (What Happens When You Click "Start Audit")

```mermaid
flowchart TD
    A["🖱️ User Clicks 'Start Audit'"] --> B["Streamlit Frontend"]
    B -->|"POST /api/audit"| C["FastAPI Backend"]
    C --> D["Job Manager\n(Create Job in SQLite)"]
    D --> E["Return job_id\n(Instant Response ~200ms)"]
    E --> B
    
    D -->|"Background Task"| F["Audit Orchestrator"]
    
    F --> G["STAGE 1: CRAWL\n~5-15s per page"]
    G --> G1["URL Validation\n(SSRF protection)"]
    G1 --> G2["robots.txt Check\n(Ethical compliance)"]
    G2 --> G3["Cache Check\n(Skip if fresh <24h)"]
    G3 -->|"Not Cached"| G4["HTTP Fetch\n(httpx async, 3 parallel)"]
    G3 -->|"Cached"| G5["Return Cached Data"]
    G4 --> G6["Content Extraction\n(Trafilatura → BS4 fallback)"]
    G4 -->|"JS Needed"| G7["Playwright Fallback"]
    G7 --> G6
    G6 --> G8["Store PageData\n(SQLite + File Cache)"]
    
    G8 --> H["STAGE 2: CHUNK\n~1s"]
    H --> H1["Split by H1/H2/H3"]
    H1 --> H2["RecursiveCharacter\nTextSplitter\n(300 words, 50 overlap)"]
    H2 --> H3["Extract 15+ Features\nper Chunk"]
    H3 --> H4["Validate\n(≥20 words, not boilerplate)"]
    H4 --> H5["Store Chunks\n(SQLite)"]
    
    H5 --> I["STAGE 3: EMBED\n~2-5s"]
    I --> I1["Content Hash Check\n(SHA256)"]
    I1 -->|"Not Cached"| I2["Batch Embed\n(BGE-small-en, batch=32)"]
    I1 -->|"Cached"| I3["Return Cached Embedding"]
    I2 --> I4["384-dim Vectors\n(L2 normalized)"]
    I4 --> I5["Store in ChromaDB\n(audit_{id}_chunks)"]
    
    I5 --> J["STAGE 4: TECHNICAL SEO\n~0.3s"]
    J --> J1["12+ Automated Checks"]
    J1 --> J2["GEO Readiness Checks\n(AI bots, llms.txt)"]
    J2 --> J3["Calculate Tech SEO Score\n(0-100)"]
    
    J3 --> K["STAGE 5: RETRIEVAL AUDIT\n~3-8s"]
    K --> K1["Generate Query Variations\n(LLM or Templates)"]
    K1 --> K2["Stochastic Simulation\n(N=10 runs)"]
    K2 --> K3["BM25 Retrieval"]
    K2 --> K4["Dense Retrieval\n(ChromaDB)"]
    K2 --> K5["Hybrid RRF\n(BM25 + Dense)"]
    K3 & K4 & K5 --> K6["Calculate Frequency\n& Consistency"]
    K6 --> K7["ML/Baseline Scoring\nper Chunk"]
    K7 --> K8["SHAP Explanations\n(if ML model trained)"]
    K8 --> K9["Generate Fix\nSuggestions"]
    
    K9 --> L["STAGE 6: COVERAGE\n~3-10s"]
    L --> L1["Topic Decomposition\n(10-25 sub-questions)"]
    L1 --> L2["For Each Sub-Q × Page:\nCalculate Coverage Score"]
    L2 --> L3["Build Coverage Matrix"]
    L3 --> L4["Detect Gaps\n(Type A/B/C/D)"]
    L4 --> L5["Find Gold\nOpportunities"]
    
    L5 --> M["STAGE 7: RAG EVIDENCE\n~2-5s"]
    M --> M1["For Each Gap:\nQuery ChromaDB"]
    M1 --> M2["Retrieve Top-5\nCompetitor Chunks"]
    M2 --> M3["Rank by Relevance"]
    M3 --> M4["Faithfulness Check\n(RAGAS or Similarity)"]
    M4 --> M5["Format Evidence\nCards"]
    
    M5 --> N["STAGE 8: REPORT\n~1s"]
    N --> N1["Combine Scores\n(Weighted: 0.5 × GEO + 0.5 × Coverage)"]
    N1 --> N2["Generate\nRecommendations"]
    N2 --> N3["Prioritize Actions\n(Severity × Relevance × Evidence ÷ Effort)"]
    N3 --> N4["Store Complete\nReport (SQLite)"]
    
    N4 --> O["✅ AUDIT COMPLETE"]
    O --> P["Streamlit Auto-Navigates\nto Results Pages"]

    style A fill:#64FFDA,color:#0A192F
    style O fill:#00C896,color:#0A192F
    style G fill:#1D3461,color:#CCD6F6
    style H fill:#1D3461,color:#CCD6F6
    style I fill:#1D3461,color:#CCD6F6
    style J fill:#1D3461,color:#CCD6F6
    style K fill:#1D3461,color:#CCD6F6
    style L fill:#1D3461,color:#CCD6F6
    style M fill:#1D3461,color:#CCD6F6
    style N fill:#1D3461,color:#CCD6F6
```

---

## 🔄 Backend API Flow — Request/Response Lifecycle

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        BACKEND API ARCHITECTURE                             │
│                                                                             │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                     STREAMLIT FRONTEND                                │  │
│  │                                                                       │  │
│  │   api_client.py ──── async HTTP ──── @st.cache_data (TTL)            │  │
│  │        │                                                              │  │
│  └────────┼──────────────────────────────────────────────────────────────┘  │
│           │ HTTP/REST                                                       │
│  ┌────────▼──────────────────────────────────────────────────────────────┐  │
│  │                      FASTAPI BACKEND                                  │  │
│  │                                                                       │  │
│  │  ┌─ Middleware Stack ──────────────────────────────────────────────┐  │  │
│  │  │  1. Rate Limiter (10 req/min)                                   │  │  │
│  │  │  2. Request Logger (timing, status)                             │  │  │
│  │  │  3. Error Handler (all exceptions → safe JSON response)        │  │  │
│  │  └────────────────────────────────────────────────────────────────┘  │  │
│  │                                                                       │  │
│  │  ┌─ API Routes ────────────────────────────────────────────────────┐  │  │
│  │  │                                                                  │  │  │
│  │  │  POST /api/audit           → Start full audit pipeline          │  │  │
│  │  │  GET  /api/audit/{id}      → Get audit summary + status         │  │  │
│  │  │  GET  /api/audit/{id}/status → Progress (stage, %)              │  │  │
│  │  │  POST /api/audit/{id}/cancel → Cancel running audit             │  │  │
│  │  │                                                                  │  │  │
│  │  │  POST /api/crawl           → Standalone URL crawl               │  │  │
│  │  │  GET  /api/crawl/{id}      → Crawl results                     │  │  │
│  │  │                                                                  │  │  │
│  │  │  GET  /api/audit/{id}/retrieval  → Module 2 results             │  │  │
│  │  │  GET  /api/audit/{id}/coverage   → Module 3 results             │  │  │
│  │  │  GET  /api/audit/{id}/evidence   → RAG evidence                 │  │  │
│  │  │  GET  /api/audit/{id}/report     → Unified report (JSON)        │  │  │
│  │  │                                                                  │  │  │
│  │  │  GET  /api/audit/{id}/export/pdf  → Download PDF                │  │  │
│  │  │  GET  /api/audit/{id}/export/json → Download JSON               │  │  │
│  │  │  GET  /api/audit/{id}/export/csv  → Download CSV                │  │  │
│  │  │                                                                  │  │  │
│  │  │  POST /api/evaluation/run   → Run experiment                    │  │  │
│  │  │  GET  /api/evaluation/{id}  → Experiment results                │  │  │
│  │  │                                                                  │  │  │
│  │  │  GET  /api/health           → System health check               │  │  │
│  │  │                                                                  │  │  │
│  │  └──────────────────────────────────────────────────────────────────┘  │  │
│  │                                                                       │  │
│  │  ┌─ Services ──────────────────────────────────────────────────────┐  │  │
│  │  │                                                                  │  │  │
│  │  │  Audit Orchestrator ──── THE critical service                    │  │  │
│  │  │      │                                                           │  │  │
│  │  │      ├── Crawler Engine          (core/crawler/)                 │  │  │
│  │  │      ├── Chunker Engine          (core/chunker/)                 │  │  │
│  │  │      ├── Embedder Engine         (core/embedder/)                │  │  │
│  │  │      ├── Technical SEO Engine    (core/seo/)                     │  │  │
│  │  │      ├── Retrieval Engine        (core/retrieval/)               │  │  │
│  │  │      ├── Topic Decomposer       (core/topic_decomposer/)        │  │  │
│  │  │      ├── Coverage Analyzer       (core/coverage/)                │  │  │
│  │  │      ├── RAG Evidence Engine     (core/rag/)                     │  │  │
│  │  │      ├── ML Scorer              (core/ml_scorer/)                │  │  │
│  │  │      └── Report Engine          (core/report/)                   │  │  │
│  │  │                                                                  │  │  │
│  │  │  Job Manager ──── Create / Update / Cancel jobs                  │  │  │
│  │  │  Report Generator ──── PDF / JSON / CSV export                   │  │  │
│  │  │  Evaluation Service ──── Run experiments                         │  │  │
│  │  │                                                                  │  │  │
│  │  └──────────────────────────────────────────────────────────────────┘  │  │
│  │                                                                       │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                      PERSISTENCE LAYER                                │  │
│  │                                                                       │  │
│  │  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────┐  │  │
│  │  │  SQLite (WAL)    │  │  ChromaDB       │  │  File System        │  │  │
│  │  │  ───────────     │  │  ──────────     │  │  ──────────────     │  │  │
│  │  │  • Jobs          │  │  • Chunk        │  │  • Raw HTML         │  │  │
│  │  │  • Pages         │  │    Embeddings   │  │    snapshots        │  │  │
│  │  │  • Chunks        │  │    (384-dim)    │  │  • LightGBM         │  │  │
│  │  │  • SubQuestions  │  │  • Query        │  │    model (.pkl)     │  │  │
│  │  │  • Retrieval     │  │    Embeddings   │  │  • PDF reports      │  │  │
│  │  │    Results       │  │  • Per-audit    │  │  • JSON/CSV         │  │  │
│  │  │  • Coverage      │  │    collections  │  │    exports          │  │  │
│  │  │    Results       │  │                 │  │                     │  │  │
│  │  │  • Evidence      │  │                 │  │                     │  │  │
│  │  │  • AuditEvents   │  │                 │  │                     │  │  │
│  │  │  • Crawl Cache   │  │                 │  │                     │  │  │
│  │  │  • LLM Cache     │  │                 │  │                     │  │  │
│  │  └─────────────────┘  └─────────────────┘  └─────────────────────┘  │  │
│  │                                                                       │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 📊 Business Flow — How Value is Delivered

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         BUSINESS VALUE FLOW                                 │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │ PHASE 1: PROBLEM IDENTIFICATION                                     │   │
│  │ ─────────────────────────────────                                   │   │
│  │                                                                     │   │
│  │ User notices:                                                       │   │
│  │ • Declining organic traffic                                         │   │
│  │ • AI engines not citing their content                               │   │
│  │ • Competitors appearing in AI answers                               │   │
│  │ • No tool exists to diagnose GEO issues                             │   │
│  │                                                                     │   │
│  │                         ▼                                           │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │ PHASE 2: AUDIT EXECUTION (60-90 seconds)                           │   │
│  │ ───────────────────────────────────────                             │   │
│  │                                                                     │   │
│  │ ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐            │   │
│  │ │  Crawl   │──│  Analyze │──│ Compare  │──│  Report  │            │   │
│  │ │  Pages   │  │  Content │  │  vs Comp │  │ & Advise │            │   │
│  │ └──────────┘  └──────────┘  └──────────┘  └──────────┘            │   │
│  │  4 pages       247 chunks    15 sub-Qs     8 actions               │   │
│  │  crawled       analyzed      evaluated     prioritized             │   │
│  │                                                                     │   │
│  │                         ▼                                           │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │ PHASE 3: INSIGHT DELIVERY                                           │   │
│  │ ────────────────────────                                            │   │
│  │                                                                     │   │
│  │ User receives:                                                      │   │
│  │                                                                     │   │
│  │  ┌───────────────────────────────────────────────────┐              │   │
│  │  │ 1. THREE SCORES                                    │              │   │
│  │  │    Technical SEO: 82/100                           │              │   │
│  │  │    GEO Retrieval: 76/100                           │              │   │
│  │  │    Content Coverage: 68/100                        │              │   │
│  │  │    → Unified: 72/100                               │              │   │
│  │  ├───────────────────────────────────────────────────┤              │   │
│  │  │ 2. GAP ANALYSIS                                    │              │   │
│  │  │    5 gaps found (3 critical, 2 medium)             │              │   │
│  │  │    2 Gold Opportunities (nobody covers these!)     │              │   │
│  │  ├───────────────────────────────────────────────────┤              │   │
│  │  │ 3. EVIDENCE                                        │              │   │
│  │  │    Exact competitor paragraphs proving each gap    │              │   │
│  │  │    Faithfulness-verified evidence cards             │              │   │
│  │  ├───────────────────────────────────────────────────┤              │   │
│  │  │ 4. ACTION PLAN                                     │              │   │
│  │  │    8 prioritized recommendations                   │              │   │
│  │  │    Estimated impact per action                     │              │   │
│  │  │    Effort level (1-5 scale)                        │              │   │
│  │  ├───────────────────────────────────────────────────┤              │   │
│  │  │ 5. EXPORTS                                         │              │   │
│  │  │    PDF for clients · JSON for tools · CSV for data │              │   │
│  │  └───────────────────────────────────────────────────┘              │   │
│  │                                                                     │   │
│  │                         ▼                                           │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │ PHASE 4: USER TAKES ACTION                                          │   │
│  │ ─────────────────────────                                           │   │
│  │                                                                     │   │
│  │ Content team implements recommendations:                            │   │
│  │ • Adds missing sections (guided by evidence)                        │   │
│  │ • Restructures content (guided by SHAP insights)                    │   │
│  │ • Adds structured data (Schema.org)                                 │   │
│  │ • Creates llms.txt file                                             │   │
│  │ • Targets Gold Opportunities                                        │   │
│  │                                                                     │   │
│  │                         ▼                                           │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │ PHASE 5: RE-AUDIT & TRACK IMPROVEMENT                              │   │
│  │ ────────────────────────────────────                                │   │
│  │                                                                     │   │
│  │ User runs the same audit again:                                     │   │
│  │                                                                     │   │
│  │  Before │ After  │ Change                                           │   │
│  │  ───────┼────────┼──────────                                        │   │
│  │   72    │   89   │  +17 ↑  🟢  (Unified Score)                     │   │
│  │   5     │   1    │   -4 ↓  🟢  (Gaps)                              │   │
│  │   2     │   0    │   -2 ↓  🟢  (Gold Opportunities captured!)      │   │
│  │                                                                     │   │
│  │ ✅ MEASURABLE IMPROVEMENT PROVEN                                    │   │
│  │                                                                     │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 🧩 Data Entity Relationship Diagram

```mermaid
erDiagram
    AuditJob ||--o{ Page : "crawls"
    AuditJob ||--o{ SubQuestion : "generates"
    AuditJob ||--o{ RetrievalResult : "produces"
    AuditJob ||--o{ Evidence : "finds"
    AuditJob ||--o{ Recommendation : "generates"
    AuditJob ||--o{ AuditEvent : "logs"
    
    Page ||--o{ Chunk : "splits into"
    
    Chunk ||--o{ Embedding : "embedded as"
    Chunk ||--o{ RetrievalResult : "retrieved in"
    Chunk ||--o{ Evidence : "source of"
    
    SubQuestion ||--o{ CoverageResult : "scored by"
    SubQuestion ||--o{ Evidence : "evidences"
    
    CoverageResult }o--|| Page : "covers"
    
    Recommendation }o--o{ Evidence : "supported by"
    Recommendation }o--o{ Chunk : "affects"

    AuditJob {
        UUID id PK
        string status
        string topic
        string target_url
        json config_json
        datetime created_at
        datetime completed_at
        float progress
        string stage
    }
    
    Page {
        UUID id PK
        UUID job_id FK
        string url
        string title
        boolean is_target
        int word_count
        string content_hash
        int status_code
    }
    
    Chunk {
        UUID id PK
        UUID page_id FK
        string text
        string heading_path
        int word_count
        float position_ratio
        json features_json
        string content_hash
        string chroma_id
    }
    
    SubQuestion {
        UUID id PK
        UUID job_id FK
        string text
        string category
        string source
    }
    
    CoverageResult {
        UUID id PK
        UUID sub_q_id FK
        UUID page_id FK
        float score
        string level
        string gap_type
        boolean is_gold_opp
    }
    
    RetrievalResult {
        UUID id PK
        UUID job_id FK
        string query
        UUID chunk_id FK
        string method
        int rank
        float score
        float frequency
    }
    
    Evidence {
        UUID id PK
        UUID job_id FK
        UUID sub_q_id FK
        UUID chunk_id FK
        string text
        float similarity
        string source_url
        float faithfulness
    }
    
    Recommendation {
        UUID id PK
        UUID job_id FK
        string title
        string description
        string priority
        float priority_score
        string source_module
        int estimated_effort
    }
```

---

## 🔒 Security & Ethics Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     SECURITY & ETHICS ARCHITECTURE                          │
│                                                                             │
│  ┌─ INPUT SECURITY ───────────────────────────────────────────────────────┐ │
│  │                                                                         │ │
│  │  User Input ──▶ URL Validation ──▶ SSRF Protection ──▶ Rate Limiter   │ │
│  │                  │                  │                    │              │ │
│  │                  ├─ Valid scheme?   ├─ No localhost?    ├─ < 10 req/min│ │
│  │                  ├─ Valid host?     ├─ No private IPs?  ├─ < 3 audits  │ │
│  │                  ├─ < 2048 chars?   ├─ No internal nets? ├─ < 1MB body │ │
│  │                  └─ UTF-8 valid?   └─ http/https only?  └─ Pass ✅    │ │
│  │                                                                         │ │
│  └─────────────────────────────────────────────────────────────────────────┘ │
│                                                                             │
│  ┌─ ETHICAL CRAWLING ─────────────────────────────────────────────────────┐ │
│  │                                                                         │ │
│  │  Before ANY fetch:                                                      │ │
│  │  1. ✅ Check robots.txt → Respect all Disallow directives              │ │
│  │  2. ✅ Set descriptive User-Agent: "AI-Augmented-SEO-Audit/1.0"       │ │
│  │  3. ✅ Apply crawl delay (default: 1s between requests)                │ │
│  │  4. ✅ Max 3 concurrent requests                                       │ │
│  │  5. ✅ Max 10 pages per domain                                         │ │
│  │  6. ✅ No login bypass attempts                                        │ │
│  │  7. ✅ No CAPTCHA solving (skip page if blocked)                       │ │
│  │  8. ✅ Content-type check (HTML only)                                  │ │
│  │                                                                         │ │
│  └─────────────────────────────────────────────────────────────────────────┘ │
│                                                                             │
│  ┌─ DATA PRIVACY ────────────────────────────────────────────────────────┐  │
│  │                                                                        │  │
│  │  ✅ ALL processing happens locally on user's machine                   │  │
│  │  ✅ ZERO data leaves the machine (unless user opts into cloud LLM)    │  │
│  │  ✅ NO telemetry, no analytics, no phone-home                         │  │
│  │  ✅ API keys stored in .env only (never in code, never in logs)       │  │
│  │  ✅ Users can inspect all stored data via SQLite/ChromaDB              │  │
│  │  ✅ Users can delete any audit and all associated data via API         │  │
│  │                                                                        │  │
│  └────────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│  ┌─ SCORE TRANSPARENCY ──────────────────────────────────────────────────┐  │
│  │                                                                        │  │
│  │  ⚠️  ALL scores labeled "Predicted AI Retrieval Readiness"            │  │
│  │  ⚠️  NEVER labeled as ranking predictions                             │  │
│  │  ⚠️  Baseline vs ML scoring ALWAYS clearly distinguished             │  │
│  │  ⚠️  Methodology page explains every formula                         │  │
│  │  ⚠️  All experiments are reproducible (config snapshots stored)       │  │
│  │                                                                        │  │
│  └────────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## ⚡ Performance & Caching Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        PERFORMANCE ARCHITECTURE                             │
│                                                                             │
│  ┌─ RESPONSE TIME TARGETS ────────────────────────────────────────────────┐ │
│  │                                                                         │ │
│  │  Operation               │  Target   │  Strategy                       │ │
│  │  ────────────────────────┼───────────┼──────────────────────────────── │ │
│  │  Health check            │  < 50ms   │  No DB query, status only      │ │
│  │  Start audit (return ID) │  < 200ms  │  Create job + background task  │ │
│  │  Get status              │  < 100ms  │  Single SQLite read            │ │
│  │  Crawl 1 page            │  < 15s    │  httpx async + timeout         │ │
│  │  Crawl 5 pages           │  < 20s    │  3 concurrent + keep-alive     │ │
│  │  Chunk 5 pages           │  < 1s     │  In-memory, CPU-bound          │ │
│  │  Embed 200 chunks        │  < 5s     │  Batch 32, BGE-small CPU       │ │
│  │  Retrieval (10×5 queries)│  < 8s     │  ChromaDB + BM25 in-memory    │ │
│  │  Coverage (15×5 pages)   │  < 5s     │  Batch ChromaDB queries        │ │
│  │  RAG evidence (10 gaps)  │  < 3s     │  Batch ChromaDB queries        │ │
│  │  Report generation       │  < 1s     │  In-memory computation         │ │
│  │  PDF export              │  < 2s     │  ReportLab streaming           │ │
│  │  ─────────────────────────────────────────────────────────────────    │ │
│  │  FULL AUDIT (3 pages)    │  < 45s    │  Complete pipeline             │ │
│  │  FULL AUDIT (cached)     │  < 15s    │  Skip crawl + embed stages    │ │
│  │                                                                         │ │
│  └─────────────────────────────────────────────────────────────────────────┘ │
│                                                                             │
│  ┌─ 4-LAYER CACHING SYSTEM ──────────────────────────────────────────────┐ │
│  │                                                                         │ │
│  │  Layer 1: URL Crawl Cache                                               │ │
│  │  ┌──────────────────────────────────────────────┐                      │ │
│  │  │  Key: URL → Content hash + data              │                      │ │
│  │  │  TTL: 24 hours (configurable)                │                      │ │
│  │  │  Storage: SQLite                             │                      │ │
│  │  │  Hit rate: ~60% for repeat audits            │                      │ │
│  │  └──────────────────────────────────────────────┘                      │ │
│  │                                                                         │ │
│  │  Layer 2: Embedding Cache                                               │ │
│  │  ┌──────────────────────────────────────────────┐                      │ │
│  │  │  Key: SHA256(chunk_text) → 384-dim vector    │                      │ │
│  │  │  TTL: Permanent (content-addressed)          │                      │ │
│  │  │  Storage: ChromaDB + in-memory LRU           │                      │ │
│  │  │  Hit rate: ~80% for unchanged content        │                      │ │
│  │  └──────────────────────────────────────────────┘                      │ │
│  │                                                                         │ │
│  │  Layer 3: LLM Response Cache                                            │ │
│  │  ┌──────────────────────────────────────────────┐                      │ │
│  │  │  Key: SHA256(prompt) → response text         │                      │ │
│  │  │  TTL: 1 hour (configurable)                  │                      │ │
│  │  │  Storage: SQLite                             │                      │ │
│  │  │  Hit rate: ~50% for same-topic audits        │                      │ │
│  │  └──────────────────────────────────────────────┘                      │ │
│  │                                                                         │ │
│  │  Layer 4: Retrieval Result Cache                                        │ │
│  │  ┌──────────────────────────────────────────────┐                      │ │
│  │  │  Key: (query_hash, method, k) → results     │                      │ │
│  │  │  TTL: Per-audit session (cleared on re-run)  │                      │ │
│  │  │  Storage: In-memory dict                     │                      │ │
│  │  └──────────────────────────────────────────────┘                      │ │
│  │                                                                         │ │
│  └─────────────────────────────────────────────────────────────────────────┘ │
│                                                                             │
│  ┌─ MEMORY PROFILE ──────────────────────────────────────────────────────┐  │
│  │                                                                        │  │
│  │  ┌──────────────────────────────────────────────────────────────────┐ │  │
│  │  │ ████████████████████████████████████████████████ 450 MB TOTAL   │ │  │
│  │  │ ██████████ FastAPI + SQLite (50 MB)                             │ │  │
│  │  │ ██████████████████████████ BGE-small model (130 MB)            │ │  │
│  │  │ ████████████████████ ChromaDB (50-200 MB)                      │ │  │
│  │  │ ████████ BM25 index (10-50 MB)                                 │ │  │
│  │  │ █ LightGBM (5 MB) + SHAP (20 MB)                              │ │  │
│  │  └──────────────────────────────────────────────────────────────────┘ │  │
│  │                                                                        │  │
│  │  Target: ≤ 500 MB total (fits on any modern laptop)                   │  │
│  │                                                                        │  │
│  └────────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 🏗️ Technology Stack Visual

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         TECHNOLOGY STACK ($0)                                │
│                                                                             │
│  ┌─ PRESENTATION LAYER ───────────────────────────────────────────────────┐ │
│  │  Streamlit 1.35+           │  Plotly 5.20+         │  Inter (Font)     │ │
│  │  (11-page dashboard)       │  (interactive charts) │  (Google Fonts)   │ │
│  └────────────────────────────────────────────────────────────────────────┘ │
│                                                                             │
│  ┌─ SERVICE LAYER ────────────────────────────────────────────────────────┐ │
│  │  FastAPI 0.110+   │  Pydantic v2    │  Uvicorn     │  asyncio          │ │
│  │  (REST API)       │  (validation)   │  (ASGI)      │  (background)     │ │
│  └────────────────────────────────────────────────────────────────────────┘ │
│                                                                             │
│  ┌─ CORE ENGINE LAYER ───────────────────────────────────────────────────┐  │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐   │  │
│  │  │ httpx    │ │Trafilatura│ │sentence- │ │rank-bm25 │ │LightGBM  │   │  │
│  │  │(crawl)   │ │(extract) │ │transformers│(BM25)    │ │(ML score)│   │  │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘ └──────────┘   │  │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐   │  │
│  │  │Playwright│ │BS4       │ │BGE-small │ │SHAP      │ │spaCy     │   │  │
│  │  │(JS pages)│ │(parsing) │ │(384-dim) │ │(explain) │ │(NLP)     │   │  │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘ └──────────┘   │  │
│  │  ┌──────────┐ ┌──────────┐                                           │  │
│  │  │ReportLab │ │Ollama    │  (optional local LLM)                     │  │
│  │  │(PDF)     │ │(LLM)    │                                            │  │
│  │  └──────────┘ └──────────┘                                           │  │
│  └────────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│  ┌─ PERSISTENCE LAYER ───────────────────────────────────────────────────┐  │
│  │  SQLite (WAL mode)   │  ChromaDB 0.5+      │  File System Cache      │  │
│  │  + SQLAlchemy 2.0+   │  (vector store)      │  (HTML + models + PDF)  │  │
│  └────────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│  ┌─ DEV TOOLS ────────────────────────────────────────────────────────────┐ │
│  │  Python 3.11+    │  Ruff (lint)    │  pytest (test)    │  Git          │ │
│  └────────────────────────────────────────────────────────────────────────┘ │
│                                                                             │
│  💰 TOTAL COST: $0 — Everything runs locally, no cloud APIs required       │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 🔄 Graceful Degradation Matrix

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     GRACEFUL DEGRADATION PATHS                              │
│                                                                             │
│  Component              │ Available        │ Unavailable                    │
│  ───────────────────────┼──────────────────┼─────────────────────────────── │
│  LLM (Ollama/OpenAI)    │ LLM-powered      │ Deterministic template         │
│                         │ topic decomp     │ fallback (12 sub-Qs)           │
│                         │ (nuanced Qs)     │ + spaCy noun phrases           │
│  ───────────────────────┼──────────────────┼─────────────────────────────── │
│  Playwright             │ JS-rendered      │ httpx + BeautifulSoup          │
│                         │ crawling         │ (static HTML only)             │
│  ───────────────────────┼──────────────────┼─────────────────────────────── │
│  Trained ML Model       │ LightGBM         │ Baseline weighted scoring      │
│  (LightGBM)             │ scoring + SHAP   │ (clearly labeled "BASELINE")   │
│  ───────────────────────┼──────────────────┼─────────────────────────────── │
│  RAGAS Library          │ Faithfulness +   │ Deterministic similarity +     │
│                         │ relevance eval   │ keyword overlap check          │
│  ───────────────────────┼──────────────────┼─────────────────────────────── │
│  Internet Connection    │ Live crawling    │ Use cached data (offline mode) │
│                         │                  │ Clear warning shown            │
│  ───────────────────────┼──────────────────┼─────────────────────────────── │
│  Competitor URLs        │ Full competitive │ Target-only audit              │
│                         │ analysis         │ (no gap comparison)            │
│                                                                             │
│  ⚡ Core Principle: The system ALWAYS works. Optional components enhance   │
│     results but are never required for a complete audit.                    │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 📱 Interaction Micro-Flows

### Flow 1: First-Time User Experience
```
User arrives → Sees clean input form → Enters 1 URL + topic
                                     → No config needed (smart defaults)
                                     → Clicks "Start Audit"
                                     → Watches progress (30-45s)
                                     → Sees scores immediately
                                     → Explores evidence & gaps
                                     → Downloads PDF report
                                     → Total time: ~90 seconds
```

### Flow 2: Power User Re-Audit
```
User arrives → Clicks recent audit in sidebar
             → Selects "Re-Audit" button
             → System uses cached crawl data (skip 15s)
             → Audit completes in ~15s
             → Before/After comparison shown automatically
             → User sees score improvement (+22 points)
             → Exports updated PDF for client
```

### Flow 3: Academic Research Use
```
User arrives → Enters URL + topic + 5 competitor URLs
             → Expands "Advanced Config"
             → Sets: 20 simulation runs, k=10, chunk size 200
             → Starts audit → Reviews results
             → Navigates to Methodology page
             → Runs evaluation experiment (BM25 vs Dense vs Hybrid)
             → Exports JSON for data analysis
             → Cites methodology in research paper
```

---

## 📋 Summary: Design Completeness Checklist

| Component | Status | Description |
|-----------|--------|-------------|
| ✅ Design System | Complete | Colors, typography, components, dark theme |
| ✅ User Journey Map | Complete | End-to-end flow from input to export |
| ✅ All 11 Pages Mocked | Complete | Full wireframes with real data examples |
| ✅ Backend Pipeline | Complete | 9-stage audit flow with timing estimates |
| ✅ API Architecture | Complete | All endpoints, middleware, services |
| ✅ Database Schema | Complete | ER diagram with all entities + relationships |
| ✅ Business Value Flow | Complete | 5-phase value delivery cycle |
| ✅ Caching Architecture | Complete | 4-layer caching with hit rates |
| ✅ Performance Profile | Complete | Target times + memory budget |
| ✅ Security & Ethics | Complete | Input validation + crawling ethics + privacy |
| ✅ Graceful Degradation | Complete | Fallback paths for every component |
| ✅ Technology Stack | Complete | Full stack visualization ($0 cost) |
| ✅ Interaction Micro-Flows | Complete | 3 user persona flows |
| ✅ v2 Pages 12–21 Mocked | Complete | Competitor Discovery, Site Health & AI Crawler View, AI Visibility, Brand Truth, Authenticity, Optimization Lab, Experience, Monitoring/GSC, Copilot, Validation |
| ⏳ v2 Backend/ER/Flow updates | See architecture §9 | New tables, endpoints, orchestrator trace and degradation matrix are specified in `architecture.md` §9 |

---

> **Designed by:** Muhammad Noman Zafar — Project Lead & AI/ML Architect  
> **Team:** The RAG Pack  
> **Document Version:** 2.0 (adds Pages 12–21; v1 content unchanged) · **Last updated:** October 15, 2026  
> **Created:** October 2, 2026  
> **Total Cost:** $0 — Everything runs locally
