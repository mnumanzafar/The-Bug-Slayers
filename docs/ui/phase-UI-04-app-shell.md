# Phase UI-4: App Shell (Sidebar, Topbar, Layout)

> **Status:** Plan — awaiting approval  
> **Scope:** Refactor the entire app shell: Sidebar, Header→Topbar, Footer, ScreenSequencePager→NextStepBar, AppLayout wrapper  
> **Pre-requisite:** UI-3 complete ✅  
> **Deliverables:** ~10 new/refactored files, CSS Modules throughout  

---

## Goal

Replace the monolith Header.jsx (739 lines, 69 inline styles), emoji-heavy Sidebar (383 lines, 26 inline styles), and inline-styled Footer — with a clean, token-based app shell.

**After this phase:** The entire app wrapper (sidebar + topbar + content area + footer + next-step bar) uses the new design system. Pages inside still use old styles (until UI-5).

---

## Key Architecture Decisions

1. **Header.jsx (739 lines) → split into 4 concerns:**
   - `Topbar.jsx` (~80 lines): Logo, breadcrumb, mock toggle, language/RTL toggle, theme toggle, help button
   - `WorkflowStepper` removed from topbar → condensed into NextStepBar at bottom
   - **Chrome Extension popup demo** (~400 lines) → relocated into a `Drawer` (opened from Topbar help/tools menu). This demo stays fully functional, just in a better location.
   - Score/audit status pill stays in Topbar

2. **Sidebar.jsx (383 lines) → clean rewrite:**
   - 248px expanded / 64px collapsed (tokens: `--sidebar-width` / `--sidebar-collapsed`)
   - **7 groups** with plain-language labels (per approved IA from UI-1 brief)
   - Lucide icons instead of emoji for each page
   - No `P1..P21` badges, no `v2` tinting, no "Screen X" language
   - Preserve `data-testid="sidebar-drawer"` and `data-testid="sidebar-collapse-toggle"`
   - Preserve search filter functionality
   - Preserve recent audits quick-switcher

3. **ScreenSequencePager → NextStepBar:**
   - Replace "Screen X of 21" with user-friendly "Next: [Page title]"
   - Uses `Button` from `ui/` components

4. **Footer:** Token-based, uses new `EvidenceBadge` from `ui/`

5. **AppLayout wrapper:** New CSS Module replaces `.app-shell`, `.app-main-column`, `.app-page-container` from `global.css`

---

## Sidebar IA (7 Groups — approved in UI-1)

| Group | Lucide Icon | Label | Pages | Page Labels |
|---|---|---|---|---|
| Workspace | `FolderOpen` | Workspace | 1, 2, 7 | New audit, Audit progress, Audit report |
| Site health | `HeartPulse` | Site health | 3, 13, 18 | Technical checks, Site health, Mobile & images |
| AI visibility | `Eye` | AI visibility | 4, 14, 15 | AI retrieval, AI visibility, Brand accuracy |
| Content | `FileText` | Content | 5, 6, 16, 10 | Content coverage, Evidence explorer, Content originality, Content plan |
| Competition | `Swords` | Competition | 12, 11, 9 | Find competitors, Compare sites, Backlinks |
| Improve | `Wrench` | Improve | 17, 20 | Optimization lab, Copilot |
| Monitor & trust | `Activity` | Monitor & trust | 19, 21, 8 | Monitoring, Validation, Methodology |

### Per-page lucide icons (replacing emoji):

| Page | Old Emoji | New Lucide Icon |
|---|---|---|
| 1 | 🎯 | `Plus` |
| 2 | 📡 | `Radio` |
| 3 | 🛠️ | `Settings` |
| 4 | 🧲 | `BarChart3` |
| 5 | 📝 | `LayoutGrid` |
| 6 | 🔗 | `Link` |
| 7 | 🏆 | `FileBarChart` |
| 8 | 📐 | `BookOpen` |
| 9 | 🕸️ | `Link2` |
| 10 | 🗺️ | `Map` |
| 11 | ⚔️ | `GitCompare` |
| 12 | 🔭 | `Search` |
| 13 | 🏥 | `HeartPulse` |
| 14 | 👁️ | `Eye` |
| 15 | 🛡️ | `ShieldCheck` |
| 16 | ✍️ | `Fingerprint` |
| 17 | 🧪 | `FlaskConical` |
| 18 | 🖼️ | `Smartphone` |
| 19 | 📈 | `Activity` |
| 20 | 🤖 | `MessageSquare` |
| 21 | 🔬 | `TestTube` |

*(All icons will be verified against installed lucide-react before coding)*

---

## Files to CREATE/REWRITE

| # | File | Action | Lines est. |
|---|---|---|---|
| 1 | `components/Layout/AppLayout.module.css` | NEW | ~80 |
| 2 | `components/Layout/AppLayout.jsx` | NEW — wraps sidebar + topbar + content + footer | ~40 |
| 3 | `components/Layout/Sidebar.module.css` | NEW | ~180 |
| 4 | `components/Layout/Sidebar.jsx` | REWRITE (383→~200 lines) | ~200 |
| 5 | `components/Layout/Topbar.module.css` | NEW | ~100 |
| 6 | `components/Layout/Topbar.jsx` | NEW (~80 lines, extracted from Header) | ~80 |
| 7 | `components/Layout/NextStepBar.module.css` | NEW | ~40 |
| 8 | `components/Layout/NextStepBar.jsx` | NEW (replaces ScreenSequencePager) | ~50 |
| 9 | `components/Layout/Footer.module.css` | NEW | ~30 |
| 10 | `components/Layout/Footer.jsx` | REWRITE (31→~30 lines) | ~30 |
| 11 | `components/Layout/ExtensionDrawer.jsx` | NEW — Chrome ext popup demo relocated here | ~350 |
| 12 | `App.jsx` | MODIFY — import AppLayout, remove ScreenSequencePager | ~20 lines changed |

**Total:** ~12 files, ~1,180 lines new/rewritten

---

## What does NOT change

- `Header.jsx` stays on disk (renamed import path in App.jsx). We don't delete it — pages may still reference `WORKFLOW_STEPS` or `ACCORDION_GROUPS` exports temporarily.
- All route paths in `PAGE_ROUTES` (21 paths) preserved
- All `data-testid` attributes preserved:
  - `sidebar-drawer`, `sidebar-collapse-toggle` (Sidebar)
  - `chrome-extension-trigger`, `run-extension-audit-btn`, `mock-mode-toggle` (moved to Topbar/ExtensionDrawer)
- No page files modified
- No hooks, API, mock data touched
- `global.css`, `components.css` stay (old pages still depend on them)

---

## Execution Order

1. Verify all lucide icons exist (sidebar group icons + 21 page icons)
2. Create `AppLayout.module.css` + `AppLayout.jsx`
3. Create `Sidebar.module.css` + rewrite `Sidebar.jsx`
4. Create `Topbar.module.css` + `Topbar.jsx`
5. Create `NextStepBar.module.css` + `NextStepBar.jsx`
6. Create `Footer.module.css` + rewrite `Footer.jsx`
7. Extract `ExtensionDrawer.jsx` from Header.jsx
8. Modify `App.jsx` to use new AppLayout
9. `npm run build` → verify zero errors
10. Update `docs/ui/UI_REDESIGN_STATE.md`

---

## Verification

1. `npm run build` → zero errors
2. All 21 routes render inside new layout
3. Sidebar collapse/expand works, `data-testid` present
4. Mock toggle, language toggle work
5. Extension popup demo opens in Drawer
6. Next-step bar shows correct prev/next page
7. Theme toggle switches light/dark

