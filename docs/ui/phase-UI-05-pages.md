# Phase UI-5: Page Refactoring (Batches A to G)

> **Status:** Plan — awaiting approval  
> **Scope:** Refactor all 21 pages + their shared domain components to use `tokens.css` and `src/components/ui/` primitives  
> **Pre-requisite:** UI-4 App Shell complete ✅  

---

## Goal

Migrate every page from the legacy `.bs-*` / `.card` dark-navy/neon-teal styling and inline `style={{}}` blocks to our new **Calm Enterprise Analytics** design system:
- **Zero** hardcoded hex colors
- **Zero** static inline `style={{}}` blocks
- **Zero** emoji in headings, buttons, or badges (replaced with `lucide-react` icons)
- **Zero** developer prefixes (`Page N:`, `v2`, `M11`, `V-67` removed from visible titles)
- Shared `PageHeader`, `Card`, `StatCard`, `ScoreRing`, `DataTable`, `Tabs`, `Button`, `Input`, `Select`, `Banner`, `Badge`, `EvidenceBadge` used consistently
- All **121 `data-testid` attributes** strictly preserved
- All **21 route paths** and hook calls (`useAudit`, `usePolling`, `useExport`) untouched

---

## Master Batch Schedule (7 Batches aligned with Sidebar IA)

| Batch | IA Group | Pages | Shared Components Refactored in Batch |
|---|---|---|---|
| **Batch A** | **Workspace** | Page 1 (`InputPage`), Page 2 (`CrawlStatus`), Page 7 (`UnifiedReport`) | `EvidenceBadge.jsx` (legacy re-export), `ScoreCard.jsx`, `ProgressBar.jsx`, `ActionPlan.jsx`, `AuditSummary.jsx` |
| **Batch B** | **Site health** | Page 3 (`TechnicalSEO`), Page 13 (`SiteHealthAndCrawlerView`), Page 18 (`ExperienceAndImages`) | — |
| **Batch C** | **AI visibility** | Page 4 (`RetrievalAudit`), Page 14 (`AIVisibilityTracker`), Page 15 (`BrandTruth`) | `RetrievalChart.jsx`, `ScoreTooltip.jsx` |
| **Batch D** | **Content** | Page 5 (`ContentAudit`), Page 6 (`RAGEvidence`), Page 16 (`ContentAuthenticity`), Page 10 (`ContentStrategy`) | `CoverageMatrix.jsx`, `GapTable.jsx`, `EvidenceCard.jsx` |
| **Batch E** | **Competition** | Page 12 (`CompetitorDiscovery`), Page 11 (`CompetitiveComparison`), Page 9 (`BacklinkInsights`) | `CompetitiveCard.jsx` |
| **Batch F** | **Improve** | Page 17 (`OptimizationLab`), Page 20 (`SEOCopilot`) | — |
| **Batch G** | **Monitor & trust** | Page 19 (`MonitoringAndGSC`), Page 21 (`ValidationAndBenchmarks`), Page 8 (`Methodology`) | — |

After **every single batch**:
1. Run `npm run build` to verify zero errors.
2. Update `docs/ui/UI_REDESIGN_STATE.md`.
3. Stop and wait for your approval before starting the next batch.

---

## Detailed Plan for Batch A: Workspace (Pages 1, 2, 7)

