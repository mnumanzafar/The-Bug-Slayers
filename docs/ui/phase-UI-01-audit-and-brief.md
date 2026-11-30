# Phase UI-1: Audit & Design Brief

> **Status:** Complete — No code changes.  
> **Goal:** Verify §2 baseline metrics via grep, document current state, and establish the redesign foundation.

---

## 1. Verified Baseline Metrics

| Finding | Spec estimate | Actual (grep-verified) | Notes |
|---|---|---|---|
| Inline `style={{ }}` blocks in JSX | ~444 | **444** ✅ exact | Spread across 35 files |
| Hard-coded hex colors in JSX (excl. mockDataStore) | ~295 | **269** | Close — excludes `mockDataStore.js` and `chartTheme.js` |
| Emoji characters in JSX (line-level matches) | ~155 | **130** (line matches) | 130 lines contain emoji; some lines have 2+ emoji so total chars ≈ 155 |
| `Header.jsx` size | ~28 KB / ~69 inline styles | **28,365 bytes / 739 lines / 69 inline styles** ✅ | Located at `src/components/Layout/Header.jsx` |
| `data-testid` attributes | — | **121 unique values** | Full list preserved below |
| "Page N:" prefix in h1 titles | — | **21 / 21 pages** | Every page uses `Page N:` format |
| Emoji in h1 titles | — | **11 of 21 pages** | Pages 1–10 + P6 have leading emoji; Pages 12–21 mostly clean |
| PAGE_ROUTES with "P1"–"P21" badges | — | **21 routes, all with `badge: "PX"`** | Routes use `group: "core"` vs `group: "v2"` |
| Gradients in CSS | ~4 | **4 gradients** ✅ | All in `components.css` |
| Glow shadows in CSS | — | **1 glow** (`--shadow-glow` in `global.css`) + 5 `box-shadow` | |
| Dual CSS class families | — | **56 `.bs-*` rules + 30 shorthand rules** | `.bs-card` vs `.card`, `.bs-btn-*` vs `.btn-*`, etc. |
| Screen pager developer language | — | **"Screen 1 of 21"** in `App.jsx:82` | `ScreenSequencePager` component |
| CSS file count | — | **2 files** (`global.css` 186 lines, `components.css` 609 lines) | Total: 795 lines CSS |

---

## 2. Inline Styles — Top Offenders

| File | Inline `style={{}}` count | Lines | Priority |
|---|---|---|---|
| Header.jsx | 69 | 739 | 🔴 Critical (mix of extension popup, breadcrumbs, stepper, topbar) |
| TechnicalSEO.jsx | 27 | 172 | 🔴 High (worst ratio: 27 inline vs 17 className) |
| Sidebar.jsx | 26 | 383 | 🟡 Medium |
| InputPage.jsx | 24 | 420 | 🟡 Medium |
| RetrievalChart.jsx | 22 | 176 | 🟡 Medium |
| EvidenceCard.jsx | 19 | 146 | 🟡 Medium |
| BacklinkInsights.jsx | 17 | 138 | 🟡 Medium |
| ProgressBar.jsx | 17 | 138 | 🟡 Medium |
| ActionPlan.jsx | 16 | 137 | 🟡 Medium |
| ContentAudit.jsx | 14 | 80 | 🟡 Medium |
| ContentStrategy.jsx | 13 | 128 | 🟡 Medium |

---

## 3. Page Titles — Current vs Proposed

| Page | Current `<h1>` | Proposed (clean, no emoji, no "Page N:") |
|---|---|---|
| 1 | 🎯 Page 1: New SEO, AEO & GEO Precision Audit | New audit |
| 2 | 📡 Page 2: Crawl Status & Live Orchestrator Trace | Audit progress |
| 3 | 🔍 Page 3: Technical SEO, AEO, GEO, SXO & AIO Readiness | Technical checks |
| 4 | 📊 Page 4: GEO Stochastic Retrieval Audit & SHAP Explainability | AI retrieval audit |
| 5 | 🗺️ Page 5: Content Coverage & Semantic Gap Audit | Content coverage |
| 6 | 🧾 Page 6: RAG Evidence Engine & Sub-Span Proof | Evidence explorer |
| 7 | 📄 Page 7: Unified Visibility Report, 30-60-90 Roadmap & Exports | Audit report |
| 8 | 📖 Page 8: Methodology, Mathematical Formulas & Spot-Check Guide | Methodology |
| 9 | 🔗 Page 9: Backlink Insights & Link Building Opportunities (Modules 7 & 8) | Backlink insights |
| 10 | 🧠 Page 10: Content Strategy, Topic Clusters & Editorial Calendar (Module 9) | Content plan |
| 11 | ⚔️ Page 11: Head-to-Head Competitive Comparison | Compare sites |
| 12 | Page 12: Automated Competitor Discovery & Confirmation | Find competitors |
| 13 | Page 13: Site Health (20-Point Checklist) & AI Crawler View | Site health |
| 14 | Page 14: Multi-Engine AI Visibility & Share-of-Model Tracker | AI visibility |
| 15 | Page 15: Brand Truth & Hallucination Verifier | Brand accuracy |
| 16 | Page 16: Content Authenticity, AI-Likeness & Information Gain | Content originality |
| 17 | Page 17: Interactive Optimization Lab (Playground, GEO Tactic Lab, Fix Pack & Diff) | Optimization lab |
| 18 | Page 18: Experience, Core Web Vitals & Image Intelligence | Mobile & images |
| 19 | Page 19: Continuous Monitoring, Drift Alerts, Search Console & Integrations | Monitoring |
| 20 | Page 20: Grounded SEO & GEO Copilot | Copilot |
| 21 | Page 21: Scientific Validation, Calibration & Benchmark Suite | Validation |

