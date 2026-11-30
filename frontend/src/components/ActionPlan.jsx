/**
 * Prioritized Action Plan & 30-60-90 Day Roadmap Component (`frontend/src/components/ActionPlan.jsx`)
 */

import React, { useState } from 'react';
import { Card, Tabs, Badge, EvidenceBadge } from './ui/index.js';
import styles from './ActionPlan.module.css';

export default function ActionPlan({ recommendations = [], roadmap = null }) {
  const [viewMode, setViewMode] = useState('priority');

  const tabs = [
    { id: 'priority', label: 'Ranked actions', badge: recommendations.length },
    { id: 'roadmap', label: '30-60-90 day roadmap' },
  ];

  const priorityConfig = (p) => {
    if (p === 'high') return { cls: styles.recHigh, badge: 'danger' };
    if (p === 'medium') return { cls: styles.recMedium, badge: 'warning' };
    return { cls: styles.recLow, badge: 'info' };
  };

  return (
    <Card>
      <div className={styles.headerRow}>
        <div>
          <h3 className={styles.title}>Prioritized action plan &amp; 30-60-90 day roadmap</h3>
          <div className={styles.formula} data-ltr>
            Formula: Priority = S_gap × I_question × (0.5 + 0.5 · E_strength) / C_effort
          </div>
        </div>
      </div>

      <div className={styles.tabsSpacing}>
        <Tabs tabs={tabs} activeId={viewMode} onChange={setViewMode} />
      </div>

      {viewMode === 'priority' && (
        <div className={styles.recList}>
          {recommendations.map((rec, idx) => {
            const cfg = priorityConfig(rec.priority);
            return (
              <div
                key={rec.recommendation_id || idx}
                className={`${styles.recCard} ${cfg.cls}`}
              >
                <div className={styles.recHeader}>
                  <div className={styles.recHeaderLeft}>
                    <Badge variant={cfg.badge}>
                      #{idx + 1} · {rec.priority} priority ({rec.priority_score})
                    </Badge>
                    <span className={styles.recTitle}>{rec.title}</span>
                  </div>
                  <EvidenceBadge label={rec.evidence_label || 'Simulated'} />
                </div>
                <p className={styles.recDesc}>{rec.description}</p>
                <div className={styles.recMeta}>
                  <span>Source: {rec.source_module}</span>
                  <span>Effort: {rec.estimated_effort}/5</span>
                  <span>Horizon: {rec.roadmap_horizon}</span>
                  {rec.target_section && <span>Target: {rec.target_section}</span>}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {viewMode === 'roadmap' && roadmap && (
        <div className={styles.roadmapGrid}>
          {[
            {
              title: 'Days 0–30: Technical & schema foundations',
              items: roadmap.days_0_30_technical || [],
              cls: styles.colBrand,
            },
            {
              title: 'Days 30–60: On-page content & quick wins',
              items: roadmap.days_30_60_onpage || [],
              cls: styles.colInfo,
            },
            {
              title: 'Days 60–90: Authority, links & monitoring',
              items: roadmap.days_60_90_content_links || [],
              cls: styles.colSuccess,
            },
          ].map((col) => (
            <div key={col.title} className={`${styles.roadmapCol} ${col.cls}`}>
              <div className={styles.colTitle}>{col.title}</div>
              <ul className={styles.colList}>
                {col.items.map((item, idx) => (
                  <li key={idx}>{item}</li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      )}
    </Card>
  );
}
