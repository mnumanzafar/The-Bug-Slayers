/**
 * Page 19: Continuous Monitoring, Drift Alerts, Search Console & Integrations (`frontend/src/pages/MonitoringAndGSC.jsx`)
 * Preserves all data-testid attributes:
 *   page-19-monitoring-gsc, drift-alert-banner, integration-action-banner,
 *   monitoring-tab-{id}, monitoring-panel-{id}, monitoring-series-table,
 *   monitoring-alerts-table, gsc-quick-wins-table, create-github-issue-btn,
 *   send-slack-digest-btn
 */

import React, { useState } from 'react';
import { GitPullRequest, Send } from 'lucide-react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts';
import { useAudit } from '../hooks/useAudit.js';
import { useChartTheme } from '../hooks/useChartTheme.js';
import {
  chartAxisProps,
  chartGridProps,
  chartTooltipProps,
} from '../styles/chartTheme.js';
import {
  PageHeader,
  Card,
  ChartCard,
  Tabs,
  DataTable,
  Button,
  Badge,
  Banner,
  EvidenceBadge,
} from '../components/ui/index.js';
import styles from './MonitoringAndGSC.module.css';

const TABS = [
  { id: 'trends', label: 'Time-series trends' },
  { id: 'alerts', label: 'EWMA + PELT drift alerts' },
  { id: 'gsc', label: 'Google Search Console quick wins' },
  { id: 'integrations', label: 'Integrations & MCP server' },
];

