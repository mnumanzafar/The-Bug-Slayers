/**
 * Theme Utility — The Bug Slayers UI Redesign
 *
 * Manages light / dark theme via [data-theme] on <html>.
 * Persists choice in localStorage; falls back to system preference.
 */

const STORAGE_KEY = 'bug-slayers-theme-v2';
const THEMES = ['light', 'dark'];

/**
 * Read the stored theme, or return null if none saved.
 * @returns {'light'|'dark'|null}
 */
export function getStoredTheme() {
  try {
    const v = localStorage.getItem(STORAGE_KEY);
    return THEMES.includes(v) ? v : null;
  } catch {
    return null;
  }
}

/**
 * Apply a theme to <html> and persist the choice.
 * @param {'light'|'dark'} theme
 */
export function setTheme(theme) {
  if (!THEMES.includes(theme)) return;
  document.documentElement.setAttribute('data-theme', theme);
  try {
    localStorage.setItem(STORAGE_KEY, theme);
  } catch {
    // storage unavailable — ignore
  }
}

/**
 * Toggle between light and dark.
 * @returns {'light'|'dark'} the new active theme
 */
export function toggleTheme() {
  const current = document.documentElement.getAttribute('data-theme') || 'light';
  const next = current === 'dark' ? 'light' : 'dark';
  setTheme(next);
  return next;
}

/**
 * Call once at app startup (before React render).
 * Always defaults to clean white ('light') theme unless user explicitly toggled dark.
 */
export function initTheme() {
  const stored = getStoredTheme();
  setTheme(stored || 'light');
}

