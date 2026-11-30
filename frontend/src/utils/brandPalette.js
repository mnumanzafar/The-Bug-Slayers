/**
 * Brand Palette Switcher — Dev-Only Utility
 *
 * Lets designers preview the three candidate brand palettes (A / B / C)
 * without a build step. Uses sessionStorage so it resets on tab close.
 *
 * Remove this file (and its import) after the palette is finalized.
 */

const SESSION_KEY = 'bug-slayers-palette';

const PALETTES = {
  A: { '--color-brand': '#2347C5', '--color-brand-hover': '#1B3A9F', '--color-brand-active': '#162F82', '--color-brand-soft': '#EEF2FF' },
  B: { '--color-brand': '#0F766E', '--color-brand-hover': '#0D6560', '--color-brand-active': '#0A5550', '--color-brand-soft': '#F0FDFA' },
  C: { '--color-brand': '#4F46E5', '--color-brand-hover': '#4338CA', '--color-brand-active': '#3730A3', '--color-brand-soft': '#EEF2FF' },
};

/**
 * Apply a brand palette (A, B, or C) to the document root.
 * @param {'A'|'B'|'C'} key
 */
export function applyBrandPalette(key) {
  const vars = PALETTES[key];
  if (!vars) return;
  const root = document.documentElement;
  Object.entries(vars).forEach(([prop, value]) => {
    root.style.setProperty(prop, value);
  });
  try {
    sessionStorage.setItem(SESSION_KEY, key);
  } catch {
    // ignore
  }
}

/**
 * @returns {'A'|'B'|'C'|null}
 */
export function getCurrentPalette() {
  try {
    const v = sessionStorage.getItem(SESSION_KEY);
    return PALETTES[v] ? v : null;
  } catch {
    return null;
  }
}

