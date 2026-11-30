/**
 * Score Display & Ring Gauge Component (`frontend/src/components/ScoreCard.jsx`)
 * Token-based enterprise score card with SVG ring gauge, 90% conformal interval,
 * EvidenceBadge, and ScoreTooltip. Preserves `data-testid="score-card"`.
 */

import React from 'react';
import { Card, EvidenceBadge } from './ui/index.js';
import ScoreTooltip from './ScoreTooltip.jsx';
import styles from './ScoreCard.module.css';

export function resolveScoreColor(score, maxScore = 100) {
  const pct = maxScore > 0 ? (Number(score) / maxScore) * 100 : 0;
  if (pct >= 70) {
    return {
      color: 'var(--color-score-good)',
      band: 'Good',
      bandClass: 'band-good',
      tone: 'good',
    };
  }
  if (pct >= 40) {
    return {
      color: 'var(--color-score-fair)',
      band: 'Fair',
      bandClass: 'band-moderate',
      tone: 'moderate',
    };
  }
  return {
    color: 'var(--color-score-poor)',
    band: 'Needs work',
    bandClass: 'band-poor',
    tone: 'poor',
  };
}

export default function ScoreCard({
  title = 'Score',
  score = 0,
  maxScore = 100,
  suffix = '/100',
  subtitle = '',
  evidenceLabel = 'Simulated',
  conformalInterval = null,
  tooltipExplanation = '',
  tooltipFormula = '',
}) {
  const numericScore = Number(score || 0);
  const { band, tone } = resolveScoreColor(numericScore, maxScore);
  const pct = Math.max(0, Math.min(100, maxScore > 0 ? (numericScore / maxScore) * 100 : 0));
  const radius = 34;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (pct / 100) * circumference;

  const halfWidth =
    conformalInterval &&
    typeof conformalInterval.upper_bound === 'number' &&
    typeof conformalInterval.lower_bound === 'number'
      ? ((conformalInterval.upper_bound - conformalInterval.lower_bound) / 2).toFixed(1)
      : null;

  return (
    <Card className={`${styles.card} ${styles[tone]}`} data-testid="score-card">
      <div className={styles.headerRow}>
        <div className={styles.titleGroup}>
          <span className={styles.title}>{title}</span>
          {tooltipExplanation && (
            <ScoreTooltip
              title={title}
              explanation={tooltipExplanation}
              formula={tooltipFormula}
            />
          )}
        </div>
        <EvidenceBadge label={evidenceLabel} />
      </div>

      <div className={styles.bodyRow}>
        <div className={styles.metricBlock}>
          <div className={styles.scoreRow}>
            <span className={styles.scoreNumber}>{numericScore.toFixed(1)}</span>
            <span className={styles.suffix}>{suffix}</span>
          </div>
          {halfWidth && (
            <div className={styles.conformal}>
              90% CI: ±{halfWidth} [{conformalInterval.lower_bound.toFixed(1)}–
              {conformalInterval.upper_bound.toFixed(1)}]
            </div>
          )}
          {subtitle && <div className={styles.subtitle}>{subtitle}</div>}
        </div>

        {/* SVG Ring Gauge */}
        <div className={styles.ringWrap}>
          <svg width="84" height="84" viewBox="0 0 84 84">
            <circle cx="42" cy="42" r={radius} className={styles.trackCircle} />
            <circle
              cx="42"
              cy="42"
              r={radius}
              className={styles.fillCircle}
              strokeDasharray={circumference}
              strokeDashoffset={strokeDashoffset}
              transform="rotate(-90 42 42)"
            />
          </svg>
          <div className={styles.ringCenter}>
            <span className={styles.bandPill}>{band}</span>
          </div>
        </div>
      </div>
    </Card>
  );
}
