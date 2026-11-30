/**
 * Page 15: Brand Truth & Hallucination Verifier (`frontend/src/pages/BrandTruth.jsx`)
 * Preserves all data-testid attributes:
 *   page-15-brand-truth, brand-truth-verdict-filter, brand-truth-claims-table, claim-row-{id}
 */

import React, { useState } from 'react';
import { useAudit } from '../hooks/useAudit.js';
import ScoreCard from '../components/ScoreCard.jsx';
import {
  PageHeader,
  Card,
  Select,
  Badge,
  EvidenceBadge,
} from '../components/ui/index.js';
import styles from './BrandTruth.module.css';

export default function BrandTruth() {
  const { bundle } = useAudit();
  const bt = bundle?.brandTruth || {};
  const claims = bt.claims || [];

  const [verdictFilter, setVerdictFilter] = useState('all');

  const filteredClaims =
    verdictFilter === 'all'
      ? claims
      : claims.filter((c) => c.verdict === verdictFilter);

  const filterOptions = [
    { value: 'all', label: `All Claims (${claims.length})` },
    { value: 'supported', label: 'Supported' },
    { value: 'contradicted', label: 'Contradicted (Hallucinations)' },
    { value: 'unverifiable', label: 'Unverifiable' },
  ];

  const verdictBadgeVariant = (v) => {
    if (v === 'supported') return 'success';
    if (v === 'contradicted') return 'danger';
    return 'warning';
  };

  return (
    <div data-testid="page-15-brand-truth">
      <PageHeader
        title="Brand accuracy"
        description={`Brand: ${bt.brand_name || 'BugSlayers'} · Hallucination rate: ${((bt.hallucination_rate ?? 0.12) * 100).toFixed(1)}%`}
        badge={<EvidenceBadge label={bt.evidence_label || 'Model estimate'} />}
        actions={
          <Select
            value={verdictFilter}
            onChange={(e) => setVerdictFilter(e.target.value)}
            options={filterOptions}
            aria-label="Filter Claim Verdict"
            data-testid="brand-truth-verdict-filter"
          />
        }
      />

      <div className={styles.scoresGrid}>
        <ScoreCard
          title="Brand accuracy score"
          score={bt.brand_truth_score ?? 88.0}
          subtitle="Formula: 100 × (S + 0.25·U) / Total"
          evidenceLabel="Model estimate"
        />
        <ScoreCard
          title="Supported claims"
          score={bt.supported_count ?? 7}
          maxScore={10}
          subtitle="Grounded in site chunks"
          evidenceLabel="Observed"
        />
        <ScoreCard
          title="Contradicted claims"
          score={bt.contradicted_count ?? 1}
          maxScore={10}
          subtitle={`Hallucination rate: ${((bt.hallucination_rate ?? 0.12) * 100).toFixed(1)}%`}
          evidenceLabel="Model estimate"
        />
        <ScoreCard
          title="Unverifiable claims"
          score={bt.unverifiable_count ?? 0}
          maxScore={10}
          subtitle="Missing from site corpus"
          evidenceLabel="Model estimate"
        />
      </div>

      <Card>
        <h2 className={styles.sectionHeading}>
          Atomic brand claims vs. ground-truth site chunks
        </h2>
        <div className={styles.tableWrap}>
          <table className={styles.table} data-testid="brand-truth-claims-table">
            <thead>
              <tr>
                <th className={styles.th}>Claim ID</th>
                <th className={styles.th}>Extracted LLM Claim</th>
                <th className={styles.th}>Verdict</th>
                <th className={styles.th}>Confidence</th>
                <th className={styles.th}>Ground-Truth Site Evidence</th>
                <th className={styles.th}>Corrective Copy / Schema Remediation</th>
              </tr>
            </thead>
            <tbody>
              {filteredClaims.map((clm) => (
                <tr
                  key={clm.claim_id}
                  className={styles.tr}
                  data-testid={`claim-row-${clm.claim_id}`}
                >
                  <td className={styles.td}>
                    <code data-ltr>{clm.claim_id}</code>
                  </td>
                  <td className={styles.td}>
                    <strong>&ldquo;{clm.claim_text}&rdquo;</strong>
                  </td>
                  <td className={styles.td}>
                    <Badge variant={verdictBadgeVariant(clm.verdict)}>
                      {String(clm.verdict || '').toUpperCase()}
                    </Badge>
                  </td>
                  <td className={styles.td}>
                    {Math.round(Number(clm.confidence || 0.9) * 100)}%
                  </td>
                  <td className={styles.td}>
                    <div>
                      <strong>{clm.matched_site_chunk_heading}:</strong>
                    </div>
                    <div className={styles.evidenceSub}>{clm.matched_site_evidence}</div>
                  </td>
                  <td className={styles.td}>{clm.remediation_suggestion}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
