# Phase UI-2: Tokens & Base

> **Status:** Plan — awaiting approval  
> **Scope:** Design tokens, base styles, theme switching, fonts, chart theme, legacy CSS scoping  
> **Code changes:** 5 new files, 2 modified files. Zero page/component refactoring yet.

---

## Goal

Lay the entire visual foundation so that **UI-3 components and UI-5 pages** can reference tokens from day one. After this phase, the app still looks identical (old CSS still loads), but the new token system is ready underneath.

---

## Files to CREATE

### 1. `frontend/src/styles/tokens.css` (~180 lines)

All CSS custom properties. Two blocks:

```
:root { /* Light theme (default) */ }
[data-theme="dark"] { /* Dark overrides */ }
```

**Tokens include:**

- **Canvas/Surface:** `--color-canvas`, `--color-surface`, `--color-surface-subtle`, `--color-surface-sunken`
- **Border:** `--color-border`, `--color-divider`, `--color-border-control`
- **Text:** `--color-text`, `--color-text-2`, `--color-text-3`, `--color-text-disabled`
- **Brand:** `--color-brand`, `--color-brand-hover`, `--color-brand-active`, `--color-brand-soft`, `--color-on-brand`
- **Semantic:** success/warning/danger/info (each: base + `-soft` + `-text`)
- **Evidence badges:** observed/simulated/rule/model-estimate/experimental (each: `-bg` + `-text`)
- **Score bands:** good/fair/poor (mapped to success/warning/danger)
- **Spacing:** `--space-1` (4px) through `--space-16` (64px)
- **Radius:** `--radius-control` (6), `--radius-card` (10), `--radius-modal` (12), `--radius-pill` (999)
- **Shadow:** `--shadow-sm`, `--shadow-md`, `--shadow-lg`
- **Motion:** `--duration-fast` (120ms), `--duration-normal` (180ms), `--duration-slow` (240ms), `--ease-default`
- **Typography sizes:** `--text-xs` through `--text-2xl`, `--text-metric`
- **Layout:** `--sidebar-width` (248px), `--sidebar-collapsed` (64px), `--topbar-height` (56px), `--content-max-width` (1440px), `--page-padding` (24px)

Dark theme overrides only the color tokens (spacing, radius, motion stay same).

### 2. `frontend/src/styles/base.css` (~120 lines)

Global reset and typography:

- Box-sizing border-box, margin/padding reset
- `html` → `font-family: 'IBM Plex Sans', Inter, system-ui, sans-serif`, `font-size: 14px`, `line-height: 1.571` (22/14), `color: var(--color-text)`, `background: var(--color-canvas)`
- `[dir="rtl"]` → `font-family: 'Noto Nastaliq Urdu', ...`, font-size +1px, line-height 2.0
- Code/pre → `'IBM Plex Mono', monospace`
- `font-variant-numeric: tabular-nums` on tables and number elements
- Typography utility classes: `.text-xs`, `.text-sm`, `.text-base`, `.text-lg`, `.text-xl`, `.text-2xl`, `.text-metric`
- `.text-strong` (500), `.text-semibold` (600)
- Sentence case rule (no ALL CAPS utility except badges)
- Focus ring: `outline: 2px solid var(--color-brand); outline-offset: 2px`
- `@media (prefers-reduced-motion: reduce)` → `transition-duration: 0.01ms !important`
- Skip-to-content link styles
- Scrollbar subtle styling for both themes

### 3. `frontend/src/styles/chartTheme.js` (~40 lines)