export default function MonitoringAndGSC() {
  const { bundle } = useAudit();
  const mon = bundle?.monitoringGsc || {};
  const series = mon.series || [];
  const alerts = mon.alerts || [];
  const gsc = mon.gsc || {};
  const mcpTools = mon.mcp_tools || [];

  const [activeTab, setActiveTab] = useState('trends');
  const [integrationMessage, setIntegrationMessage] = useState(null);
  const colors = useChartTheme();

  const trendChartData = series.map((pt) => ({
    date: String(pt.timestamp || '').slice(0, 10),
    value: Number(pt.value || 0),
    metric: pt.metric_name,
  }));

  const seriesColumns = [
    {
      key: 'timestamp',
      header: 'Run Timestamp (UTC)',
      render: (val) => <code data-ltr>{val}</code>,
    },
    { key: 'metric_name', header: 'Metric' },
    {
      key: 'value',
      header: 'Score Value',
      align: 'end',
      render: (val) => <strong>{val}</strong>,
    },
  ];

  const alertColumns = [
    {
      key: 'alert_id',
      header: 'Alert ID',
      render: (val) => <code data-ltr>{val}</code>,
    },
    { key: 'metric_name', header: 'Metric' },
    {
      key: 'delta_points',
      header: 'Delta Points',
      align: 'end',
      render: (val) => <span className={styles.deltaNeg}>{val}</span>,
    },
    {
      key: 'detector_agreed',
      header: 'Detector Agreement',
      render: (val) => <Badge variant="info">{val}</Badge>,
    },
    { key: 'likely_cause_summary', header: 'Root-Cause Attribution' },
  ];

  const gscColumns = [
    {
      key: 'query',
      header: 'Query',
      render: (val) => <strong>{val}</strong>,
    },
    {
      key: 'page_url',
      header: 'Page URL',
      render: (val) => <code data-ltr>{val}</code>,
    },
    { key: 'impressions', header: 'Impressions', align: 'end' },
    { key: 'clicks', header: 'Clicks', align: 'end' },
    {
      key: 'ctr',
      header: 'CTR',
      align: 'end',
      render: (val) => `${(val * 100).toFixed(1)}%`,
    },
    { key: 'position', header: 'Avg Position', align: 'end' },
    { key: 'recommendation', header: 'Recommended Action' },
  ];

  return (
    <div data-testid="page-19-monitoring-gsc">
      <PageHeader
        title="Monitoring"
        description={`Target: ${mon.target_url || 'N/A'} · Cron schedule: ${mon.cron_schedule || 'Weekly'}`}
        badge={<EvidenceBadge label={mon.evidence_label || 'Observed'} />}
      />

      {alerts.length > 0 && (
        <div className={styles.bannerSpacing} data-testid="drift-alert-banner">
          <Banner
            variant="danger"
            title={`Dual drift alert confirmed (${alerts[0].detector_agreed})`}
          >
            {alerts[0].likely_cause_summary} (Linked snapshot diff page:{' '}
            <code data-ltr>{alerts[0].snapshot_diff_page_id}</code>)
          </Banner>
        </div>
      )}

      {integrationMessage && (
        <div className={styles.bannerSpacing} data-testid="integration-action-banner">
          <Banner
            variant="info"
            dismissible
            onDismiss={() => setIntegrationMessage(null)}
          >
            {integrationMessage}
          </Banner>
        </div>
      )}

      <div className={styles.tabsSpacing}>
        <Tabs
          tabs={TABS}
          activeId={activeTab}
          onChange={setActiveTab}
          testIdPrefix="monitoring"
        />
      </div>

      {activeTab === 'trends' && (
        <Card data-testid="monitoring-panel-trends">
          <h2 className={styles.panelHeading}>
            Scheduled audit time-series (APScheduler weekly runs)
          </h2>
          {trendChartData.length > 0 && (
            <div className={styles.chartSpacing}>
              <ChartCard
                title="Audit score trajectory"
                description="Historical Unified Score and Share-of-Model progression across scheduled runs"
              >
                <div className={styles.chartContainer}>
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={trendChartData} margin={{ top: 8, right: 16, left: 0, bottom: 8 }}>
                      <CartesianGrid {...chartGridProps(colors)} />
                      <XAxis dataKey="date" {...chartAxisProps(colors)} />
                      <YAxis domain={[0, 100]} {...chartAxisProps(colors)} />
                      <Tooltip {...chartTooltipProps(colors)} />
                      <Line
                        type="monotone"
                        dataKey="value"
                        name="Score"
                        stroke={colors.brand}
                        strokeWidth={2}
                        dot={{ r: 4, fill: colors.brand }}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </ChartCard>
            </div>
          )}
          <DataTable
            columns={seriesColumns}
            rows={series.map((pt, idx) => ({ ...pt, id: idx }))}
            data-testid="monitoring-series-table"
          />
        </Card>
      )}

      {activeTab === 'alerts' && (
        <Card data-testid="monitoring-panel-alerts">
          <h2 className={styles.panelHeading}>
            EWMA (λ=0.3, L=3σ) + Ruptures PELT change-point alerts
          </h2>
          <DataTable
            columns={alertColumns}
            rows={alerts.map((al) => ({ ...al, id: al.alert_id }))}
            data-testid="monitoring-alerts-table"
          />
        </Card>
      )}

      {activeTab === 'gsc' && (
        <Card data-testid="monitoring-panel-gsc">
          <div className={styles.panelHeaderRow}>
            <h2 className={styles.panelHeading}>
              Google Search Console quick wins (positions 4–20, high impressions, low CTR)
            </h2>
            <span className={styles.dateMeta}>
              Baseline date: <code data-ltr>{gsc.baseline_date}</code>
            </span>
          </div>
          <DataTable
            columns={gscColumns}
            rows={(gsc.quick_wins || []).map((qw, idx) => ({ ...qw, id: idx }))}
            data-testid="gsc-quick-wins-table"
          />
        </Card>
      )}

      {activeTab === 'integrations' && (
        <Card data-testid="monitoring-panel-integrations">
          <h2 className={styles.panelHeading}>
            Workflow integrations (GitHub, Jira, Slack, Chrome MV3 &amp; MCP server)
          </h2>
          <div className={styles.twoColGrid}>
            <Card variant="sunken">
              <h3 className={styles.subCardTitle}>Issue export &amp; digest webhooks</h3>
              <p className={styles.subCardDesc}>
                Push prioritized action items or weekly visibility summaries to team channels.
              </p>
              <div className={styles.pillRow}>
                <Button
                  type="button"
                  variant="primary"
                  size="sm"
                  icon={GitPullRequest}
                  onClick={() =>
                    setIntegrationMessage(
                      'Created GitHub Issue payload with acceptance criteria and Fix Pack snippet.'
                    )
                  }
                  data-testid="create-github-issue-btn"
                >
                  Create GitHub issue
                </Button>
                <Button
                  type="button"
                  variant="secondary"
                  size="sm"
                  icon={Send}
                  onClick={() =>
                    setIntegrationMessage(
                      'Sent weekly Block Kit digest to Slack webhook channel #seo-geo-alerts.'
                    )
                  }
                  data-testid="send-slack-digest-btn"
                >
                  Send Slack digest
                </Button>
              </div>
            </Card>

            <Card variant="sunken">
              <h3 className={styles.subCardTitle}>Model Context Protocol (MCP) server tools</h3>
              <p className={styles.subCardDesc}>
                Exposed stdio/SSE MCP tools for Claude Desktop, Cursor, and Windsurf:
              </p>
              <div className={styles.pillRow}>
                {mcpTools.map((tool) => (
                  <Badge key={tool} variant="info">
                    <code data-ltr>{tool}</code>
                  </Badge>
                ))}
              </div>
            </Card>
          </div>
        </Card>
      )}
    </div>
  );
}