---

## 4. Route Paths (all preserved, no changes)

```
/                         Input & Configuration        (id: 1)
/crawl-status             Crawl Status & Trace         (id: 2)
/technical-seo            Technical SEO & GEO          (id: 3)
/retrieval-audit          GEO Retrieval Audit          (id: 4)
/coverage-audit           Content Coverage Audit       (id: 5)
/rag-evidence             RAG Evidence Engine          (id: 6)
/unified-report           Unified Report & Export      (id: 7)
/methodology              Methodology & Spot-Check     (id: 8)
/backlink-insights        Backlink Insights            (id: 9)
/content-strategy         Content Strategy             (id: 10)
/competitive-comparison   Competitive Comparison       (id: 11)
/competitor-discovery     Competitor Discovery         (id: 12)
/site-health              Site Health & Crawler View   (id: 13)
/ai-visibility            AI Visibility Tracker        (id: 14)
/brand-truth              Brand Truth & Claims         (id: 15)
/content-authenticity     Content Authenticity v2      (id: 16)
/optimization-lab         Optimization Lab             (id: 17)
/experience-images        Experience & Images          (id: 18)
/monitoring-gsc           Monitoring & Search Console  (id: 19)
/seo-copilot              SEO Copilot (RAG)            (id: 20)
/validation-benchmarks    Validation & Benchmarks      (id: 21)
```

---

## 5. Protected `data-testid` Values (121 total)

<details>
<summary>Click to expand full list</summary>

**Page-level (21):**
`page-1-input`, `page-2-crawl-status`, `page-3-technical-seo`, `page-4-retrieval-audit`, `page-5-coverage-audit`, `page-6-rag-evidence`, `page-7-unified-report`, `page-8-methodology`, `page-9-backlink-insights`, `page-10-content-strategy`, `page-11-competitive-comparison`, `page-12-competitor-discovery`, `page-13-site-health`, `page-14-ai-visibility`, `page-15-brand-truth`, `page-16-content-authenticity`, `page-17-optimization-lab`, `page-18-experience-images`, `page-19-monitoring-gsc`, `page-20-seo-copilot`, `page-21-validation-benchmarks`

**Component-level (100):**
`ablation-grid-section`, `ablation-grid-table`, `authenticity-epistemic-disclaimer`, `authenticity-panel-entities`, `authenticity-panel-expert`, `authenticity-panel-infogain`, `authenticity-panel-signals`, `brand-truth-claims-table`, `brand-truth-verdict-filter`, `chrome-extension-trigger`, `citation-gaps-table`, `competitor-status-banner`, `confirm-competitor-error`, `confirm-competitor-input`, `confirm-competitor-submit-btn`, `confirmed-competitors-table`, `copilot-chat-form`, `copilot-chat-log`, `copilot-citation-drawer`, `copilot-question-input`, `copilot-quick-grounded-btn`, `copilot-quick-refusal-btn`, `copilot-send-btn`, `create-github-issue-btn`, `cwv-metrics-card`, `defect-benchmark-section`, `defect-benchmark-table`, `discovered-competitors-table`, `download-fixpack-btn`, `drift-alert-banner`, `entity-graph-table`, `evidence-badge`, `evidence-card`, `expert-questions-list`, `export-site-issues-btn`, `fixpack-artifacts-table`, `flagged-stock-sentences`, `geo-tactics-table`, `gsc-quick-wins-table`, `image-intelligence-section`, `image-intelligence-table`, `integration-action-banner`, `jev-subspan`, `ml-model-comparison-table`, `mobile-viewport-card`, `mock-mode-toggle`, `model-comparison-section`, `monitoring-alerts-table`, `monitoring-panel-alerts`, `monitoring-panel-gsc`, `monitoring-panel-integrations`, `monitoring-panel-trends`, `monitoring-series-table`, `optimization-lab-banner`, `opt-lab-panel-diff`, `opt-lab-panel-fixpack`, `opt-lab-panel-playground`, `opt-lab-panel-tactics`, `playground-markdown-textarea`, `provider-breakdown-table`, `recalculate-playground-btn`, `rediscover-competitors-btn`, `render-parity-diff-table`, `render-parity-verdict`, `run-extension-audit-btn`, `run-tactic-lab-btn`, `run-visibility-btn`, `score-card`, `section-infogain-table`, `send-slack-digest-btn`, `sidebar-collapse-toggle`, `sidebar-drawer`, `simulated-mini-answer-card`, `site-health-checks-table`, `site-health-panel-crawler`, `site-health-panel-local`, `site-health-panel-redirects`, `site-health-panel-scorecard`, `site-health-panel-structure`, `som-brand-table`, `start-audit-btn`, `ticket-export-banner`, `urdu-benchmark-section`, `urdu-benchmark-table`, `visibility-provider-select`, `visibility-repeats-select`, `visibility-run-banner`

