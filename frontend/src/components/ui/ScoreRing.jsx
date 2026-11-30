/**
 * ScoreRing — SVG ring gauge with score bands from tokens
 * Preserves data-testid="score-card"
 */
import React from 'react';
import styles from './ScoreRing.module.css';

function getScoreBand(score, maxScore) {
  const pct = maxScore > 0 ? (score / maxScore) * 100 : 0;
  if (pct >= 70) return { band: 'Good', cls: styles.good };
  if (pct >= 40) return { band: 'Fair', cls: styles.fair };
  return { band: 'Needs work', cls: styles.poor };
}

export default function ScoreRing({
  score = 0,
  maxScore = 100,
  size = 'md',
  label,
  showBand = true,
  conformalInterval,
  className = '',
}) {
  const numScore = Number(score || 0);
  const pct = Math.max(0, Math.min(100, maxScore > 0 ? (numScore / maxScore) * 100 : 0));
  const { band, cls } = getScoreBand(numScore, maxScore);

  const dimensions = { sm: 56, md: 88, lg: 120 };
  const dim = dimensions[size] || 88;
  const strokeW = size === 'sm' ? 6 : 8;
  const radius = (dim - strokeW) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (pct / 100) * circumference;
  const center = dim / 2;

  const halfWidth =
    conformalInterval &&
    typeof conformalInterval.upper_bound === 'number' &&
    typeof conformalInterval.lower_bound === 'number'
      ? ((conformalInterval.upper_bound - conformalInterval.lower_bound) / 2).toFixed(1)
      : null;

  return (
    <div
      className={`${styles.root} ${styles[size]} ${cls} ${className}`}
      data-testid="score-card"
    >
      <div className={styles.ringWrap}>
        <svg className={styles.ring} viewBox={`0 0 ${dim} ${dim}`}>
          <circle
            cx={center} cy={center} r={radius}
            className={styles.trackCircle}
            strokeWidth={strokeW}
          />
          <circle
            cx={center} cy={center} r={radius}
            className={styles.fillCircle}
            strokeWidth={strokeW}
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            transform={`rotate(-90 ${center} ${center})`}
          />
        </svg>
        <div className={styles.centerLabel}>
          <span className={styles.scoreValue}>{numScore.toFixed(1)}</span>
          {showBand && <span className={styles.bandPill}>{band}</span>}
        </div>
      </div>
      {(label || halfWidth) && (
        <div className={styles.info}>
          {label && <span className={styles.infoLabel}>{label}</span>}
          {halfWidth && (
            <span className={styles.conformal}>
              90% CI: ±{halfWidth} [{conformalInterval.lower_bound.toFixed(1)}–
              {conformalInterval.upper_bound.toFixed(1)}]
            </span>
          )}
        </div>
      )}
    </div>
  );
}