```js
// Resolves CSS custom properties into hex strings for Recharts SVG attributes
export function getChartColors() {
  const s = getComputedStyle(document.documentElement);
  return {
    brand:   s.getPropertyValue('--color-brand').trim(),
    teal:    s.getPropertyValue('--color-chart-2').trim(),
    amber:   s.getPropertyValue('--color-chart-3').trim(),
    purple:  s.getPropertyValue('--color-chart-4').trim(),
    pink:    s.getPropertyValue('--color-chart-5').trim(),
    slate:   s.getPropertyValue('--color-chart-6').trim(),
    // Semantic
    success: s.getPropertyValue('--color-success').trim(),
    warning: s.getPropertyValue('--color-warning').trim(),
    danger:  s.getPropertyValue('--color-danger').trim(),
  };
}
export const CHART_PALETTE_KEYS = ['brand','teal','amber','purple','pink','slate'];
```

Plus `--color-chart-1` through `--color-chart-6` added to tokens.css:
`#2347C5, #0F766E, #B45309, #6D28D9, #BE185D, #475569` (light) and adjusted for dark.

### 4. `frontend/src/utils/theme.js` (~35 lines)

Theme toggle utility:

```js
const STORAGE_KEY = 'bug-slayers-theme';
export function getStoredTheme() { ... }  // returns 'light' | 'dark'
export function setTheme(theme) { ... }   // sets data-theme on <html>, saves to localStorage
export function toggleTheme() { ... }     // flip between light/dark
export function initTheme() { ... }       // call on app mount, reads localStorage or system preference
```

### 5. `frontend/src/utils/brandPalette.js` (~25 lines)

Dev-only palette switcher (for previewing A/B/C during development):

```js
const PALETTES = {
  A: { '--color-brand': '#2347C5', '--color-brand-hover': '#1B3A9F', ... },  // Cobalt (default)
  B: { '--color-brand': '#0F766E', '--color-brand-hover': '#0D6460', ... },  // Green-teal
  C: { '--color-brand': '#4F46E5', '--color-brand-hover': '#4338CA', ... },  // Indigo
};
export function applyBrandPalette(key) { ... }  // overrides brand vars on :root
export function getCurrentPalette() { ... }     // reads from sessionStorage
```

This is temporary — will be removed or simplified after you pick A/B/C.

---

## Files to MODIFY

### 6. `frontend/src/main.jsx` (2 lines added)

```jsx
import './styles/tokens.css';   // ← ADD (first import, before any other CSS)
import './styles/base.css';     // ← ADD (second)
// existing imports stay...
import './styles/global.css';
import './styles/components.css';
```

Plus call `initTheme()` before `createRoot`:

```jsx
import { initTheme } from './utils/theme.js';
initTheme();
```

### 7. `frontend/index.html` (font preconnect + preload)

Add to `<head>`:
```html
<link rel="preconnect" href="https://fonts.googleapis.com" crossorigin>
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&family=Noto+Nastaliq+Urdu:wght@400;500;600&display=swap" rel="stylesheet">
```

---

## What does NOT change

- `global.css` and `components.css` stay untouched (old pages still use them)
- No page files touched
- No component files touched
- No hooks, API, or mock data touched
- App looks identical visually — new tokens are loaded but not consumed yet

---

## Verification after build

1. `cd frontend && npm run build` → zero errors
2. Open app → still looks the same (old dark theme)
3. Open browser console → `getComputedStyle(document.documentElement).getPropertyValue('--color-brand')` returns `#2347C5`
4. Run `document.documentElement.dataset.theme = 'dark'` → dark token values apply (but old CSS still dominant visually)
5. No new dependencies added (fonts are CDN via Google Fonts `<link>` tag)

---

## Note about fonts

Google Fonts `<link>` tag = no npm dependency. The fonts load from CDN. This is standard practice (IBM Carbon and GitHub Primer both use Google Fonts CDN). If you prefer self-hosted fonts, let me know and I'll bundle the woff2 files instead — but that would add ~200KB to the build.

---

## Estimated size

| File | Lines |
|---|---|
| tokens.css | ~180 |
| base.css | ~120 |
| chartTheme.js | ~40 |
| theme.js | ~35 |
| brandPalette.js | ~25 |
| main.jsx changes | ~5 lines |
| index.html changes | ~4 lines |
| **Total new code** | **~410 lines** |