### 1. Shared Legacy Bridges & Components (5 files)
- **`src/components/EvidenceBadge.jsx`**: Re-export the new `src/components/ui/EvidenceBadge.jsx` so every page importing `../components/EvidenceBadge.jsx` automatically gets the new icon+pill badge (`data-testid="evidence-badge"` preserved).
- **`src/components/ScoreCard.jsx` + `ScoreCard.module.css`**: Refactor to use `Card`, `ScoreRing`, `EvidenceBadge`, and token colors (`--color-score-good/fair/poor`). Preserves `data-testid="score-card"` and `resolveScoreColor` export.
- **`src/components/ProgressBar.jsx` + `ProgressBar.module.css`**: Refactor pipeline progress bar, 9 stage pills, and live orchestrator trace list using token variables, `Card`, `Badge`, `ProgressBar` (from `ui/`), and Lucide icons (`CheckCircle2`, `Circle`, `Clock`). Zero hex colors, zero inline styles.
- **`src/components/ActionPlan.jsx` + `ActionPlan.module.css`**: Refactor ranked recommendations and 30-60-90 day roadmap using `Card`, `Tabs`, `Badge`, `EvidenceBadge`, and token borders/surfaces.
- **`src/components/AuditSummary.jsx` + `AuditSummary.module.css`**: Refactor executive summary block (`pre`) and historical before/after delta table using `Card`, `Button`, `DataTable`, and Lucide icons (`Copy`, `Check`, `TrendingUp`, `TrendingDown`).

### 2. Page 1 — `src/pages/InputPage.jsx` + `InputPage.module.css`
- **Title:** `New audit` (replaces `🎯 Page 1: New SEO, AEO & GEO Precision Audit`)
- **Structure:**
  - `PageHeader` with title `"New audit"`, subtitle, and `<EvidenceBadge label="Rule" />`
  - Main `Card` form:
    - 2-column grid for Target URL (`Input` with real-time validation status message using semantic success/danger classes) and Primary Topic (`Input`)
    - Competitor URLs section: input + `Button` (`Plus` icon, `"Add URL"`) + removable URL chips (`X` icon)
    - Collapsible `Section` for Advanced Configuration & Intelligence Modules:
      - 3-column grid of `Select` and `Input` controls (Retrieval method, Simulation runs, Top-K, Chunk size, Coverage threshold, LLM provider)
      - Checkboxes grid with clean token styling
      - Audit language radio group (`EN`, `اردو (RTL)`, `Roman Urdu`)
    - Error `Banner` (if `error`)
    - Submit `Button` (`variant="primary"`, `data-testid="start-audit-btn"`, label `"Start full audit"`)
- **Preserved `data-testid`:** `page-1-input`, `start-audit-btn`

### 3. Page 2 — `src/pages/CrawlStatus.jsx` + `CrawlStatus.module.css`
- **Title:** `Audit progress` (replaces `📡 Page 2: Crawl Status & Live Orchestrator Trace`)
- **Structure:**
  - `PageHeader` with title `"Audit progress"`, Job ID & Target URL subtitle, `<EvidenceBadge label="Observed" />`, Cancel `Button` (`variant="danger"` when running), and primary link to `/technical-seo`
  - 4-column `StatCard` grid:
    - Pages crawled
    - Heading-aware chunks
    - 384-dim embeddings
    - Pipeline elapsed time
  - Refactored `<ProgressBar />` showing 9-stage progress + live orchestrator node trace
- **Preserved `data-testid`:** `page-2-crawl-status`

### 4. Page 7 — `src/pages/UnifiedReport.jsx` + `UnifiedReport.module.css`
- **Title:** `Audit report` (replaces `📄 Page 7: Unified Visibility Report, 30-60-90 Roadmap & Exports`)
- **Structure:**
  - `PageHeader` with title `"Audit report"`, Target URL & timestamp subtitle, `<EvidenceBadge />`
  - 4-column score grid using refactored `<ScoreCard />` (signature `ScoreRing` gauge on Unified Score + 3 pillar scores)
  - Export options `Card`: 3-column grid of 6 export deliverables (`FileText`, `FileCode`, `Table`, `Briefcase`, `Code`, `PenTool` Lucide icons + `Button` download trigger)
  - Refactored `<ActionPlan />`
  - Refactored `<AuditSummary />`
- **Preserved `data-testid`:** `page-7-unified-report`, `score-card`

---

## Verification after Batch A

1. `npm run build` → zero errors
2. Zero hex colors or static inline `style={{}}` in all Batch A files
3. All `data-testid` attributes verified (`page-1-input`, `start-audit-btn`, `page-2-crawl-status`, `page-7-unified-report`, `score-card`, `evidence-badge`)
4. Update `docs/ui/UI_REDESIGN_STATE.md`

