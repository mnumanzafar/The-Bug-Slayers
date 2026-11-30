# Phase UI-6: Charts, Tables & States

> **Status:** Plan — awaiting approval  
> **Scope:** Recharts visualizations powered by `chartTheme.js` + Loading (`Skeleton`), Empty (`EmptyState`), and Error (`Banner`) states across data views  
> **Pre-requisite:** UI-5 complete (all 21 pages refactored) ✅  

---

## Goal

1. **Enterprise Charts (Recharts + `chartTheme.js`):**
   - Create a theme-reactive hook `src/hooks/useChartTheme.js` that reads `getChartColors()` on mount and listens to `data-theme` attribute mutations on `<html>` (so switching Light ↔ Dark updates SVG chart colors immediately without page reload).
   - Add crisp `ChartCard` + Recharts visualizations on key analytics screens:
     - **Page 4 (`RetrievalChart.jsx`):** Horizontal Recharts `BarChart` for Chunk Retrieval Frequency & SHAP Feature Importance.
     - **Page 14 (`AIVisibilityTracker.jsx`):** Recharts `BarChart` comparing Share of Model (SoM) & Citation Share across brands.
     - **Page 19 (`MonitoringAndGSC.jsx`):** Recharts `LineChart` for Weekly Audit Time-Series Trends.

2. **Consistent Loading, Empty & Error States:**
   - Add `src/components/ui/PageState.jsx` (or inline guards using `Skeleton`, `EmptyState`, `Banner`) so:
     - When `loading` is true from `useAudit()`, pages show clean `Skeleton` placeholders.
     - When `error` is present from `useAudit()`, a dismissible `Banner variant="danger"` appears cleanly.
     - When filtered tables or lists return 0 items (e.g. `RAGEvidence`, `BrandTruth`, `GapTable`, `MonitoringAndGSC`), `EmptyState` renders instead of blank space.
   - `DataTable.jsx` already handles empty rows cleanly; verify `emptyMessage` is meaningful everywhere.

---

## Verification

1. `npm run build` → zero errors
2. Light & Dark theme switch updates Recharts colors cleanly
3. All 121 `data-testid` attributes preserved
4. Update `docs/ui/UI_REDESIGN_STATE.md`

