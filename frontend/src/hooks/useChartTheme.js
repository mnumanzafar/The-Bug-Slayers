/**
 * useChartTheme — Resolves CSS token colors for Recharts and updates on theme change.
 */
import { useState, useEffect } from 'react';
import { getChartColors } from '../styles/chartTheme.js';

export function useChartTheme() {
  const [colors, setColors] = useState(() => getChartColors());

  useEffect(() => {
    setColors(getChartColors());
    const observer = new MutationObserver(() => {
      setColors(getChartColors());
    });
    observer.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ['data-theme', 'style'],
    });
    return () => observer.disconnect();
  }, []);

  return colors;
}

