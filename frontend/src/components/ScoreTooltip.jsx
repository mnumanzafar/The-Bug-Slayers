/**
 * Contextual Score Explanation Popover (`frontend/src/components/ScoreTooltip.jsx`)
 */

import React, { useState } from 'react';
import { Info } from 'lucide-react';
import styles from './ScoreTooltip.module.css';

export default function ScoreTooltip({
  title = 'Why this score?',
  explanation = 'Computed using deterministic rules and rank-weighted retrieval simulation.',
  formula = '',
  targetThreshold = '≥ 70 / 100 (Good)',
}) {
  const [open, setOpen] = useState(false);

  return (
    <span
      className={styles.wrap}
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => setOpen(false)}
    >
      <button
        type="button"
        className={styles.trigger}
        onClick={() => setOpen((prev) => !prev)}
        aria-label={title}
        title={title}
      >
        <Info size={14} />
      </button>
      {open && (
        <div className={styles.popover} role="tooltip">
          <div className={styles.title}>{title}</div>
          <div className={styles.explanation}>{explanation}</div>
          {formula && (
            <div className={styles.formula} data-ltr>
              {formula}
            </div>
          )}
          <div className={styles.benchmark}>
            Target benchmark: <span className={styles.benchmarkStrong}>{targetThreshold}</span>
          </div>
        </div>
      )}
    </span>
  );
}
