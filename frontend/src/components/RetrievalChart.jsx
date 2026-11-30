/**
 * Retrieval & SHAP Visualization Component (`frontend/src/components/RetrievalChart.jsx`)
 * Uses Recharts + chartTheme.js for theme-reactive charts alongside detailed breakdown views.
 */

import React, { useState } from 'react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Cell,
} from 'recharts';
import { useChartTheme } from '../hooks/useChartTheme.js';
import {
  chartAxisProps,
  chartGridProps,
  chartTooltipProps,
} from '../styles/chartTheme.js';
import {
  Card,
  ChartCard,
  Tabs,
  DataTable,
  Badge,
  ProgressBar,
  EvidenceBadge,
  EmptyState,
} from './ui/index.js';
import styles from './RetrievalChart.module.css';

const TABS = [
  { id: 'frequency', label: 'Retrieval frequency' },
  { id: 'ranks', label: 'Rank & vector scores' },
  { id: 'bluf', label: 'BLUF & direct answer' },
  { id: 'shap', label: 'SHAP feature waterfall' },
];

export default function RetrievalChart({
  chunkScores = [],
  globalShap = [],
  evidenceLabel = 'Simulated',
}) {
  const [activeTab, setActiveTab] = useState('frequency');
  const colors = useChartTheme();

  const frequencyChartData = chunkScores.map((c) => ({
    name:
      (c.heading_text || '').length > 26
        ? `${c.heading_text.slice(0, 24)}…`
        : c.heading_text,
    frequency: Math.round((c.retrieval_frequency || 0) * 100),
  }));

  const shapChartData = globalShap.map((item) => ({
    feature: item.feature_name,
    impact: Number(item.shap_value || 0),
  }));

  const rankColumns = [
    {
      key: 'heading_text',
      header: 'Section Heading',
      render: (val) => <span className={styles.headingText}>{val}</span>,
    },
    {
      key: 'avg_rank',
      header: 'Avg Rank',
      align: 'end',
      render: (val) => <code data-ltr>#{val}</code>,
    },
    {
      key: 'rank_consistency',
      header: 'Rank StdDev',
      align: 'end',
      render: (val) => <code data-ltr>±{val}</code>,
    },
    { key: 'bm25_score', header: 'BM25', align: 'end' },
    { key: 'dense_similarity', header: 'Dense', align: 'end' },
    {
      key: 'hybrid_rrf_score',
      header: 'Hybrid RRF',
      align: 'end',
      render: (val) => <span className={styles.rrfHighlight}>{val}</span>,
    },
    { key: 'jev_colbert_maxsim', header: 'ColBERT MaxSim', align: 'end' },
    {
      key: 'jev_context_drift',
      header: 'Context Drift',
      align: 'end',
      render: (val) => (
        <span className={val > 0.3 ? styles.tonePoor : styles.toneGood}>{val}</span>
      ),
    },
  ];

  return (
    <Card>
      <div className={styles.headerRow}>
        <Tabs tabs={TABS} activeId={activeTab} onChange={setActiveTab} />
        <EvidenceBadge label={activeTab === 'shap' ? 'Model estimate' : evidenceLabel} />
      </div>

      {activeTab === 'frequency' && (
        <>
          {chunkScores.length === 0 ? (
            <EmptyState
              title="No chunk retrieval data"
              description="Run an audit to measure chunk-level retrieval frequency across simulation runs."
            />
          ) : (
            <>
              <div className={styles.chartSpacing}>
                <ChartCard
                  title="Chunk retrieval hit rate (%)"
                  description="Percentage of stochastic simulation runs where each section appeared in Top-K"
                >
                  <div className={styles.chartContainer}>
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={frequencyChartData} margin={{ top: 8, right: 16, left: 0, bottom: 8 }}>
                        <CartesianGrid {...chartGridProps(colors)} />
                        <XAxis dataKey="name" {...chartAxisProps(colors)} />
                        <YAxis domain={[0, 100]} unit="%" {...chartAxisProps(colors)} />
                        <Tooltip {...chartTooltipProps(colors)} />
                        <Bar dataKey="frequency" name="Retrieval %" radius={[4, 4, 0, 0]}>
                          {frequencyChartData.map((entry, idx) => (
                            <Cell
                              key={idx}
                              fill={
                                entry.frequency >= 70
                                  ? colors.success
                                  : entry.frequency >= 40
                                  ? colors.warning
                                  : colors.danger
                              }
                            />
                          ))}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </ChartCard>
              </div>

              <div className={styles.stackList}>
                {chunkScores.map((c) => {
                  const pct = Math.round((c.retrieval_frequency || 0) * 100);
                  const variant = pct >= 70 ? 'success' : pct >= 40 ? 'warning' : 'danger';
                  const toneCls =
                    pct >= 70 ? styles.toneGood : pct >= 40 ? styles.toneFair : styles.tonePoor;
                  return (
                    <div key={c.chunk_id} className={styles.itemCard}>
                      <div className={styles.itemHeader}>
                        <span className={styles.headingText}>{c.heading_text}</span>
                        <span className={`${styles.monoMeta} ${toneCls}`} data-ltr>
                          {pct}% ({Math.round((c.retrieval_frequency || 0) * 10)}/10 runs) · Avg Rank #
                          {c.avg_rank}
                        </span>
                      </div>
                      <ProgressBar value={pct} max={100} variant={variant} size="sm" />
                    </div>
                  );
                })}
              </div>
            </>
          )}
        </>
      )}

      {activeTab === 'ranks' && (
        <DataTable
          columns={rankColumns}
          rows={chunkScores.map((c) => ({ ...c, id: c.chunk_id }))}
          compact
          emptyMessage="No chunk rank scores available."
        />
      )}

      {activeTab === 'bluf' && (
        <div className={styles.stackList}>
          {chunkScores.length === 0 ? (
            <EmptyState
              title="No BLUF data"
              description="Run an audit to evaluate Bottom-Line-Up-Front opening answers."
            />
          ) : (
            chunkScores.map((c) => (
              <div key={c.chunk_id} className={styles.blufRow}>
                <div>
                  <div className={styles.headingText}>{c.heading_text}</div>
                  <div className={styles.blufSub}>
                    Direct Answer Score: <strong>{c.direct_answer_score}</strong> · Structured
                    Density: <strong>{c.structured_answer_density}</strong>
                  </div>
                </div>
                <Badge variant={c.bluf_passed ? 'success' : 'danger'}>
                  {c.bluf_passed ? 'BLUF passed' : 'Missing BLUF opening'}
                </Badge>
              </div>
            ))
          )}
        </div>
      )}

      {activeTab === 'shap' && (
        <>
          {globalShap.length === 0 ? (
            <EmptyState
              title="No SHAP feature data"
              description="Feature attribution values will appear after retrieval simulation completes."
            />
          ) : (
            <>
              <div className={styles.chartSpacing}>
                <ChartCard
                  title="Global SHAP feature impact"
                  description="Positive values increase retrieval probability; negative values reduce it"
                >
                  <div className={styles.chartContainer}>
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={shapChartData} margin={{ top: 8, right: 16, left: 0, bottom: 8 }}>
                        <CartesianGrid {...chartGridProps(colors)} />
                        <XAxis dataKey="feature" {...chartAxisProps(colors)} />
                        <YAxis {...chartAxisProps(colors)} />
                        <Tooltip {...chartTooltipProps(colors)} />
                        <Bar dataKey="impact" name="SHAP impact" radius={[4, 4, 0, 0]}>
                          {shapChartData.map((entry, idx) => (
                            <Cell
                              key={idx}
                              fill={entry.impact >= 0 ? colors.success : colors.danger}
                            />
                          ))}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </ChartCard>
              </div>

              <div className={styles.stackList}>
                {globalShap.map((item) => {
                  const isPos = item.shap_value >= 0;
                  const widthPct = Math.min(100, Math.round(Math.abs(item.shap_value) * 450));
                  return (
                    <div key={item.feature_name} className={styles.itemCard}>
                      <div className={styles.itemHeader}>
                        <code data-ltr>
                          {item.feature_name} (mean={item.feature_value})
                        </code>
                        <span
                          className={`${styles.monoMeta} ${isPos ? styles.toneGood : styles.tonePoor}`}
                          data-ltr
                        >
                          {isPos ? `+${item.shap_value}` : item.shap_value} SHAP impact
                        </span>
                      </div>
                      <ProgressBar
                        value={widthPct}
                        max={100}
                        variant={isPos ? 'success' : 'danger'}
                        size="sm"
                      />
                    </div>
                  );
                })}
              </div>
            </>
          )}
        </>
      )}
    </Card>
  );
}
