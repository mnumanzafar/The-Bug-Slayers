/**
 * Copy-Paste Shareable Audit Summary & Before/After Delta Component (`frontend/src/components/AuditSummary.jsx`)
 */

import React, { useState } from 'react';
import { Copy, Check } from 'lucide-react';
import { Card, Button, DataTable } from './ui/index.js';
import styles from './AuditSummary.module.css';

export default function AuditSummary({ summaryText = '', beforeAfter = null }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      if (navigator?.clipboard?.writeText) {
        await navigator.clipboard.writeText(summaryText);
      }
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(true);
    }
  };

  const columns = beforeAfter
    ? [
        {
          key: 'metric',
          header: 'Metric',
          render: (val) => <span className={styles.metricName}>{val}</span>,
        },
        {
          key: 'previous',
          header: `Previous Audit (${beforeAfter.previous_date?.slice(0, 10) || 'Prior'})`,
        },
        {
          key: 'current',
          header: 'Current Audit',
          render: (val) => <span className={styles.currentVal}>{val}</span>,
        },
        {
          key: 'delta',
          header: 'Measured Delta',
          render: (val) => <span className={styles.deltaPositive}>{val}</span>,
        },
      ]
    : [];

  const rows = beforeAfter
    ? [
        {
          id: 'score',
          metric: 'Unified Visibility Score',
          previous: beforeAfter.previous_unified_score,
          current: beforeAfter.current_unified_score,
          delta: `+${beforeAfter.score_delta}`,
        },
        {
          id: 'gaps',
          metric: 'Semantic Content Gaps',
          previous: beforeAfter.previous_gaps_count,
          current: beforeAfter.current_gaps_count,
          delta: `${beforeAfter.current_gaps_count - beforeAfter.previous_gaps_count}`,
        },
      ]
    : [];

  return (
    <Card>
      <div className={styles.headerRow}>
        <h3 className={styles.title}>Shareable executive audit summary</h3>
        <Button
          variant="secondary"
          size="sm"
          icon={copied ? Check : Copy}
          onClick={handleCopy}
        >
          {copied ? 'Copied to clipboard' : 'Copy summary'}
        </Button>
      </div>

      <pre className={styles.preBlock} data-ltr>
        {summaryText}
      </pre>

      {beforeAfter && (
        <div className={styles.deltaSection}>
          <div className={styles.deltaTitle}>Historical before / after improvement tracking</div>
          <DataTable columns={columns} rows={rows} compact />
        </div>
      )}
    </Card>
  );
}
