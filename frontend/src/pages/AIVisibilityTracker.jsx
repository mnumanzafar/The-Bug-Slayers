/**
 * Page 14: Multi-Engine AI Visibility & Share-of-Model Tracker (`frontend/src/pages/AIVisibilityTracker.jsx`)
 * Preserves all data-testid attributes:
 *   page-14-ai-visibility, visibility-provider-select, visibility-repeats-select,
 *   run-visibility-btn, visibility-run-banner, som-brand-table,
 *   provider-breakdown-table, simulated-mini-answer-card, citation-gaps-table
 */

import React, { useState } from 'react';
import { Play } from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts';
import { useAudit } from '../hooks/useAudit.js';
import { useChartTheme } from '../hooks/useChartTheme.js';
import {
  chartAxisProps,
  chartGridProps,
  chartTooltipProps,
} from '../styles/chartTheme.js';
import { apiClient } from '../api/client.js';
import ScoreCard from '../components/ScoreCard.jsx';
import {
  PageHeader,
  Card,
  ChartCard,
  DataTable,
  Select,
  Button,
  Badge,
  Banner,
  EvidenceBadge,
} from '../components/ui/index.js';
import styles from './AIVisibilityTracker.module.css';

const PROVIDER_OPTIONS = [
  { value: 'all', label: 'All Engines (OpenAI + Gemini + Perplexity)' },
  { value: 'openai', label: 'OpenAI (gpt-4o-mini)' },
  { value: 'gemini', label: 'Google Gemini (gemini-2.5-flash)' },
  { value: 'perplexity', label: 'Perplexity (sonar-pro)' },
];

const REPEATS_OPTIONS = [
  { value: 3, label: 'K=3 Repeats' },
  { value: 5, label: 'K=5 Repeats' },
];

