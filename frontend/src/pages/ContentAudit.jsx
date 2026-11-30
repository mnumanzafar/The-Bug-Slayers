/**
 * Page 5: Content Coverage Audit (`frontend/src/pages/ContentAudit.jsx`)
 * Preserves: data-testid="page-5-coverage-audit"
 */

import React from 'react';
import { AlertCircle, Star } from 'lucide-react';
import { useAudit } from '../hooks/useAudit.js';
import ScoreCard from '../components/ScoreCard.jsx';
import CoverageMatrix from '../components/CoverageMatrix.jsx';
import GapTable from '../components/GapTable.jsx';
import { PageHeader, StatCard, Card, EvidenceBadge } from '../components/ui/index.js';
import styles from './ContentAudit.module.css';

export default function ContentAudit() {
  const { bundle } = useAudit();
  const coverage = bundle?.coverage || {};

  return (
    <div data-testid="page-5-coverage-audit">
      <PageHeader
        title="Content coverage"
        description={`Evaluates ${coverage.total_sub_questions || 6} decomposed sub-questions across your page and reference competitors (Covered ≥ 0.65, Partial 0.40–0.64, Uncovered < 0.40).`}
        badge={<EvidenceBadge label={coverage.evidence_label || 'Simulated'} />}
      />

      <div className={styles.topGrid}>
        <ScoreCard
          title="Content coverage score"
          score={coverage.coverage_score}
          evidenceLabel="Simulated"
          subtitle={`Semantic entity coverage: ${coverage.entity_coverage_score || 78.5}%`}
          tooltipExplanation="Importance-weighted average coverage across all decomposed topic sub-questions."
        />

        <Card>
          <StatCard
            label="Semantic gaps detected"
            value={(coverage.gaps || []).length}
            icon={AlertCircle}
          />
          <div className={styles.statBreakdown}>
            <span>
              Covered: <span className={styles.goodCount}>{coverage.covered_count}</span>
            </span>
            <span>
              Partial: <span className={styles.fairCount}>{coverage.partial_count}</span>
            </span>
            <span>
              Uncovered: <span className={styles.poorCount}>{coverage.uncovered_count}</span>
            </span>
          </div>
        </Card>

        <Card>
          <StatCard
            label="Gold opportunities"
            value={coverage.gold_opportunities_count || 1}
            icon={Star}
          />
          <div className={styles.statBreakdown}>
            High-value sub-questions where neither your page nor any competitor scores ≥ 0.50.
          </div>
        </Card>
      </div>

      <div className={styles.sectionSpacing}>
        <CoverageMatrix
          subQuestions={coverage.sub_questions || []}
          matrixCells={coverage.matrix || coverage.matrix_cells || []}
          evidenceLabel={coverage.evidence_label}
        />
      </div>

      <GapTable gaps={coverage.gaps || []} evidenceLabel={coverage.evidence_label} />
    </div>
  );
}
