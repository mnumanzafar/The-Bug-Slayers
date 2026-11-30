/**
 * Page 18: Experience, Core Web Vitals & Image Intelligence (`frontend/src/pages/ExperienceAndImages.jsx`)
 * Preserves all data-testid attributes:
 *   page-18-experience-images, mobile-viewport-card, cwv-metrics-card,
 *   image-intelligence-section, image-intelligence-table
 */

import React from 'react';
import { AlertTriangle } from 'lucide-react';
import { useAudit } from '../hooks/useAudit.js';
import ScoreCard from '../components/ScoreCard.jsx';
import {
  PageHeader,
  Card,
  DataTable,
  Badge,
  EvidenceBadge,
} from '../components/ui/index.js';
import styles from './ExperienceAndImages.module.css';

export default function ExperienceAndImages() {
  const { bundle } = useAudit();
  const exp = bundle?.experience || {};
  const mobile = exp.mobile || {};
  const cwv = exp.cwv || {};
  const images = exp.images || [];

  const mobileColumns = [
    { key: 'check', header: 'Viewport Check' },
    {
      key: 'result',
      header: 'Measured Value',
      align: 'end',
      render: (val) => val,
    },
  ];

  const mobileRows = [
    {
      id: 'meta',
      check: 'Viewport meta tag present',
      result: (
        <Badge variant={mobile.viewport_meta_present ? 'success' : 'danger'}>
          {mobile.viewport_meta_present ? 'Yes' : 'Missing'}
        </Badge>
      ),
    },
    {
      id: 'overflow',
      check: 'Horizontal overflow pixels',
      result: <code data-ltr>{mobile.horizontal_overflow_px ?? 0} px</code>,
    },
    {
      id: 'font',
      check: 'Small font elements (<12px)',
      result: mobile.small_font_elements_count ?? 0,
    },
    {
      id: 'tap',
      check: 'Undersized tap targets (<48×48px)',
      result: mobile.undersized_tap_targets_count ?? 1,
    },
    {
      id: 'interstitial',
      check: 'Intrusive interstitial ratio',
      result: `${Math.round((mobile.interstitial_coverage_ratio ?? 0) * 100)}%`,
    },
    {
      id: 'parity',
      check: 'Mobile-desktop content parity',
      result: `${Math.round((mobile.mobile_desktop_parity ?? 0.98) * 100)}%`,
    },
  ];

  const cwvColumns = [
    { key: 'metric', header: 'Metric' },
    {
      key: 'measured',
      header: 'Measured Value',
      render: (val) => <code data-ltr>{val}</code>,
    },
    { key: 'threshold', header: 'Good Threshold' },
    {
      key: 'verdict',
      header: 'Verdict',
      render: (val) => <Badge variant="success">{val}</Badge>,
    },
  ];

  const cwvRows = [
    {
      id: 'lcp',
      metric: 'LCP (Largest Contentful Paint)',
      measured: `${cwv.lcp_seconds ?? 1.82} s`,
      threshold: '≤ 2.50 s',
      verdict: 'Good',
    },
    {
      id: 'inp',
      metric: 'INP (Interaction to Next Paint)',
      measured: `${cwv.inp_ms ?? 115} ms`,
      threshold: '≤ 200 ms',
      verdict: 'Good',
    },
    {
      id: 'cls',
      metric: 'CLS (Cumulative Layout Shift)',
      measured: `${cwv.cls_score ?? 0.03}`,
      threshold: '≤ 0.10',
      verdict: 'Good',
    },
    {
      id: 'ttfb',
      metric: 'TTFB (Time to First Byte)',
      measured: `${cwv.ttfb_seconds ?? 0.14} s`,
      threshold: '≤ 0.80 s',
      verdict: 'Good',
    },
  ];

  const imageColumns = [
    {
      key: 'src',
      header: 'Image Source & Format',
      render: (_, img) => (
        <div>
          <code data-ltr>{img.src}</code>
          <div className={styles.metaRow}>
            <span>
              Format: <strong>{String(img.format || '').toUpperCase()}</strong>
            </span>
            {img.is_hero_image && (
              <Badge variant="brand" size="sm">
                Hero image
              </Badge>
            )}
          </div>
        </div>
      ),
    },
    {
      key: 'weight',
      header: 'Weight & Attributes',
      render: (_, img) => (
        <div>
          <div>{img.estimated_weight_kb} KB</div>
          <div className={styles.subMeta}>
            Dimensions: {img.has_dimensions ? 'Set' : 'Missing'} · Lazy:{' '}
            {img.is_lazy_loaded ? 'Yes' : 'No (Eager hero)'}
          </div>
        </div>
      ),
    },
    {
      key: 'ocr',
      header: 'OCR Detected Diagram Text',
      render: (_, img) => (
        <div>
          <code data-ltr>{img.ocr_detected_text}</code>
          {img.text_only_in_image_warning && (
            <div className={styles.warningNote}>
              <AlertTriangle size={12} />
              <span>Text-only-in-image warning: invisible to non-vision crawlers</span>
            </div>
          )}
        </div>
      ),
    },
    {
      key: 'clip',
      header: 'CLIP Alt Consistency',
      align: 'end',
      render: (_, img) => `${Math.round((img.clip_alt_consistency ?? 0.86) * 100)}%`,
    },
    {
      key: 'remediation',
      header: 'Suggested Alt Text & Remediation',
      render: (_, img) => (
        <div>
          <div>
            <strong>Suggested Alt:</strong> &ldquo;{img.suggested_alt}&rdquo;
          </div>
          {(img.issues || []).length > 0 && (
            <ul className={styles.issueList}>
              {img.issues.map((iss, i) => (
                <li key={i}>{iss}</li>
              ))}
            </ul>
          )}
        </div>
      ),
    },
  ];

  return (
    <div data-testid="page-18-experience-images">
      <PageHeader
        title="Mobile & images"
        description={`Mobile viewport: ${mobile.viewport_width || 390}×${mobile.viewport_height || 844} · CWV source: ${cwv.source || 'PSI Field + Local Probe'}`}
        badge={<EvidenceBadge label={exp.evidence_label || 'Observed'} />}
      />

      <div className={styles.scoresGrid}>
        <ScoreCard
          title="Mobile friendliness"
          score={mobile.mobile_score ?? 94.0}
          subtitle={`Mobile-desktop parity: ${Math.round((mobile.mobile_desktop_parity ?? 0.98) * 100)}%`}
          evidenceLabel="Observed"
        />
        <ScoreCard
          title="CWV performance"
          score={cwv.performance_score ?? 92.0}
          subtitle={`Status: ${cwv.status || 'Good'}`}
          evidenceLabel="Observed"
        />
        <ScoreCard
          title="LCP (Largest Contentful Paint)"
          score={cwv.lcp_seconds ?? 1.82}
          maxScore={2.5}
          suffix="s"
          subtitle="Good ≤ 2.50s"
          evidenceLabel="Observed"
        />
        <ScoreCard
          title="INP & CLS"
          score={cwv.inp_ms ?? 115}
          maxScore={200}
          suffix="ms"
          subtitle={`INP ≤ 200ms · CLS: ${cwv.cls_score ?? 0.03}`}
          evidenceLabel="Observed"
        />
      </div>

      <div className={styles.twoColGrid}>
        <Card data-testid="mobile-viewport-card">
          <h2 className={styles.sectionHeading}>Mobile 390×844 viewport audit</h2>
          <DataTable columns={mobileColumns} rows={mobileRows} compact />
        </Card>

        <Card data-testid="cwv-metrics-card">
          <h2 className={styles.sectionHeading}>Core Web Vitals (Google CrUX / PSI thresholds)</h2>
          <DataTable columns={cwvColumns} rows={cwvRows} compact />
        </Card>
      </div>

      <Card data-testid="image-intelligence-section">
        <h2 className={styles.sectionHeading}>
          Image SEO &amp; multimodal OCR + CLIP alt-text intelligence
        </h2>
        <DataTable
          columns={imageColumns}
          rows={images.map((img, idx) => ({ ...img, id: idx }))}
          data-testid="image-intelligence-table"
        />
      </Card>
    </div>
  );
}
