# Phase UI-3: UI Primitives (`src/components/ui/`)

> **Status:** Plan — awaiting approval  
> **Scope:** Create shared, token-based UI primitive components with CSS Modules  
> **Pre-requisite:** UI-2 complete ✅  
> **Deliverables:** ~24 component files + ~24 CSS Module files + 1 barrel export  

---

## Goal

Build a library of **reusable UI primitives** that every page will import during UI-5. Each component:
- Uses **only** `tokens.css` custom properties (zero hex colors, zero inline styles for layout)
- Has a `.module.css` file (CSS Modules — scoped class names, no global leaks)
- Supports **light + dark** theme automatically (inherits from tokens)
- Uses **CSS logical properties** (`margin-inline-start`, `padding-inline-end`) for RTL
- Has **no internal state** unless essential (controlled components)
- Preserves all existing `data-testid` attributes

After this phase, no page code changes yet — components exist but are unused until UI-4/UI-5.

---

## Execution: 3 Batches

### Batch 3A — Foundation primitives (8 components)
### Batch 3B — Data & feedback primitives (9 components)  
### Batch 3C — Layout & composite primitives (7 components)

After **each batch**: `npm run build` → update state → stop for approval.

---

## Batch 3A — Foundation Primitives

| # | Component | File | CSS Module | Props | Notes |
|---|---|---|---|---|---|
| 1 | `Button` | `Button.jsx` | `Button.module.css` | `variant` (`primary`/`secondary`/`danger`/`ghost`), `size` (`sm`/`md`), `icon` (lucide component), `iconPosition` (`start`/`end`), `loading`, `disabled`, `fullWidth`, `children`, `…rest` | Replaces `.bs-btn-*`, `.btn-*` classes |
| 2 | `IconButton` | `IconButton.jsx` | (shares `Button.module.css`) | `icon` (required), `label` (aria-label, required), `variant`, `size`, `…rest` | Square button, icon-only, accessible |
| 3 | `Input` | `Input.jsx` | `Input.module.css` | `label`, `hint`, `error`, `icon`, `…rest` | Replaces `.bs-input`, `.input-control` |
| 4 | `Select` | `Select.jsx` | (shares `Input.module.css`) | `label`, `hint`, `error`, `options`, `…rest` | Replaces `.bs-select`, `.select-control` |
| 5 | `Badge` | `Badge.jsx` | `Badge.module.css` | `variant` (`default`/`success`/`warning`/`danger`/`info`/`brand`), `size` (`sm`/`md`), `children` | Generic status pill |
| 6 | `EvidenceBadge` | `EvidenceBadge.jsx` | `EvidenceBadge.module.css` | `label` (`Observed`/`Simulated`/`Rule`/`Model estimate`/`Experimental`), `title` | Uses lucide icons: `Eye`, `FlaskConical`, `Ruler`, `BrainCircuit`, `Beaker`. Soft bg chips from evidence tokens. Preserves `data-testid="evidence-badge"` |
| 7 | `Card` | `Card.jsx` | `Card.module.css` | `variant` (`default`/`elevated`/`sunken`), `padding` (`sm`/`md`/`lg`/`none`), `children`, `className` | Replaces `.bs-card`, `.bs-card-elevated`, `.card` |
| 8 | `FormField` | `FormField.jsx` | `FormField.module.css` | `label`, `htmlFor`, `hint`, `error`, `required`, `children` | Wrapper: label + hint + children + error message |

### Lucide icons needed (Batch 3A) — verified in installed v1732:
`Eye`, `FlaskConical`, `Ruler`, `BrainCircuit`, `Beaker`, `Loader2`, `ChevronDown`

---

## Batch 3B — Data & Feedback Primitives

