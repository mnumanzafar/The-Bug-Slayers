/**
 * Side-by-Side Competitive Comparison Card (`frontend/src/components/CompetitiveCard.jsx`)
 */

import React from 'react';
import { Card, DataTable, Badge, EvidenceBadge } from './ui/index.js';
import styles from './CompetitiveCard.module.css';

export default function CompetitiveCard({ comparison }) {
  if (!comparison) return null;

  const columns = [
    {
      key: 'metric',
      header: 'Metric',
      render: (val) => <span className={styles.metricName}>{val}</span>,
    },
    {
      key: 'target',
      header: 'Your page',
      align: 'end',
      render: (val) => (
        <span className={styles.targetVal} data-ltr>
          {val}
        </span>
      ),
    },
    {
      key: 'competitor',
      header: 'Best competitor',
      align: 'end',
      render: (val) => <code data-ltr>{val}</code>,
    },
    {
      key: 'delta',
      header: 'Delta',
      align: 'end',
      render: (val, row) => (
        <span
          className={row.status === 'ahead' ? styles.deltaAhead : styles.deltaBehind}
          data-ltr
        >
          {val}
        </span>
      ),
    },
    {
      key: 'status',
      header: 'Status',
      render: (val) => (
        <Badge variant={val === 'ahead' ? 'success' : 'danger'}>
          {val === 'ahead' ? 'Ahead' : 'Behind'}
        </Badge>
      ),
    },
  ];

  return (
    <Card>
      <div className={styles.headerRow}>
        <div>
          <h3 className={styles.title}>Your page vs. best competitor benchmark</h3>
          <div className={styles.subtitle}>
            Target:{' '}
            <span className={styles.targetUrl} data-ltr>
              {comparison.target_url}
            </span>{' '}
            vs.{' '}
            <span className={styles.compUrl} data-ltr>
              {comparison.best_competitor_url}
            </span>
          </div>
        </div>
        <EvidenceBadge label={comparison.evidence_label || 'Simulated'} />
      </div>

      <div className={styles.tableSpacing}>
        <DataTable
          columns={columns}
          rows={(comparison.metrics || []).map((m, idx) => ({ ...m, id: m.metric || idx }))}
        />
      </div>

      {Array.isArray(comparison.what_they_have) && comparison.what_they_have.length > 0 && (
        <div className={styles.gapsBox}>
          <div className={styles.gapsTitle}>
            What they have that you don&apos;t (structural &amp; coverage gaps)
          </div>
          <ul className={styles.gapsList}>
            {comparison.what_they_have.map((item, idx) => (
              <li key={idx}>{item}</li>
            ))}
          </ul>
        </div>
      )}
    </Card>
  );
}
