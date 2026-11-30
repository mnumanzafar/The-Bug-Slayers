/**
 * ProgressBar — Horizontal progress bar
 */
import React from 'react';
import styles from './ProgressBar.module.css';

export default function ProgressBar({
  value = 0,
  max = 100,
  variant = 'brand',
  size = 'md',
  showLabel = false,
  label,
  className = '',
}) {
  const pct = Math.max(0, Math.min(100, max > 0 ? (value / max) * 100 : 0));

  return (
    <div className={`${styles.root} ${styles[size]} ${styles[variant]} ${className}`}>
      {(showLabel || label) && (
        <div className={styles.labelRow}>
          <span>{label || ''}</span>
          {showLabel && <span>{Math.round(pct)}%</span>}
        </div>
      )}
      <div className={styles.track} role="progressbar" aria-valuenow={value} aria-valuemin={0} aria-valuemax={max}>
        <div className={styles.fill} style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}