**Dynamic pattern test-ids (prefix-based):**
`authenticity-tab-{id}`, `claim-row-{id}`, `competitor-row-{id}`, `copilot-citation-pill-{idx}-{cidx}`, `copilot-message-{idx}`, `monitoring-tab-{id}`, `opt-lab-tab-{id}`, `promote-competitor-btn-{id}`, `site-health-tab-{id}`, `why-competitor-btn-{id}`, `competitor-reasons-{id}`

</details>

---

## 6. Current Architecture Issues

### A. Header.jsx is a monolith (739 lines, 28 KB)
Contains **5 unrelated concerns** in one file:
1. Standard top bar (logo, mock toggle, breadcrumbs)
2. Language/RTL toggle
3. 5-step workflow stepper
4. **Full Chrome Extension popup demo** (~400 lines: form, presets, live DOM fetch, scoring engine, verified state, floating badge)
5. Score display with color-coded bands

**Plan:** Extract into `Topbar`, `Breadcrumb`, `WorkflowStepper`, and relocate extension popup to Help menu drawer or Monitoring integrations tab.

### B. Dual CSS class system
- `components.css` defines both `.bs-card` (line ~6) and `.card` (line ~350)
- Both do roughly the same thing with slightly different shadows/borders
- Pages 1–11 mostly use `.bs-*`; Pages 12–21 mostly use `.card`, `.btn-*`, `.data-table`

**Plan:** Unify under one system in `src/components/ui/` CSS Modules.

### C. No shared `PageHeader` component
Every page manually builds:
```jsx
<div style={{ display: "flex", justifyContent: "space-between", ... }}>
  <div><h1>...</h1><p>...</p></div>
  <EvidenceBadge ... />
</div>
```
Two patterns exist: `style={{ }}` version (Pages 1–11) and `className="card-header"` version (Pages 12–21).

### D. No loading / empty / error states
No skeleton loaders. When data is missing, pages render empty arrays with zero user feedback.

### E. Evidence badges are plain text
Currently rendered as colored `<span>` elements. No icons, no semantic meaning. Need lucide icons + soft background chips per evidence type.

---

## 7. File Inventory Summary

| Category | File count | Total lines |
|---|---|---|
| Pages (`src/pages/`) | 21 | ~4,190 |
| Components (`src/components/`) | 11 shared + Header/Sidebar/Footer/App | ~2,760 |
| CSS (`src/styles/`) | 2 | 795 |
| Hooks (`src/hooks/`) | 3 | ~450 |
| Mock data (`src/mock/`) | 1 | 1,624 |
| API (`src/api/`) | 1 | ~180 |
| **Total frontend** | **~39 files** | **~10,000 lines** |

---

## 8. Information Architecture (Proposed Sidebar Groups)

| Group | Pages | Current labels → Proposed labels |
|---|---|---|
| **Workspace** | 1, 2, 7 | "New audit", "Audit progress", "Audit report" |
| **Site health** | 3, 13, 18 | "Technical checks", "Site health", "Mobile & images" |
| **AI visibility** | 4, 14, 15 | "AI retrieval", "AI visibility", "Brand accuracy" |
| **Content** | 5, 6, 16, 10 | "Content coverage", "Evidence explorer", "Content originality", "Content plan" |
| **Competition** | 12, 11, 9 | "Find competitors", "Compare sites", "Backlinks" |
| **Improve** | 17, 20 | "Optimization lab", "Copilot" |
| **Monitor & trust** | 19, 21, 8 | "Monitoring", "Validation", "Methodology" |

---

## 9. Dependencies Check (already installed, no new ones needed)

```
react 18.x, react-dom, react-router-dom 6.x
recharts (charts)
lucide-react (icons)
vite 5.x (bundler)
```

No additional dependencies are needed for the redesign. CSS variables + CSS Modules + lucide-react cover everything.

---

## 10. Next Step

**Waiting for user "approved" to proceed to UI-2:**
- Create `src/styles/tokens.css` (all design tokens, light + dark themes)
- Create `src/styles/base.css` (reset, typography, global canvas/text)
- Create `src/styles/chartTheme.js` (resolved CSS variable colors for Recharts)
- Add theme switching (localStorage + `[data-theme="dark"]`)
- Add font loading (IBM Plex Sans, IBM Plex Mono, Noto Nastaliq Urdu)
- Scope legacy CSS behind `.legacy-theme` to prevent conflicts during migration
- Dev toggle for Brand Palette A/B/C preview

