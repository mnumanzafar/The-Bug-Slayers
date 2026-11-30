/**
 * Page 10: Content Strategy (`frontend/src/pages/ContentStrategy.jsx`)
 * Preserves: data-testid="page-10-content-strategy"
 */

import React, { useState } from 'react';
import { useAudit } from '../hooks/useAudit.js';
import {
  PageHeader,
  Card,
  Tabs,
  DataTable,
  Badge,
  EvidenceBadge,
} from '../components/ui/index.js';
import styles from './ContentStrategy.module.css';

const TABS = [
  { id: 'clusters', label: 'Topic clusters (pillar → subtopics)' },
  { id: 'cannibalization', label: 'Keyword cannibalization' },
  { id: 'calendar', label: 'Editorial & refresh calendar' },
];

export default function ContentStrategy() {
  const { bundle } = useAudit();
  const strategy = bundle?.strategy || {};
  const [activeTab, setActiveTab] = useState('clusters');

  const calendarColumns = [
    {
      key: 'week',
      header: 'Schedule',
      render: (val) => (
        <span className={styles.weekMono} data-ltr>
          {val}
        </span>
      ),
    },
    {
      key: 'title',
      header: 'Deliverable Title',
      render: (val) => <strong>{val}</strong>,
    },
    { key: 'target_intent', header: 'Search Intent' },
    {
      key: 'priority',
      header: 'Priority',
      render: (val) => <Badge variant="success">{val}</Badge>,
    },
  ];

  return (
    <div data-testid="page-10-content-strategy">
      <PageHeader
        title="Content plan"
        description={`Clustering method: ${strategy.clustering_method || 'HDBSCAN/UMAP'} · Silhouette score: ${strategy.silhouette_score ?? 'N/A'}`}
        badge={<EvidenceBadge label={strategy.evidence_label || 'Model estimate'} />}
      />

      <div className={styles.tabsSpacing}>
        <Tabs tabs={TABS} activeId={activeTab} onChange={setActiveTab} />
      </div>

      {activeTab === 'clusters' && (
        <div className={styles.clusterGrid}>
          {(strategy.clusters || []).map((cl) => (
            <Card key={cl.cluster_id}>
              <div className={styles.clusterMeta}>Pillar cluster · {cl.coverage_status}</div>
              <h3 className={styles.clusterTitle}>{cl.pillar_title}</h3>
              <ul className={styles.subtopicList}>
                {(cl.subtopics || []).map((sub) => (
                  <li key={sub}>{sub}</li>
                ))}
              </ul>
            </Card>
          ))}
        </div>
      )}

      {activeTab === 'cannibalization' && (
        <Card>
          <h3 className={styles.sectionHeading}>Detected semantic &amp; keyword cannibalization</h3>
          <div className={styles.alertList}>
            {(strategy.cannibalization_alerts || []).map((al, i) => (
              <div key={i} className={styles.alertCard}>
                <div className={styles.alertQuery}>
                  Shared query: &ldquo;{al.shared_query}&rdquo; (Cosine overlap: {al.cosine_overlap})
                </div>
                <div className={styles.alertUrls} data-ltr>
                  {al.url_a} ↔ {al.url_b}
                </div>
                <div className={styles.alertAction}>
                  <strong>Action:</strong> {al.recommendation}
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}

      {activeTab === 'calendar' && (
        <Card>
          <h3 className={styles.sectionHeading}>
            Prioritized content publication &amp; refresh calendar
          </h3>
          <DataTable
            columns={calendarColumns}
            rows={(strategy.calendar || []).map((item) => ({ ...item, id: item.week }))}
          />
        </Card>
      )}
    </div>
  );
}
