/**
 * Page 4: GEO Retrieval Audit (`frontend/src/pages/RetrievalAudit.jsx`)
 * Preserves: data-testid="page-4-retrieval-audit"
 */

import React from 'react';
import { useAudit } from '../hooks/useAudit.js';
import ScoreCard from '../components/ScoreCard.jsx';
import RetrievalChart from '../components/RetrievalChart.jsx';
import { PageHeader, Card, EvidenceBadge } from '../components/ui/index.js';
import styles from './RetrievalAudit.module.css';

export default function RetrievalAudit() {
  const { bundle } = useAudit();
  const retrieval = bundle?.retrieval || {};

  return (
    <div data-testid="page-4-retrieval-audit">
      <PageHeader
        title="AI retrieval audit"
        description={`Multi-query stochastic simulation (N=${retrieval.simulation_runs || 10} runs, Gaussian noise σ=0.01, 85% pool subsampling) with ${retrieval.scoring_mode || 'hybrid'} scoring.`}
        badge={<EvidenceBadge label={retrieval.evidence_label || 'Simulated'} />}
      />

      <div className={styles.scoresGrid}>
        <ScoreCard
          title="Rank-weighted GEO score"
          score={retrieval.geo_score}
          evidenceLabel="Simulated"
          conformalInterval={retrieval.conformal_interval}
          tooltipExplanation="Canonical rank-weighted retrieval frequency across all target chunks (never-retrieved chunks penalized at rank K+1)."
          tooltipFormula="GEO_Score = 100 × Σ(freq_c × (1/avg_rank_c)) / Σ(1/avg_rank_c)"
        />
        <ScoreCard
          title="Plain retrieval frequency"
          score={retrieval.plain_retrieval_frequency}
          suffix="%"
          evidenceLabel="Simulated"
          subtitle={`Top-${retrieval.top_k || 5} hit rate across ${retrieval.simulation_runs || 10} runs`}
          tooltipExplanation="Unweighted mean percentage of simulation runs in which target chunks appeared in Top-K."
        />
        <ScoreCard
          title="Structured answer readiness"
          score={retrieval.structured_answer_readiness}
          evidenceLabel="Rule"
          subtitle={`BLUF section ratio: ${Math.round((retrieval.bluf_section_ratio || 0.68) * 100)}%`}
          tooltipExplanation="Measures Bottom-Line-Up-Front (40–60 word opening answer) and HTML list/table extractability."
        />
      </div>

      <div className={styles.sectionSpacing}>
        <RetrievalChart
          chunkScores={retrieval.chunk_scores || []}
          globalShap={retrieval.global_shap_importance || []}
          evidenceLabel={retrieval.evidence_label}
        />
      </div>

      <Card>
        <div className={styles.sectionHeader}>
          <h3 className={styles.sectionTitle}>Grounded chunk fix suggestions (SHAP-driven)</h3>
          <EvidenceBadge label="Model estimate" />
        </div>
        <div className={styles.fixList}>
          {(retrieval.fix_suggestions || []).map((fix) => (
            <div key={fix.chunk_id} className={styles.fixCard}>
              <div className={styles.fixHeader}>
                <span className={styles.fixHeading}>
                  Section: &ldquo;{fix.heading_text}&rdquo; (Current retrieval freq:{' '}
                  {Math.round((fix.current_retrieval_frequency || 0) * 100)}%)
                </span>
                <span className={styles.liftBadge} data-ltr>
                  Est. lift: +{Math.round((fix.estimated_frequency_lift || 0.25) * 100)}%
                </span>
              </div>
              <div className={styles.weakFeature}>
                Primary weak feature: <code data-ltr>{fix.primary_weak_feature}</code>
              </div>
              <div className={styles.actionText}>
                <strong>Action:</strong> {fix.remediation_action}
              </div>
              {fix.competitor_benchmark_snippet && (
                <div className={styles.benchmarkBox}>
                  <strong>Competitor evidence benchmark:</strong> {fix.competitor_benchmark_snippet}
                </div>
              )}
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
