/**
 * Page 7: Unified Report & Export (`frontend/src/pages/UnifiedReport.jsx`)
 * Preserves: data-testid="page-7-unified-report"
 */

import React from 'react';
import {
  FileText,
  FileCode,
  Table,
  Briefcase,
  Code,
  PenTool,
  Download,
  CheckCircle2,
} from 'lucide-react';
import { useAudit } from '../hooks/useAudit.js';
import { useExport } from '../hooks/useExport.js';
import ScoreCard from '../components/ScoreCard.jsx';
import ActionPlan from '../components/ActionPlan.jsx';
import AuditSummary from '../components/AuditSummary.jsx';
import { PageHeader, Card, Button, Badge, EvidenceBadge } from '../components/ui/index.js';
import styles from './UnifiedReport.module.css';

const EXPORT_ITEMS = [
  {
    id: 'pdf',
    icon: FileText,
    label: 'Full PDF report',
    desc: 'Complete multi-page executive & technical PDF deliverable',
  },
  {
    id: 'json',
    icon: FileCode,
    label: 'Full JSON schema',
    desc: 'Validated JSON contract for downstream pipelines',
  },
  {
    id: 'csv',
    icon: Table,
    label: 'CSV spreadsheet',
    desc: 'Action items, chunk scores & topic coverage matrix',
  },
  {
    id: 'executive',
    icon: Briefcase,
    label: 'Executive 1-page PDF',
    desc: 'Headline scores, ROI lift & 30-60-90 summary',
  },
  {
    id: 'developer',
    icon: Code,
    label: 'Developer JSON pack',
    desc: 'Technical fixes, JSON-LD, robots.txt & redirects',
  },
  {
    id: 'content',
    icon: PenTool,
    label: 'Content writer brief (MD)',
    desc: 'BLUF rewrites, structural outlines & expert questions',
  },
];

export default function UnifiedReport() {
  const { bundle, jobId, mockMode } = useAudit();
  const report = bundle?.report || {};
  const { downloadExport, exportingFormat, lastExported } = useExport(jobId, mockMode);

  const v2 = report.v2_breakdown || {};

  return (
    <div data-testid="page-7-unified-report">
      <PageHeader
        title="Audit report"
        description={`Target: ${report.target_url || 'N/A'} · Generated: ${report.generated_at?.slice(0, 19) || 'N/A'}`}
        badge={<EvidenceBadge label={report.evidence_label || 'Simulated'} />}
      />

      <div className={styles.scoresGrid}>
        <ScoreCard
          title="Unified score"
          score={report.unified_score_v2}
          evidenceLabel="Simulated"
          conformalInterval={report.conformal_interval}
          subtitle={`Baseline score: ${report.unified_score}/100`}
          tooltipExplanation="Composite score with automatic weight renormalization when optional LLM modules are skipped."
        />
        <ScoreCard
          title="Technical SEO & GEO"
          score={report.technical_seo_score}
          evidenceLabel="Rule"
          subtitle={`Site health: ${v2.site_health || 82.4}/100`}
        />
        <ScoreCard
          title="GEO retrieval score"
          score={report.geo_retrieval_score}
          evidenceLabel="Simulated"
          subtitle={`AI visibility SoM: ${v2.ai_visibility_som ?? 'N/A'}%`}
        />
        <ScoreCard
          title="Content coverage"
          score={report.content_coverage_score}
          evidenceLabel="Simulated"
          subtitle={`Brand accuracy: ${v2.brand_truth || 88.0}/100`}
        />
      </div>

      {/* Export Options Card */}
      <div className={styles.sectionSpacing}>
        <Card>
          <div className={styles.exportHeader}>
            <div>
              <h3 className={styles.exportTitle}>Export audit report &amp; role-based packs</h3>
              <div className={styles.exportSubtitle}>
                Download client PDF, machine-readable JSON/CSV, or role-tailored deliverables.
              </div>
            </div>
            {lastExported && (
              <Badge variant="success" icon={CheckCircle2}>
                Exported {lastExported.filename} ({lastExported.size} bytes)
              </Badge>
            )}
          </div>

          <div className={styles.exportGrid}>
            {EXPORT_ITEMS.map((item) => {
              const ItemIcon = item.icon;
              const isBusy = exportingFormat === item.id;
              return (
                <div key={item.id} className={styles.exportItem}>
                  <div>
                    <div className={styles.exportItemHeader}>
                      <ItemIcon size={16} className={styles.exportIcon} />
                      <span className={styles.exportLabel}>{item.label}</span>
                    </div>
                    <div className={styles.exportDesc}>{item.desc}</div>
                  </div>
                  <Button
                    type="button"
                    variant="secondary"
                    size="sm"
                    icon={Download}
                    loading={isBusy}
                    onClick={() => downloadExport(item.id)}
                  >
                    {isBusy ? 'Generating...' : 'Download'}
                  </Button>
                </div>
              );
            })}
          </div>
        </Card>
      </div>

      <div className={styles.sectionSpacing}>
        <ActionPlan
          recommendations={report.recommendations || []}
          roadmap={report.roadmap_30_60_90}
        />
      </div>

      <AuditSummary
        summaryText={report.shareable_summary || report.shareable_summary_text}
        beforeAfter={report.before_after_comparison || report.before_after}
      />
    </div>
  );
}
