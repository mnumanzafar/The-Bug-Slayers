/**
 * Page 16: Content Authenticity, AI-Likeness & Originality Engine (`frontend/src/pages/ContentAuthenticity.jsx`)
 * Preserves all data-testid attributes:
 *   page-16-content-authenticity, authenticity-epistemic-disclaimer,
 *   authenticity-tab-{id}, authenticity-panel-{id}, flagged-stock-sentences,
 *   section-infogain-table, entity-graph-table, expert-questions-list
 */

import React, { useState } from 'react';
import { useAudit } from '../hooks/useAudit.js';
import ScoreCard from '../components/ScoreCard.jsx';
import {
  PageHeader,
  Card,
  Tabs,
  DataTable,
  Badge,
  Banner,
  EvidenceBadge,
  ProgressBar,
} from '../components/ui/index.js';
import styles from './ContentAuthenticity.module.css';

const TABS = [
  { id: 'signals', label: 'Signals (S1–S7)' },
  { id: 'infogain', label: 'Information gain' },
  { id: 'entities', label: 'Entity @id graph' },
  { id: 'expert', label: 'Expert-interview questions' },
];

export default function ContentAuthenticity() {
  const { bundle } = useAudit();
  const auth = bundle?.authenticityV2 || {};
  const signals = auth.signals || {};
  const sectionGains = auth.section_information_gains || [];
  const entityNodes = auth.entity_nodes || [];
  const expertQuestions = auth.expert_questions || [];

  const [activeTab, setActiveTab] = useState('signals');

  const infoGainColumns = [
    {
      key: 'heading',
      header: 'Section Heading',
      render: (val) => <strong>{val}</strong>,
    },
    {
      key: 'info_gain',
      header: 'Information Gain (0–1)',
      align: 'end',
      render: (val) => <code data-ltr>{Number(val).toFixed(2)}</code>,
    },
    {
      key: 'unique_entities',
      header: 'Unique Entities Contributed',
      render: (val) => (val || []).join(', '),
    },
  ];

  const entityColumns = [
    {
      key: 'id',
      header: 'Entity ID',
      render: (val) => <code data-ltr>{val}</code>,
    },
    {
      key: 'label',
      header: 'Entity Label',
      render: (val) => <strong>{val}</strong>,
    },
    { key: 'type', header: 'Type' },
    {
      key: 'in_target',
      header: 'Present in Page Body',
      render: (val) => (
        <Badge variant={val ? 'success' : 'danger'}>{val ? 'Yes' : 'Missing'}</Badge>
      ),
    },
    {
      key: 'in_schema_id',
      header: 'Linked in JSON-LD @id',
      render: (val) => (
        <Badge variant={val ? 'success' : 'warning'}>{val ? 'Linked' : 'Add @id'}</Badge>
      ),
    },
  ];

  return (
    <div data-testid="page-16-content-authenticity">
      <PageHeader
        title="Content originality"
        description={`AI-likeness band: ${auth.ai_likeness_band || 'Low'} · Calibrated probability: ${auth.calibrated_probability ?? 0.18}`}
        badge={<EvidenceBadge label={auth.evidence_label || 'Model estimate'} />}
      />

      <div className={styles.bannerSpacing} data-testid="authenticity-epistemic-disclaimer">
        <Banner variant="info" title="Epistemic disclaimer">
          <div>{auth.disclaimer}</div>
          <div className={styles.fairnessNote}>
            <strong>Fairness calibration:</strong> {auth.subgroup_fpr_note}
          </div>
        </Banner>
      </div>

      <div className={styles.scoresGrid}>
        <ScoreCard
          title="Content authenticity"
          score={Number((100 - (auth.generic_content_score ?? 18.5)).toFixed(1))}
          subtitle={`AI-likeness band: ${auth.ai_likeness_band || 'Low'}`}
          evidenceLabel="Model estimate"
        />
        <ScoreCard
          title="Generic content score"
          score={auth.generic_content_score ?? 18.5}
          subtitle="Lower is more original (0–100)"
          evidenceLabel="Model estimate"
        />
        <ScoreCard
          title="Mean information gain"
          score={Math.round((auth.information_gain_mean ?? 0.64) * 100)}
          suffix="%"
          subtitle="Novelty vs top-5 SERP references"
          evidenceLabel="Model estimate"
        />
        <ScoreCard
          title="Unique facts & entities"
          score={auth.unique_facts_count ?? 14}
          maxScore={25}
          subtitle="Absent from competitor corpus"
          evidenceLabel="Observed"
        />
      </div>

      <div className={styles.tabsSpacing}>
        <Tabs
          tabs={TABS}
          activeId={activeTab}
          onChange={setActiveTab}
          testIdPrefix="authenticity"
        />
      </div>

      {activeTab === 'signals' && (
        <Card data-testid="authenticity-panel-signals">
          <h2 className={styles.panelHeading}>7-signal stylometric &amp; structural breakdown (S1–S7)</h2>
          <div className={styles.signalsGrid}>
            {Object.entries(signals).map(([sigKey, val]) => (
              <div key={sigKey} className={styles.signalBox}>
                <ProgressBar
                  label={sigKey}
                  value={Math.round(Number(val) * 100)}
                  max={100}
                  showLabel
                />
              </div>
            ))}
          </div>

          <h3 className={styles.subHeading}>Flagged stock / boilerplate sentences (S4)</h3>
          <ul className={styles.bulletList} data-testid="flagged-stock-sentences">
            {(auth.flagged_sentences || []).map((sent, idx) => (
              <li key={idx}>
                <code>&ldquo;{sent}&rdquo;</code> — Replace with concrete benchmark metrics or
                first-hand observations.
              </li>
            ))}
          </ul>
        </Card>
      )}

      {activeTab === 'infogain' && (
        <Card data-testid="authenticity-panel-infogain">
          <h2 className={styles.panelHeading}>Section-level information gain vs. competitor corpus</h2>
          <DataTable
            columns={infoGainColumns}
            rows={sectionGains.map((s, idx) => ({ ...s, id: idx }))}
            data-testid="section-infogain-table"
          />
        </Card>
      )}

      {activeTab === 'entities' && (
        <Card data-testid="authenticity-panel-entities">
          <h2 className={styles.panelHeading}>Entity coverage &amp; Schema.org @id graph alignment</h2>
          <DataTable
            columns={entityColumns}
            rows={entityNodes}
            data-testid="entity-graph-table"
          />
        </Card>
      )}

      {activeTab === 'expert' && (
        <Card data-testid="authenticity-panel-expert">
          <h2 className={styles.panelHeading}>
            Generated expert-interview questions (to inject first-hand E-E-A-T)
          </h2>
          <ol className={styles.orderedList} data-testid="expert-questions-list">
            {expertQuestions.map((q, idx) => (
              <li key={idx}>
                <strong>{q}</strong>
              </li>
            ))}
          </ol>
        </Card>
      )}
    </div>
  );
}
