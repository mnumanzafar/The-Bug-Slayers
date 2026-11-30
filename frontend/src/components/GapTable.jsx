/**
 * Filterable Semantic Gap Analysis Table (`frontend/src/components/GapTable.jsx`)
 */

import React, { useState } from 'react';
import { Card, Tabs, DataTable, Badge, EvidenceBadge } from './ui/index.js';
import styles from './GapTable.module.css';

const FILTER_TABS = [
  { id: 'ALL', label: 'All' },
  { id: 'Type A', label: 'Type A' },
  { id: 'Type B', label: 'Type B' },
  { id: 'Type C', label: 'Type C' },
  { id: 'Type D', label: 'Type D' },
  { id: 'GOLD', label: 'Gold opportunities' },
];

export default function GapTable({ gaps = [], evidenceLabel = 'Simulated' }) {
  const [filterType, setFilterType] = useState('ALL');

  const filteredGaps = gaps.filter((g) => {
    if (filterType === 'ALL') return true;
    if (filterType === 'GOLD') return Boolean(g.is_gold_opportunity || g.gap_type === 'Gold');
    return g.gap_type === filterType;
  });

  const columns = [
    {
      key: 'sub_question_text',
      header: 'Sub-Question',
      render: (val) => <span className={styles.questionText}>{val}</span>,
    },
    {
      key: 'gap_type',
      header: 'Gap Type',
      render: (val, row) => {
        const isGold = Boolean(row.is_gold_opportunity || val === 'Gold');
        return (
          <Badge variant={isGold ? 'warning' : 'danger'}>
            {isGold ? 'Gold opportunity' : val}
          </Badge>
        );
      },
    },
    {
      key: 'target_score',
      header: 'Your Score',
      align: 'end',
      render: (val) => <code data-ltr>{Number(val).toFixed(2)}</code>,
    },
    {
      key: 'best_competitor_score',
      header: 'Best Competitor',
      render: (val, row) => (
        <div>
          <code data-ltr>{Number(val).toFixed(2)}</code>
          {row.best_competitor_url && (
            <div className={styles.compUrl} data-ltr>
              {row.best_competitor_url.replace(/^https?:\/\//, '')}
            </div>
          )}
        </div>
      ),
    },
    {
      key: 'severity_score',
      header: 'Severity',
      align: 'end',
      render: (val) => (
        <span className={styles.severityText} data-ltr>
          {Number(val).toFixed(2)}
        </span>
      ),
    },
    { key: 'recommended_action', header: 'Recommended Action' },
  ];

  return (
    <Card>
      <div className={styles.headerRow}>
        <div>
          <h3 className={styles.title}>Detected semantic gaps &amp; gold opportunities</h3>
          <div className={styles.subtitle}>
            Showing {filteredGaps.length} of {gaps.length} gap items
          </div>
        </div>
        <div className={styles.controls}>
          <Tabs tabs={FILTER_TABS} activeId={filterType} onChange={setFilterType} />
          <EvidenceBadge label={evidenceLabel} />
        </div>
      </div>

      <DataTable
        columns={columns}
        rows={filteredGaps.map((g) => ({ ...g, id: g.gap_id }))}
      />
    </Card>
  );
}
