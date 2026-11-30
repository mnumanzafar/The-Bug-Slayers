/**
 * Real-Time Pipeline Progress & Agent Node Trace Component (`frontend/src/components/ProgressBar.jsx`)
 * Renders overall progress percentage, 9 canonical pipeline stages, and live orchestrator node events.
 */

import React from 'react';
import { CheckCircle2, Circle } from 'lucide-react';
import { Card, ProgressBar as UIProgressBar, Badge } from './ui/index.js';
import styles from './ProgressBar.module.css';

const CANONICAL_STAGES = [
  { key: 'queued', label: '1. Queued' },
  { key: 'crawling', label: '2. Crawl & discover' },
  { key: 'technical_seo', label: '3. Technical checks' },
  { key: 'retrieval', label: '4. AI retrieval' },
  { key: 'coverage', label: '5. Content coverage' },
  { key: 'rag_evidence', label: '6. Evidence explorer' },
  { key: 'authenticity', label: '7. Content originality' },
  { key: 'visibility', label: '8. AI visibility & truth' },
  { key: 'completed', label: '9. Report & fix pack' },
];

export default function ProgressBar({
  progressPct,
  value,
  max = 100,
  label,
  currentStage = 'completed',
  nodeEvents = [],
  showTrace = true,
}) {
  // Simple single-metric bar mode (used by SiteHealthAndCrawlerView & ContentAuthenticity)
  if (label !== undefined && progressPct === undefined) {
    return <UIProgressBar label={label} value={Number(value || 0)} max={max} showLabel />;
  }

  const clamped = Math.max(0, Math.min(100, Number(progressPct ?? value ?? 100)));

  const statusBadgeVariant = (status) => {
    if (status === 'completed') return 'success';
    if (status === 'skipped' || status === 'unavailable') return 'warning';
    return 'info';
  };

  return (
    <Card>
      <div className={styles.headerRow}>
        <div className={styles.stageLabel}>
          Pipeline stage: <span className={styles.stageValue}>{currentStage}</span>
        </div>
        <div className={styles.pctValue}>{clamped.toFixed(0)}%</div>
      </div>

      <div className={styles.barSpacing}>
        <UIProgressBar value={clamped} max={100} variant="brand" size="md" />
      </div>

      <div className={styles.stageGrid}>
        {CANONICAL_STAGES.map((stg) => {
          const isDone = currentStage === 'completed' || stg.key === currentStage;
          return (
            <div
              key={stg.key}
              className={`${styles.stagePill} ${isDone ? styles.stagePillDone : ''}`}
            >
              {isDone ? <CheckCircle2 size={13} /> : <Circle size={13} />}
              <span>{stg.label}</span>
            </div>
          );
        })}
      </div>

      {showTrace && nodeEvents.length > 0 && (
        <div className={styles.traceSection}>
          <div className={styles.traceHeader}>
            Live orchestrator node trace ({nodeEvents.length} events)
          </div>
          <div className={styles.traceList}>
            {nodeEvents.map((ev, idx) => (
              <div key={`${ev.node_name}-${idx}`} className={styles.traceRow}>
                <div className={styles.traceLeft}>
                  <span className={styles.nodeName} data-ltr>
                    [{ev.node_name}]
                  </span>
                  <span className={styles.nodeMessage}>{ev.message}</span>
                  {ev.skip_reason && (
                    <span className={styles.skipReason}>
                      (Skipped: {ev.skip_reason})
                    </span>
                  )}
                </div>
                <div className={styles.traceRight}>
                  {typeof ev.duration_ms === 'number' && (
                    <span className={styles.duration} data-ltr>
                      {ev.duration_ms}ms
                    </span>
                  )}
                  <Badge variant={statusBadgeVariant(ev.status)} size="sm">
                    {ev.status}
                  </Badge>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </Card>
  );
}