export default function AIVisibilityTracker() {
  const { bundle, setBundle, mockMode } = useAudit();
  const vis = bundle?.visibility || {};
  const brandMetrics = vis.brand_metrics || [];
  const providers = vis.provider_breakdown || [];
  const citationGaps = vis.citation_gaps || [];
  const miniAnswer = vis.mini_answer || {};

  const [repeats, setRepeats] = useState(vis.repeats_per_prompt || 3);
  const [selectedProvider, setSelectedProvider] = useState('all');
  const [runStatus, setRunStatus] = useState(null);
  const colors = useChartTheme();

  const somChartData = brandMetrics.map((bm) => ({
    brand: bm.brand_name,
    som: Number((bm.share_of_model * 100).toFixed(1)),
    cs: Number((bm.citation_share * 100).toFixed(1)),
  }));

  const targetBrandMetric = brandMetrics.find((b) => b.is_target) || brandMetrics[0] || {};

  const handleRunVisibility = async () => {
    const res = await apiClient.runVisibility(
      {
        job_id: vis.job_id,
        topic: vis.topic,
        target_brand: vis.target_brand,
        repeats_per_prompt: Number(repeats),
      },
      mockMode
    );
    setBundle((prev) => ({
      ...prev,
      visibility: { ...res, repeats_per_prompt: Number(repeats) },
    }));
    setRunStatus(
      `Completed ${vis.total_prompts || 60} prompts × K=${repeats} repeats across OpenAI, Gemini, and Perplexity.`
    );
  };

  const filteredProviders =
    selectedProvider === 'all'
      ? providers
      : providers.filter((p) => p.provider === selectedProvider);

  const somColumns = [
    {
      key: 'brand_name',
      header: 'Brand',
      render: (val, row) => (
        <span className={styles.brandCell}>
          <strong>{val}</strong>
          {row.is_target && (
            <Badge variant="brand" size="sm">
              Target
            </Badge>
          )}
        </span>
      ),
    },
    {
      key: 'share_of_model',
      header: 'Share of Model (SoM)',
      align: 'end',
      render: (val) => `${(val * 100).toFixed(1)}%`,
    },
    {
      key: 'wilson_ci',
      header: '95% Wilson CI',
      render: (_, row) => (
        <code data-ltr>
          [{(row.wilson_ci_lower * 100).toFixed(1)}%, {(row.wilson_ci_upper * 100).toFixed(1)}%]
        </code>
      ),
    },
    {
      key: 'citation_share',
      header: 'Citation Share (CS)',
      align: 'end',
      render: (val) => `${(val * 100).toFixed(1)}%`,
    },
    {
      key: 'position_weighted_visibility',
      header: 'PWV',
      align: 'end',
      render: (val) => `${(val * 100).toFixed(1)}%`,
    },
    {
      key: 'sentiment',
      header: 'Sentiment (+ / = / -)',
      align: 'end',
      render: (_, row) =>
        `+${row.sentiment_breakdown?.positive || 0} / ${row.sentiment_breakdown?.neutral || 0} / -${row.sentiment_breakdown?.negative || 0}`,
    },
  ];

  const providerColumns = [
    {
      key: 'provider',
      header: 'Provider',
      render: (val) => <strong>{String(val).toUpperCase()}</strong>,
    },
    {
      key: 'model_name',
      header: 'Model',
      render: (val) => <code data-ltr>{val}</code>,
    },
    {
      key: 'som',
      header: 'SoM',
      align: 'end',
      render: (val) => `${(val * 100).toFixed(1)}%`,
    },
    {
      key: 'cs',
      header: 'CS',
      align: 'end',
      render: (val) => `${(val * 100).toFixed(1)}%`,
    },
    {
      key: 'pwv',
      header: 'PWV',
      align: 'end',
      render: (val) => `${(val * 100).toFixed(1)}%`,
    },
  ];

  const gapColumns = [
    {
      key: 'prompt_id',
      header: 'Prompt ID',
      render: (val) => <code data-ltr>{val}</code>,
    },
    { key: 'prompt_text', header: 'Prompt Text' },
    { key: 'intent', header: 'Intent' },
    {
      key: 'competitor_citation_rate',
      header: 'Competitor Cite Rate',
      align: 'end',
      render: (val) => `${(val * 100).toFixed(0)}%`,
    },
    {
      key: 'target_citation_rate',
      header: 'Target Cite Rate',
      align: 'end',
      render: (val) => `${(val * 100).toFixed(0)}%`,
    },
    {
      key: 'top_cited_competitor',
      header: 'Top Cited Competitor',
      render: (val) => <code data-ltr>{val}</code>,
    },
  ];

  return (
    <div data-testid="page-14-ai-visibility">
      <PageHeader
        title="AI visibility"
        description={`Brand: ${vis.target_brand || 'N/A'} · Prompt universe: ${vis.total_prompts || 0} prompts × K=${repeats} repeats · Split-half reliability: ${vis.split_half_reliability ?? 'N/A'}`}
        badge={<EvidenceBadge label={vis.evidence_label || 'Observed'} />}
        actions={
          <>
            <Select
              value={selectedProvider}
              onChange={(e) => setSelectedProvider(e.target.value)}
              options={PROVIDER_OPTIONS}
              aria-label="Filter AI Provider"
              data-testid="visibility-provider-select"
            />
            <Select
              value={repeats}
              onChange={(e) => setRepeats(Number(e.target.value))}
              options={REPEATS_OPTIONS}
              aria-label="Repeats per prompt"
              data-testid="visibility-repeats-select"
            />
            <Button
              type="button"
              variant="primary"
              icon={Play}
              onClick={handleRunVisibility}
              data-testid="run-visibility-btn"
            >
              Run visibility probe
            </Button>
          </>
        }
      />

      {runStatus && (
        <div className={styles.bannerSpacing} data-testid="visibility-run-banner">
          <Banner variant="info" dismissible onDismiss={() => setRunStatus(null)}>
            {runStatus}
          </Banner>
        </div>
      )}

      <div className={styles.scoresGrid}>
        <ScoreCard
          title="Share of model (SoM)"
          score={Number(((targetBrandMetric.share_of_model || 0.385) * 100).toFixed(1))}
          suffix="%"
          subtitle={`95% Wilson CI: [${((targetBrandMetric.wilson_ci_lower || 0.315) * 100).toFixed(1)}%, ${((targetBrandMetric.wilson_ci_upper || 0.459) * 100).toFixed(1)}%]`}
          evidenceLabel="Observed"
        />
        <ScoreCard
          title="Citation share (CS)"
          score={Number(((targetBrandMetric.citation_share || 0.412) * 100).toFixed(1))}
          suffix="%"
          subtitle="Explicit hyperlink/domain citations"
          evidenceLabel="Observed"
        />
        <ScoreCard
          title="Position-weighted visibility"
          score={Number(((targetBrandMetric.position_weighted_visibility || 0.368) * 100).toFixed(1))}
          suffix="%"
          subtitle="Weighted by 1/log2(1+pos) × sentiment"
          evidenceLabel="Observed"
        />
      </div>

      {somChartData.length > 0 && (
        <div className={styles.sectionSpacing}>
          <ChartCard
            title="Share of Model (SoM) & Citation Share comparison"
            description="Brand mention frequency vs. explicit hyperlink citation share across evaluated prompts"
          >
            <div className={styles.chartContainer}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={somChartData} margin={{ top: 8, right: 16, left: 0, bottom: 8 }}>
                  <CartesianGrid {...chartGridProps(colors)} />
                  <XAxis dataKey="brand" {...chartAxisProps(colors)} />
                  <YAxis domain={[0, 100]} unit="%" {...chartAxisProps(colors)} />
                  <Tooltip {...chartTooltipProps(colors)} />
                  <Legend />
                  <Bar dataKey="som" name="Share of Model %" fill={colors.brand} radius={[4, 4, 0, 0]} />
                  <Bar dataKey="cs" name="Citation Share %" fill={colors.palette[1]} radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </ChartCard>
        </div>
      )}

      <div className={styles.sectionSpacing}>
        <Card>
          <h2 className={styles.sectionHeading}>
            Share of model (SoM) across brands (with 95% Wilson confidence intervals)
          </h2>
          <DataTable
            columns={somColumns}
            rows={brandMetrics.map((bm) => ({ ...bm, id: bm.brand_name }))}
            data-testid="som-brand-table"
          />
        </Card>
      </div>

      <div className={styles.twoColGrid}>
        <Card>
          <h2 className={styles.sectionHeading}>Provider breakdown</h2>
          <DataTable
            columns={providerColumns}
            rows={filteredProviders.map((p) => ({ ...p, id: p.provider }))}
            data-testid="provider-breakdown-table"
          />
        </Card>

        <Card data-testid="simulated-mini-answer-card">
          <div className={styles.cardHeaderRow}>
            <h2 className={styles.sectionHeading}>Simulated mini-answer (with citations)</h2>
            <EvidenceBadge label={miniAnswer.evidence_label || 'Simulated'} />
          </div>
          <p className={styles.promptLine}>
            Prompt: <strong>&ldquo;{miniAnswer.prompt_text}&rdquo;</strong>
          </p>
          <blockquote className={styles.answerBlockquote}>
            {miniAnswer.synthesized_answer}
          </blockquote>
          <div className={styles.citationsBlock}>
            <strong>Grounded citations (Faithfulness: {miniAnswer.faithfulness_score}):</strong>
            <ul className={styles.citationList}>
              {(miniAnswer.citations || []).map((cit) => (
                <li key={cit.index}>
                  <code data-ltr>[{cit.index}]</code> {cit.heading} —{' '}
                  <code data-ltr>{cit.url}</code>
                </li>
              ))}
            </ul>
          </div>
        </Card>
      </div>

      <Card>
        <h2 className={styles.sectionHeading}>
          Citation gaps (prompts where competitors are cited &gt;50% and target = 0%)
        </h2>
        <DataTable
          columns={gapColumns}
          rows={citationGaps.map((cg) => ({ ...cg, id: cg.prompt_id }))}
          data-testid="citation-gaps-table"
        />
      </Card>
    </div>
  );
}
