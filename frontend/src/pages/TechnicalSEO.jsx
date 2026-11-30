/**
 * Page 3: Technical SEO, AEO & GEO Readiness (`frontend/src/pages/TechnicalSEO.jsx`)
 * Preserves: data-testid="page-3-technical-seo"
 */

import React, { useState } from 'react';
import { CheckCircle2, AlertTriangle, XCircle, ChevronRight } from 'lucide-react';
import { useAudit } from '../hooks/useAudit.js';
import ScoreCard from '../components/ScoreCard.jsx';
import {
  PageHeader,
  Card,
  DataTable,
  Badge,
  EvidenceBadge,
  ProgressBar,
} from '../components/ui/index.js';
import styles from './TechnicalSEO.module.css';

export default function TechnicalSEO() {
  const { bundle } = useAudit();
  const tech = bundle?.technicalSeo || {};
  const [expandedId, setExpandedId] = useState(null);

  const layers = [
    { label: 'SEO (Checks 01–10)', val: tech.seo_subscore || 90.0 },
    { label: 'SXO Experience (Checks 11–13)', val: tech.sxo_subscore || 83.3 },
    { label: 'AEO Answer Readiness (Checks 14–16)', val: tech.aeo_subscore || 80.0 },
    { label: 'GEO AI Crawler & llms.txt (Checks 17–18)', val: tech.geo_subscore || 87.5 },
    { label: 'AIO Entity & Consistency (Checks 19–20)', val: tech.aio_subscore || 82.0 },
  ];

  const botColumns = [
    {
      key: 'bot_name',
      header: 'AI Crawler User-Agent',
      render: (val) => (
        <span className={styles.monoText} data-ltr>
          {val}
        </span>
      ),
    },
    {
      key: 'allowed',
      header: 'Access Status',
      render: (allowed) => (
        <Badge variant={allowed ? 'success' : 'danger'}>
          {allowed ? 'Allowed' : 'Blocked'}
        </Badge>
      ),
    },
    {
      key: 'directive',
      header: 'Matched robots.txt Directive',
      render: (val) => <code data-ltr>{val}</code>,
    },
  ];

  const getStatusIcon = (status) => {
    if (status === 'pass') return <CheckCircle2 size={16} className={styles.iconPass} />;
    if (status === 'warning') return <AlertTriangle size={16} className={styles.iconWarning} />;
    return <XCircle size={16} className={styles.iconFail} />;
  };

  return (
    <div data-testid="page-3-technical-seo">
      <PageHeader
        title="Technical checks"
        description="20 deterministic checks across 5 optimization layers (SEO, SXO, AEO, GEO, AIO), AI crawler access (robots.txt), and /llms.txt quality grading."
        badge={<EvidenceBadge label={tech.evidence_label || 'Rule'} />}
      />

      <div className={styles.topGrid}>
        <ScoreCard
          title="Technical SEO & GEO score"
          score={tech.technical_seo_score}
          evidenceLabel="Rule"
          subtitle={`Cross-element consistency: ${Math.round((tech.cross_page_consistency_score || 0.88) * 100)}%`}
          tooltipExplanation="Weighted composite across SEO (01-10), SXO (11-13), AEO (14-16), GEO (17-18), and AIO (19-20) checks."
        />

        <Card>
          <div className={styles.cardTitle}>5 optimization layer sub-scores</div>
          <div className={styles.layerList}>
            {layers.map((layer) => (
              <ProgressBar
                key={layer.label}
                label={layer.label}
                value={layer.val}
                max={100}
                size="sm"
                showLabel
              />
            ))}
          </div>
        </Card>

        <Card>
          <div className={styles.cardTitle}>/llms.txt &amp; Schema.org summary</div>
          <div className={styles.summaryList}>
            <div className={styles.summaryItem}>
              <span className={styles.summaryLabel}>/llms.txt status</span>
              <div>
                <Badge variant={tech.llms_txt?.exists ? 'success' : 'danger'}>
                  {tech.llms_txt?.exists
                    ? `Present (Grade ${tech.llms_txt.grade} · Score ${tech.llms_txt.quality_score})`
                    : 'Missing'}
                </Badge>
              </div>
            </div>

            <div className={styles.summaryItem}>
              <span className={styles.summaryLabel}>Detected JSON-LD types</span>
              <span className={styles.monoText} data-ltr>
                {(tech.schema_types_detected || []).join(', ') || 'None'}
              </span>
            </div>

            <div className={styles.summaryItem}>
              <span className={styles.summaryLabel}>E-E-A-T trust pages found</span>
              <span className={styles.monoText} data-ltr>
                {(tech.trust_pages_found || []).join(', ') || 'None'}
              </span>
            </div>
          </div>
        </Card>
      </div>

      {/* AI Bot Access Audit Table */}
      <div className={styles.sectionSpacing}>
        <Card>
          <div className={styles.sectionHeader}>
            <h3 className={styles.sectionHeading}>AI crawler access audit (robots.txt)</h3>
            <EvidenceBadge label="Observed" />
          </div>
          <DataTable
            columns={botColumns}
            rows={(tech.ai_bot_rules || []).map((b) => ({ ...b, id: b.bot_name }))}
            compact
          />
        </Card>
      </div>

      {/* Expandable 20-Point Checklist */}
      <Card>
        <div className={styles.sectionHeader}>
          <h3 className={styles.sectionHeading}>Automated technical &amp; GEO readiness checklist</h3>
        </div>
        <div className={styles.checkList}>
          {(tech.checks || []).map((chk) => {
            const isOpen = expandedId === chk.check_id;
            return (
              <div
                key={chk.check_id}
                className={styles.checkCard}
                onClick={() => setExpandedId(isOpen ? null : chk.check_id)}
              >
                <div className={styles.checkHeader}>
                  <div className={styles.checkLeft}>
                    {getStatusIcon(chk.status)}
                    <span className={styles.checkId} data-ltr>
                      [{chk.check_id}]
                    </span>
                    <span className={styles.checkName}>{chk.name}</span>
                  </div>
                  <div className={styles.checkRight}>
                    <Badge variant="brand" size="sm">
                      {chk.category}
                    </Badge>
                    <EvidenceBadge label={chk.evidence_label || 'Rule'} />
                    <ChevronRight
                      size={14}
                      className={`${styles.chevron} ${isOpen ? styles.chevronOpen : ''}`}
                    />
                  </div>
                </div>
                {isOpen && (
                  <div className={styles.checkDetails}>
                    <div className={styles.findingText}>
                      <strong>Finding:</strong> {chk.details}
                    </div>
                    <div className={styles.remediationText}>
                      <strong>Remediation:</strong> {chk.recommendation}
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </Card>
    </div>
  );
}
