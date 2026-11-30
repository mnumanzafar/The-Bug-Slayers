/**
 * Chart Theme — The Bug Slayers UI Redesign
 *
 * Resolves CSS custom properties into hex/rgb strings for Recharts SVG attributes.
 * Recharts needs resolved color strings (not `var(--x)`).
 * Call getChartColors() once on mount and on theme change.
 */

/** Ordered list of chart palette token names */
export const CHART_PALETTE_KEYS = [
  '--color-chart-1',
  '--color-chart-2',
  '--color-chart-3',
  '--color-chart-4',
  '--color-chart-5',
  '--color-chart-6',
];

/**
 * Read the current chart colors from resolved CSS custom properties.
 * @returns {{ palette: string[], brand: string, success: string, warning: string, danger: string }}
 */
export function getChartColors() {
  const s = getComputedStyle(document.documentElement);
  const get = (name) => s.getPropertyValue(name).trim();

  return {
    palette: CHART_PALETTE_KEYS.map(get),
    brand:   get('--color-brand'),
    success: get('--color-success'),
    warning: get('--color-warning'),
    danger:  get('--color-danger'),
    info:    get('--color-info'),
    text:    get('--color-text'),
    text2:   get('--color-text-2'),
    text3:   get('--color-text-3'),
    border:  get('--color-border'),
    surface: get('--color-surface'),
  };
}

/**
 * Shared Recharts axis/tooltip/grid style derived from tokens.
 * Usage: <XAxis {...chartAxisProps(colors)} />
 */
export function chartAxisProps(colors) {
  return {
    tick: { fill: colors.text3, fontSize: 12 },
    axisLine: { stroke: colors.border },
    tickLine: { stroke: colors.border },
  };
}

export function chartGridProps(colors) {
  return {
    strokeDasharray: '3 3',
    stroke: colors.border,
    vertical: false,
  };
}

export function chartTooltipProps(colors) {
  return {
    contentStyle: {
      backgroundColor: colors.surface,
      borderColor: colors.border,
      borderRadius: 8,
      fontSize: 13,
      color: colors.text,
    },
    labelStyle: { color: colors.text2, fontWeight: 500 },
  };
}

