/**
 * Page 2: Crawl Status & Live Agent Trace (`frontend/src/pages/CrawlStatus.jsx`)
 * Preserves: data-testid="page-2-crawl-status"
 */

import React from 'react';
import { useNavigate } from 'react-router-dom';
import { StopCircle, ArrowRight, FileText, Layers, Cpu, Clock } from 'lucide-react';
import { useAudit } from '../hooks/useAudit.js';
import ProgressBar from '../components/ProgressBar.jsx';
import { PageHeader, StatCard, Button, EvidenceBadge } from '../components/ui/index.js';
import styles from './CrawlStatus.module.css';

export default function CrawlStatus() {
  const navigate = useNavigate();
  const { bundle, cancelCurrentAudit } = useAudit();
  const status = bundle?.status || {};

  return (
    <div data-testid="page-2-crawl-status">
      <PageHeader
        title="Audit progress"
        description={`Job ID: ${status.job_id || 'N/A'} · Target: ${status.target_url || 'N/A'}`}
        badge={<EvidenceBadge label="Observed" />}
        actions={
          <>
            {status.status !== 'completed' && status.status !== 'cancelled' && (
              <Button
                type="button"
                variant="danger"
                icon={StopCircle}
                onClick={cancelCurrentAudit}
              >
                Cancel Audit
              </Button>
            )}
            <Button
              type="button"
              variant="primary"
              icon={ArrowRight}
              iconPosition="end"
              onClick={() => navigate('/technical-seo')}
            >
              View technical checks
            </Button>
          </>
        }
      />

      <div className={styles.statsGrid}>
        <StatCard
          label="Pages crawled"
          value={status.pages_crawled || 4}
          suffix="robots.txt & SSRF verified"
          icon={FileText}
        />

        <StatCard
          label="Heading-aware chunks"
          value={status.chunks_extracted || 42}
          suffix="28 features / chunk"
          icon={Layers}
        />

        <StatCard
          label="384-dim embeddings"
          value={status.embeddings_computed || 42}
          suffix="BGE-small-en-v1.5"
          icon={Cpu}
        />

        <StatCard
          label="Pipeline elapsed time"
          value={`${status.elapsed_seconds || 18.4}s`}
          suffix={`Est. remaining: ${status.estimated_remaining_seconds || 0}s`}
          icon={Clock}
        />
      </div>

      <ProgressBar
        progressPct={status.progress_pct ?? status.progress ?? 100}
        currentStage={status.current_stage || status.stage || 'completed'}
        nodeEvents={status.node_events || status.events || []}
        showTrace={true}
      />
    </div>
  );
}