| # | Component | File | CSS Module | Props | Notes |
|---|---|---|---|---|---|
| 9 | `DataTable` | `DataTable.jsx` | `DataTable.module.css` | `columns` (array of `{ key, header, render?, align?, width? }`), `rows`, `compact`, `striped`, `stickyHeader`, `emptyMessage`, `className` | Replaces `.bs-table`, `.data-table`. Tabular-nums. RTL-safe alignment |
| 10 | `Tabs` | `Tabs.jsx` | `Tabs.module.css` | `tabs` (array of `{ id, label, icon?, badge? }`), `activeId`, `onChange` | Horizontal tab bar. Preserves `data-testid` pattern `{prefix}-tab-{id}` |
| 11 | `Modal` | `Modal.jsx` | `Modal.module.css` | `open`, `onClose`, `title`, `size` (`sm`/`md`/`lg`), `children`, `footer` | Focus trap, Escape closes, backdrop click closes. `radius-modal` token |
| 12 | `Drawer` | `Drawer.jsx` | `Drawer.module.css` | `open`, `onClose`, `title`, `side` (`end`/`start`), `width`, `children` | Slide-in panel. Will hold extension popup demo (relocated from Header) |
| 13 | `Banner` | `Banner.jsx` | `Banner.module.css` | `variant` (`info`/`warning`/`danger`/`success`), `icon`, `title`, `children`, `dismissible`, `onDismiss` | Replaces `.alert-banner` classes. Lucide icons: `Info`, `AlertTriangle`, `AlertCircle`, `CheckCircle2` |
| 14 | `Toast` | `Toast.jsx` | `Toast.module.css` | `variant`, `message`, `duration`, `onClose` | Auto-dismiss notification. Portal-rendered. Bottom-end position |
| 15 | `EmptyState` | `EmptyState.jsx` | `EmptyState.module.css` | `icon`, `title`, `description`, `action` (Button props) | Centered empty placeholder with optional CTA |
| 16 | `Skeleton` | `Skeleton.jsx` | `Skeleton.module.css` | `variant` (`text`/`circle`/`rect`/`card`), `width`, `height`, `lines` | CSS-only shimmer animation. Respects `prefers-reduced-motion` |
| 17 | `Tooltip` | `Tooltip.jsx` | `Tooltip.module.css` | `content`, `position` (`top`/`bottom`/`start`/`end`), `children` | CSS-only tooltip (title + pseudo-element). No JS positioning library |

### Lucide icons needed (Batch 3B):
`Info`, `AlertTriangle`, `AlertCircle`, `CheckCircle2`, `X`, `Inbox`

---

## Batch 3C — Layout & Composite Primitives

| # | Component | File | CSS Module | Props | Notes |
|---|---|---|---|---|---|
| 18 | `PageHeader` | `PageHeader.jsx` | `PageHeader.module.css` | `title`, `description`, `badge` (EvidenceBadge props), `actions` (ReactNode), `breadcrumbs` (array) | Replaces all 21 hand-built page headers. Title + subtitle + evidence badge + action buttons row |
| 19 | `Section` | `Section.jsx` | `Section.module.css` | `title`, `description`, `badge`, `collapsible`, `defaultOpen`, `children` | Content section with optional collapse. Replaces repeated `<div><h3>…</h3>…</div>` patterns |
| 20 | `StatCard` | `StatCard.jsx` | `StatCard.module.css` | `label`, `value`, `suffix`, `trend` (`{ value, direction }`), `icon`, `variant` | Metric card: big number + label + optional trend arrow. Uses `--text-metric` token |
| 21 | `ScoreRing` | `ScoreRing.jsx` | `ScoreRing.module.css` | `score`, `maxScore`, `size` (`sm`/`md`/`lg`), `label`, `showBand`, `evidenceLabel`, `conformalInterval` | SVG ring gauge. Score band colors from tokens (`--color-score-good/fair/poor`). Preserves `data-testid="score-card"` |
| 22 | `ProgressBar` | `ProgressBar.jsx` | `ProgressBar.module.css` | `value`, `max`, `variant`, `size` (`sm`/`md`), `showLabel`, `label` | Horizontal bar. Replaces existing `ProgressBar.jsx` |
| 23 | `Stepper` | `Stepper.jsx` | `Stepper.module.css` | `steps` (array of `{ label, status }`), `currentStep`, `orientation` (`horizontal`/`vertical`) | Multi-step indicator. Extracted from Header.jsx stepper logic |
| 24 | `ChartCard` | `ChartCard.jsx` | `ChartCard.module.css` | `title`, `description`, `badge`, `toolbar` (ReactNode), `children`, `aspectRatio` | Card wrapper for Recharts charts. Title + optional toolbar + chart area |

