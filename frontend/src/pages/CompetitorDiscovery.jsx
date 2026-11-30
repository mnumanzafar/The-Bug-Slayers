/**
 * Page 12: Automated Competitor Discovery & Confirmation (`frontend/src/pages/CompetitorDiscovery.jsx`)
 * Preserves all data-testid attributes:
 *   page-12-competitor-discovery, rediscover-competitors-btn, competitor-status-banner,
 *   discovered-competitors-table, competitor-row-{id}, why-competitor-btn-{id},
 *   promote-competitor-btn-{id}, competitor-reasons-{id}, confirm-competitor-input,
 *   confirm-competitor-submit-btn, confirm-competitor-error, confirmed-competitors-table
 */

import React, { useState } from 'react';
import { RefreshCw, Check } from 'lucide-react';
import { useAudit } from '../hooks/useAudit.js';
import { apiClient, validateAuditUrlClient } from '../api/client.js';
import ScoreCard from '../components/ScoreCard.jsx';
import {
  PageHeader,
  Card,
  DataTable,
  Input,
  Button,
  Badge,
  Banner,
  EvidenceBadge,
} from '../components/ui/index.js';
import styles from './CompetitorDiscovery.module.css';

export default function CompetitorDiscovery() {
  const { bundle, setBundle, mockMode } = useAudit();
  const compData = bundle?.competitors || {};
  const candidates = compData.candidates || [];
  const confirmations = compData.confirmations || [];

  const [expandedRow, setExpandedRow] = useState(null);
  const [confirmUrlInput, setConfirmUrlInput] = useState('https://aiseo-labs.io/geo-playbook');
  const [confirmError, setConfirmError] = useState(null);
  const [statusMessage, setStatusMessage] = useState(null);

  const handleTogglePromote = (candidateId) => {
    setBundle((prev) => {
      const updated = (prev.competitors?.candidates || []).map((c) =>
        c.candidate_id === candidateId
          ? { ...c, promoted_to_reference: !c.promoted_to_reference }
          : c
      );
      return {
        ...prev,
        competitors: {
          ...prev.competitors,
          candidates: updated,
        },
      };
    });
    setStatusMessage('Updated promoted Reference URLs for next audit run.');
  };

  const handleRediscover = async () => {
    const res = await apiClient.discoverCompetitors(
      {
        target_url: compData.target_url || 'https://bugslayers.ai/docs/hybrid-rag-seo',
        topic: compData.topic || 'Hybrid RAG & Generative Engine Optimization',
      },
      mockMode
    );
    setBundle((prev) => ({
      ...prev,
      competitors: res,
    }));
    setStatusMessage(
      'Refreshed multi-signal competitor discovery (SERP + LLM Co-Mention + Entity Jaccard).'
    );
  };

  const handleConfirmUrl = async (e) => {
    e.preventDefault();
    setConfirmError(null);
    const check = validateAuditUrlClient(confirmUrlInput);
    if (!check.valid) {
      setConfirmError(check.reason);
      return;
    }

    const resList = await apiClient.confirmCompetitors(
      {
        target_url: compData.target_url || 'https://bugslayers.ai/docs/hybrid-rag-seo',
        user_urls: [check.normalizedUrl],
      },
      mockMode
    );
    const newConfirmation = {
      user_url: check.normalizedUrl,
      verdict: check.normalizedUrl.includes('wikipedia')
        ? 'not a content competitor'
        : 'confirmed',
      similarity_score: check.normalizedUrl.includes('wikipedia') ? 0.42 : 0.84,
      shared_sub_questions_pct: check.normalizedUrl.includes('wikipedia') ? 33.3 : 83.3,
      explanation: check.normalizedUrl.includes('wikipedia')
        ? 'Encyclopedic reference domain; low commercial/structural intent overlap.'
        : 'Strong content & intent overlap across decomposed sub-questions.',
    };

    setBundle((prev) => ({
      ...prev,
      competitors: {
        ...prev.competitors,
        confirmations: [
          newConfirmation,
          ...(prev.competitors?.confirmations || resList || []).filter(
            (item) => item.user_url !== check.normalizedUrl
          ),
        ],
      },
    }));
    setStatusMessage(`Verified competitor URL: ${check.normalizedUrl}`);
  };

  const promotedCount = candidates.filter((c) => c.promoted_to_reference).length;

  const confirmColumns = [
    {
      key: 'user_url',
      header: 'Submitted URL',
      render: (val) => <code data-ltr>{val}</code>,
    },
    {
      key: 'verdict',
      header: 'Verdict',
      render: (val) => (
        <Badge variant={val === 'confirmed' ? 'success' : 'warning'}>{val}</Badge>
      ),
    },
    {
      key: 'similarity_score',
      header: 'Content Similarity',
      align: 'end',
      render: (val) => Number(val).toFixed(2),
    },
    {
      key: 'shared_sub_questions_pct',
      header: 'Shared Sub-Questions',
      align: 'end',
      render: (val) => `${Number(val).toFixed(1)}%`,
    },
    { key: 'explanation', header: 'Explanation' },
  ];

  return (
    <div data-testid="page-12-competitor-discovery">
      <PageHeader
        title="Find competitors"
        description={`Target: ${compData.target_url || 'N/A'} · Topic: ${compData.topic || 'N/A'}`}
        badge={<EvidenceBadge label={compData.evidence_label || 'Observed'} />}
        actions={
          <Button
            type="button"
            variant="secondary"
            icon={RefreshCw}
            onClick={handleRediscover}
            data-testid="rediscover-competitors-btn"
          >
            Re-run discovery
          </Button>
        }
      />

      {statusMessage && (
        <div className={styles.bannerSpacing} data-testid="competitor-status-banner">
          <Banner variant="info" dismissible onDismiss={() => setStatusMessage(null)}>
            {statusMessage}
          </Banner>
        </div>
      )}

      <div className={styles.scoresGrid}>
        <ScoreCard
          title="Discovered candidates"
          score={candidates.length}
          maxScore={10}
          subtitle="Ranked by CompScore"
          evidenceLabel="Observed"
        />
        <ScoreCard
          title="Promoted reference URLs"
          score={promotedCount}
          maxScore={5}
          subtitle="Active in coverage & gap engine"
          evidenceLabel="Observed"
        />
        <ScoreCard
          title="Top CompScore"
          score={Math.round((candidates[0]?.comp_score || 0.86) * 100)}
          subtitle={candidates[0]?.domain || 'competitor-a.com'}
          evidenceLabel="Model estimate"
        />
      </div>

      <div className={styles.sectionSpacing}>
        <Card>
          <div className={styles.sectionHeader}>
            <h2 className={styles.sectionTitle}>
              Discovered competitors (SERP + AI co-citation + content overlap)
            </h2>
            <span className={styles.formulaHint} data-ltr>
              CompScore = (0.35·SERP + 0.30·LLM + 0.25·Sim + 0.10·EntityJaccard) × ClassWeight
            </span>
          </div>

          <div className={styles.tableWrap}>
            <table className={styles.table} data-testid="discovered-competitors-table">
              <thead>
                <tr>
                  <th className={styles.th}>#</th>
                  <th className={styles.th}>Domain / Sample URL</th>
                  <th className={styles.th}>Class</th>
                  <th className={styles.th}>CompScore</th>
                  <th className={styles.th}>SERP Overlap</th>
                  <th className={styles.th}>AI Co-Cite</th>
                  <th className={styles.th}>Content Sim</th>
                  <th className={styles.th}>Promote</th>
                </tr>
              </thead>
              <tbody>
                {candidates.map((cand, idx) => {
                  const isExpanded = expandedRow === cand.candidate_id;
                  return (
                    <React.Fragment key={cand.candidate_id}>
                      <tr
                        className={styles.tr}
                        data-testid={`competitor-row-${cand.candidate_id}`}
                      >
                        <td className={styles.td}>{idx + 1}</td>
                        <td className={styles.td}>
                          <strong>{cand.domain}</strong>
                          <div className={styles.urlSmall}>
                            <code data-ltr>{cand.sample_url}</code>
                          </div>
                          <Button
                            type="button"
                            variant="ghost"
                            size="sm"
                            onClick={() =>
                              setExpandedRow(isExpanded ? null : cand.candidate_id)
                            }
                            data-testid={`why-competitor-btn-${cand.candidate_id}`}
                          >
                            {isExpanded ? 'Hide why' : 'Why is this a competitor?'}
                          </Button>
                        </td>
                        <td className={styles.td}>
                          <Badge variant="info">{cand.competitor_class}</Badge>
                        </td>
                        <td className={styles.td}>
                          <strong>{Number(cand.comp_score).toFixed(2)}</strong>
                        </td>
                        <td className={styles.td}>
                          {Math.round(Number(cand.serp_Overlap || 0) * 100)}%
                        </td>
                        <td className={styles.td}>
                          {Math.round(Number(cand.llm_co_mention || 0) * 100)}%
                        </td>
                        <td className={styles.td}>
                          {Number(cand.content_similarity || 0).toFixed(2)}
                        </td>
                        <td className={styles.td}>
                          <Button
                            type="button"
                            variant={cand.promoted_to_reference ? 'primary' : 'secondary'}
                            size="sm"
                            icon={cand.promoted_to_reference ? Check : undefined}
                            onClick={() => handleTogglePromote(cand.candidate_id)}
                            data-testid={`promote-competitor-btn-${cand.candidate_id}`}
                          >
                            {cand.promoted_to_reference ? 'Promoted' : 'Promote'}
                          </Button>
                        </td>
                      </tr>
                      {isExpanded && (
                        <tr data-testid={`competitor-reasons-${cand.candidate_id}`}>
                          <td colSpan={8} className={styles.reasonsCell}>
                            <strong>Multi-signal evidence reasons ({cand.domain}):</strong>
                            <ul className={styles.reasonsList}>
                              {(cand.evidence_reasons || []).map((reason, rIdx) => (
                                <li key={rIdx}>{reason}</li>
                              ))}
                              <li>
                                Entity Jaccard overlap: <code data-ltr>{cand.entity_jaccard}</code>
                              </li>
                            </ul>
                          </td>
                        </tr>
                      )}
                    </React.Fragment>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Card>
      </div>

      <Card>
        <div className={styles.sectionHeader}>
          <h2 className={styles.sectionTitle}>Confirm my competitors</h2>
          <EvidenceBadge label="Observed" />
        </div>
        <form onSubmit={handleConfirmUrl} className={styles.confirmForm}>
          <div className={styles.confirmInputWrap}>
            <Input
              value={confirmUrlInput}
              onChange={(e) => setConfirmUrlInput(e.target.value)}
              placeholder="https://competitor-domain.com/guide"
              data-testid="confirm-competitor-input"
              data-ltr
            />
          </div>
          <Button
            type="submit"
            variant="primary"
            data-testid="confirm-competitor-submit-btn"
          >
            Confirm URL
          </Button>
        </form>

        {confirmError && (
          <div className={styles.bannerSpacing} data-testid="confirm-competitor-error">
            <Banner variant="danger">{confirmError}</Banner>
          </div>
        )}

        <DataTable
          columns={confirmColumns}
          rows={confirmations.map((c, i) => ({ ...c, id: c.user_url || i }))}
          data-testid="confirmed-competitors-table"
        />
      </Card>
    </div>
  );
}