### Lucide icons needed (Batch 3C):
`TrendingUp`, `TrendingDown`, `Minus`, `ChevronDown`, `ChevronRight`, `Check`

---

## Barrel Export

**File:** `src/components/ui/index.js`

```js
// Foundation
export { default as Button } from './Button';
export { default as IconButton } from './IconButton';
export { default as Input } from './Input';
export { default as Select } from './Select';
export { default as Badge } from './Badge';
export { default as EvidenceBadge } from './EvidenceBadge';
export { default as Card } from './Card';
export { default as FormField } from './FormField';

// Data & Feedback
export { default as DataTable } from './DataTable';
export { default as Tabs } from './Tabs';
export { default as Modal } from './Modal';
export { default as Drawer } from './Drawer';
export { default as Banner } from './Banner';
export { default as Toast } from './Toast';
export { default as EmptyState } from './EmptyState';
export { default as Skeleton } from './Skeleton';
export { default as Tooltip } from './Tooltip';

// Layout & Composite
export { default as PageHeader } from './PageHeader';
export { default as Section } from './Section';
export { default as StatCard } from './StatCard';
export { default as ScoreRing } from './ScoreRing';
export { default as ProgressBar } from './ProgressBar';
export { default as Stepper } from './Stepper';
export { default as ChartCard } from './ChartCard';
```

Pages will import: `import { Card, Button, DataTable } from '../components/ui';`

---

## What does NOT change

- No page files touched
- No existing component files modified (old `ScoreCard.jsx`, `EvidenceBadge.jsx`, `ProgressBar.jsx` stay until UI-5 migration swaps imports)
- No hooks, API, mock data touched
- `global.css` and `components.css` untouched
- All `data-testid` preserved

---

## Icon Verification Plan

Before writing code in each batch, verify every lucide icon name exists:
```
node -e "const L = require('lucide-react'); console.log(['Eye','FlaskConical','Ruler','BrainCircuit','Beaker','Loader2','ChevronDown','Info','AlertTriangle','AlertCircle','CheckCircle2','X','Inbox','TrendingUp','TrendingDown','Minus','ChevronRight','Check'].filter(n => !L[n]))"
```
If any icon is missing → find the correct name from the installed version.

---

## CSS Module Conventions

1. Root class: `.root` (e.g., `.root { … }`)
2. Variants via `[data-variant="primary"]` or compound classes: `.root.primary`
3. All colors: `var(--color-*)` from tokens
4. All spacing: `var(--space-*)` from tokens
5. All radius: `var(--radius-*)` from tokens
6. Transitions: `var(--duration-fast) var(--ease-default)`
7. RTL: use `margin-inline-start`, `padding-inline-end`, `inset-inline-start` etc.
8. No `!important` unless overriding third-party styles

---

## Estimated Size

| Batch | Components | ~Lines (JSX + CSS) |
|---|---|---|
| 3A | 8 | ~650 |
| 3B | 9 | ~750 |
| 3C | 7 | ~700 |
| Barrel + verification | 1 | ~30 |
| **Total** | **25 files** | **~2,130 lines** |

---

## Verification after each batch

1. `cd frontend && npm run build` → zero errors
2. No existing pages break (new components are unused until UI-5)
3. All icons resolve (no build warning for missing exports)
4. Update `docs/ui/UI_REDESIGN_STATE.md`

---

## Next Phase Preview

After UI-3 → **UI-4 (App Shell):** Refactor Sidebar (248px/64px collapsible, 7 groups, plain labels), create Topbar (56px, breadcrumb, theme toggle, lang toggle), PageHeader integration, relocate extension popup demo to Drawer, create AppLayout wrapper.

