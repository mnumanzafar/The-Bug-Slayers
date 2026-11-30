"""
Tests for Phase 21 — Module 21 (Monitoring, Integrations, Ticket Export, MCP Server),
Module 22 (SEO Copilot RAG), and Module 24 (Google Search Console & Analytics).
Covers V-60 to V-70.
"""
from __future__ import annotations

from uuid import uuid4

import pytest

from contracts.v2_schemas import (
    AlertEventSchema,
    CopilotChatRequest,
    CopilotChatResponse,
    GSCConnectorResult,
    GSCRowSchema,
    MetricPointSchema,
    MonitorConfigSchema,
    TicketExportItem,
)
from core.copilot.seo_copilot import REFUSAL_MESSAGE, SEOCopilot
from core.gsc.gsc_connector import GA4FeatureFlaggedConnector, GSCConnector
from core.monitoring.drift_detector import DriftDetector, EWMADetector, PELTDetector
from core.monitoring.mcp_server import LocalMCPServer, MCPAuthorizationError
from core.monitoring.notifier import DigestFormatter, EmailNotifier, SlackNotifier
from core.monitoring.scheduler import AuditScheduler, _parse_cron_fields
from core.monitoring.ticket_exporter import TicketExporter


# ── Test 1: M21.1 Scheduler & Metric Time-Series (V-63) ────────────────────
class TestAuditScheduler:

    def test_register_record_and_remove_monitor(self) -> None:
        """Scheduler registers monitors, records time-series points, and removes cleanly."""
        scheduler = AuditScheduler()
        config = scheduler.register_monitor(
            target_url="https://bugslayers.io/docs",
            topic="AI SEO Audit",
            cron_schedule="0 9 * * 1",
        )
        assert isinstance(config, MonitorConfigSchema)
        assert len(scheduler.list_monitors()) == 1

        pt1 = scheduler.record_metric(config.monitor_id, "share_of_model", 64.5)
        pt2 = scheduler.record_metric(config.monitor_id, "share_of_model", 66.0)
        pt3 = scheduler.record_metric(config.monitor_id, "site_health", 91.0)

        assert pt1 is not None and pt2 is not None and pt3 is not None
        som_series = scheduler.get_series(config.monitor_id, metric_name="share_of_model")
        assert len(som_series) == 2
        assert som_series[0].value == 64.5

        assert scheduler.remove_monitor(config.monitor_id) is True
        assert scheduler.get_monitor(config.monitor_id) is None

    def test_invalid_cron_expression_raises_value_error(self) -> None:
        """Invalid cron expression (not 5 fields) raises ValueError."""
        with pytest.raises(ValueError, match="5-field cron"):
            _parse_cron_fields("0 9 *")


# ── Test 2: M21.1 EWMA + PELT Drift Detection & Snapshot Diff Link (V-64) ──
class TestDriftDetector:

    def test_drift_alert_requires_rule_and_detector_agreement(self) -> None:
        """Large sudden drop triggers EWMA + PELT + rule threshold and links snapshot diff."""
        detector = DriftDetector(rule_threshold=10.0)
        monitor_id = uuid4()
        diff_page_id = uuid4()

        # Stable baseline around 75, then sharp drop to 45
        raw_vals = [75.0, 76.0, 74.5, 75.5, 75.0, 46.0, 44.0, 45.0]
        series = [
            MetricPointSchema(metric_name="visibility_som", value=v)
            for v in raw_vals
        ]

        alerts = detector.analyze(
            monitor_id=monitor_id,
            metric_name="visibility_som",
            series=series,
            snapshot_diff_page_id=diff_page_id,
        )

        assert len(alerts) == 1
        alert = alerts[0]
        assert isinstance(alert, AlertEventSchema)
        assert alert.monitor_id == monitor_id
        assert alert.delta_points < -10.0
        assert alert.detector_agreed in ("ewma", "pelt", "both")
        assert alert.snapshot_diff_page_id == diff_page_id
        assert "dropped" in alert.likely_cause_summary

    def test_minor_fluctuation_does_not_trigger_alert(self) -> None:
        """Small noise below rule threshold produces zero alerts (false-alarm suppression)."""
        detector = DriftDetector(rule_threshold=10.0)
        series = [
            MetricPointSchema(metric_name="visibility_som", value=v)
            for v in [70.0, 71.0, 69.5, 70.5, 68.5, 69.0]
        ]
        alerts = detector.analyze(
            monitor_id=uuid4(),
            metric_name="visibility_som",
            series=series,
        )
        assert alerts == []


# ── Test 3: M21.2 Email & Slack Notifier & Digest Formatting (V-65) ────────
class TestNotifierAndDigest:

    def test_unconfigured_notifiers_degrade_gracefully(self) -> None:
        """Email and Slack notifiers return False without raising when unconfigured."""
        email_notifier = EmailNotifier()
        slack_notifier = SlackNotifier()

        assert email_notifier.is_configured is False
        assert slack_notifier.is_configured is False
        assert email_notifier.send(["team@bugslayers.io"], "Subject", "<p>Body</p>") is False
        assert slack_notifier.send("Test alert") is False

    def test_digest_formatter_html_and_slack_text(self) -> None:
        """DigestFormatter renders alerts into HTML tables and Slack bullet lists."""
        alert = AlertEventSchema(
            monitor_id=uuid4(),
            metric_name="geo_score",
            delta_points=-14.5,
            detector_agreed="both",
            likely_cause_summary="geo_score dropped by 14.5 points.",
        )

        html_out = DigestFormatter.format_alert_digest([alert], format_type="html")
        text_out = DigestFormatter.format_alert_digest([alert], format_type="text")
        weekly = DigestFormatter.format_weekly_summary(
            target_url="https://bugslayers.io",
            metrics={"GEO Score": 78.5, "Site Health": 92.0},
            alerts_count=1,
        )

        assert "<table" in html_out and "geo_score" in html_out
        assert "*geo_score*" in text_out
        assert "Weekly SEO Summary" in weekly and "78.5" in weekly


# ── Test 4: M21.3 GitHub & Jira Deduplicated Ticket Exporter (V-66) ────────
class TestTicketExporter:

    def test_deduplicates_identical_issues_and_exports_dry_run(self) -> None:
        """TicketExporter deduplicates repeated findings and formats GitHub/Jira payloads."""
        exporter = TicketExporter()

        raw_issues = [
            {
                "title": "Missing FAQPage JSON-LD Schema",
                "problem_statement": "Target page lacks FAQPage structured data.",
                "evidence_summary": "Check 15 failed on /pricing.",
                "fix_snippet": '{"@context":"https://schema.org","@type":"FAQPage"}',
                "acceptance_test": "Validate FAQPage in Rich Results Test.",
                "priority": "High",
            },
            # Duplicate of the first issue
            {
                "title": "Missing FAQPage JSON-LD Schema",
                "problem_statement": "Target page lacks FAQPage structured data.",
                "priority": "High",
            },
            {
                "title": "Blocked PerplexityBot in robots.txt",
                "problem_statement": "User-agent: PerplexityBot is disallowed.",
                "priority": "High",
            },
        ]

        tickets = exporter.build_deduplicated_tickets(raw_issues)
        assert len(tickets) == 2
        assert all(isinstance(t, TicketExportItem) for t in tickets)
        assert tickets[0].ticket_key.startswith("TBS-")

        gh_results = exporter.export_to_github(tickets)
        jira_results = exporter.export_to_jira(tickets)

        assert len(gh_results) == 2
        assert gh_results[0]["status"] == "dry_run"
        assert "Acceptance Test" in gh_results[0]["payload"]["body"]
        assert len(jira_results) == 2
        assert jira_results[0]["status"] == "dry_run"


# ── Test 5: M21.5 Localhost Token-Protected MCP Server (V-68) ──────────────
class TestLocalMCPServer:

    def test_mcp_server_executes_all_four_tools_with_valid_token(self) -> None:
        """MCP server exposes and executes audit_url, discover_competitors, get_visibility, generate_fixpack."""
        server = LocalMCPServer(auth_token="secret-local-token-123")
        tool_names = [t["name"] for t in server.list_tools()]
        assert set(tool_names) == {
            "audit_url",
            "discover_competitors",
            "get_visibility",
            "generate_fixpack",
        }

        res_audit = server.call_tool(
            "audit_url",
            {"target_url": "https://bugslayers.io", "topic": "AI SEO"},
            token="secret-local-token-123",
        )
        assert res_audit["tool"] == "audit_url"
        assert res_audit["checks_count"] >= 18

        res_comp = server.call_tool(
            "discover_competitors",
            {"target_url": "https://bugslayers.io", "topic": "AI SEO"},
            token="secret-local-token-123",
        )
        assert len(res_comp["planned_queries"]) >= 3

        res_vis = server.call_tool(
            "get_visibility",
            {"brand_name": "BugSlayers", "target_domain": "bugslayers.io", "topic": "AI SEO"},
            token="secret-local-token-123",
        )
        assert res_vis["prompt_count"] >= 10

        res_fix = server.call_tool(
            "generate_fixpack",
            {"target_url": "https://bugslayers.io", "title": "Bug Slayers GEO Guide"},
            token="secret-local-token-123",
        )
        assert res_fix["all_valid"] is True
        assert "json_ld" in res_fix["artifacts"]

    def test_mcp_server_rejects_invalid_token_and_non_local_host(self) -> None:
        """MCP server blocks bad tokens and non-localhost clients."""
        server = LocalMCPServer(auth_token="valid-token")

        with pytest.raises(MCPAuthorizationError, match="Invalid or missing"):
            server.call_tool(
                "audit_url",
                {"target_url": "https://bugslayers.io", "topic": "SEO"},
                token="wrong-token",
            )

        with pytest.raises(MCPAuthorizationError, match="non-local"):
            server.call_tool(
                "audit_url",
                {"target_url": "https://bugslayers.io", "topic": "SEO"},
                token="valid-token",
                client_host="192.168.1.50",
            )

        with pytest.raises(ValueError, match="local-only"):
            LocalMCPServer(bind_host="0.0.0.0")


# ── Test 6: M22 SEO Copilot RAG & Strict Faithfulness Refusal (V-70) ───────
class TestSEOCopilot:

    def test_copilot_answers_from_audit_items_and_official_docs_with_citations(self) -> None:
        """SEO Copilot returns grounded answers with [Audit ▸ ...] and [Docs ▸ ...] citations."""
        copilot = SEOCopilot()
        job_id = uuid4()

        copilot.index_audit_items(
            job_id=job_id,
            items=[
                {
                    "label": "[Audit ▸ Tech Check #17]",
                    "reference_id": "check-17",
                    "text": (
                        "Target page robots.txt blocks PerplexityBot and GPTBot, reducing "
                        "generative citation visibility."
                    ),
                },
                {
                    "label": "[Audit ▸ Retrieval #04]",
                    "reference_id": "chunk-04",
                    "text": (
                        "The pricing section chunk achieved a 0.82 GEO retrieval frequency "
                        "across 10 stochastic runs."
                    ),
                },
            ],
        )

        # Question matching indexed audit item + official docs
        req = CopilotChatRequest(
            job_id=job_id,
            question="Why is PerplexityBot blocked in robots.txt and how does it affect citations?",
        )
        resp = copilot.chat(req)

        assert isinstance(resp, CopilotChatResponse)
        assert resp.refused_for_lack_of_evidence is False
        assert resp.faithfulness_score >= 0.45
        assert len(resp.citations) >= 1
        assert any("PerplexityBot" in c.snippet for c in resp.citations)

    def test_copilot_strictly_refuses_when_no_evidence_exists(self) -> None:
        """SEO Copilot refuses with 'I don't have evidence for that' on unsupported questions."""
        copilot = SEOCopilot()
        job_id = uuid4()

        req = CopilotChatRequest(
            job_id=job_id,
            question="What was the company's Q4 cryptocurrency mining hardware revenue in Antarctica?",
        )
        resp = copilot.chat(req)

        assert resp.refused_for_lack_of_evidence is True
        assert resp.answer == REFUSAL_MESSAGE
        assert resp.citations == []


# ── Test 7: M24 GSC Connector, Quick Wins, Cannibalization & GA4 Flag (V-60, V-61, V-62)
class TestGSCConnector:

    def test_gsc_baseline_quick_wins_and_cannibalization(self) -> None:
        """GSC connector saves dated baseline, finds pos 4-20 quick wins, and detects cannibalization."""
        connector = GSCConnector()
        prop = "https://bugslayers.io/"

        rows = [
            # Quick win candidate: position 6.2 (in [4, 20]), high impressions (5000), low CTR (0.012 vs bucket median)
            GSCRowSchema(
                property_url=prop,
                date_range="2026-01-01..2026-01-31",
                query="ai seo audit tool",
                page_url="https://bugslayers.io/platform",
                clicks=60,
                impressions=5000,
                ctr=0.012,
                position=6.2,
            ),
            # Second page ranking for the same query -> cannibalization!
            GSCRowSchema(
                property_url=prop,
                date_range="2026-01-01..2026-01-31",
                query="ai seo audit tool",
                page_url="https://bugslayers.io/blog/ai-seo-audit",
                clicks=25,
                impressions=1200,
                ctr=0.0208,
                position=9.4,
            ),
            # High CTR in same 4-6 bucket to establish healthy bucket median
            GSCRowSchema(
                property_url=prop,
                date_range="2026-01-01..2026-01-31",
                query="geo optimization checklist",
                page_url="https://bugslayers.io/checklist",
                clicks=180,
                impressions=2000,
                ctr=0.09,
                position=5.1,
            ),
            GSCRowSchema(
                property_url=prop,
                date_range="2026-01-01..2026-01-31",
                query="generative engine ranking guide",
                page_url="https://bugslayers.io/guide",
                clicks=150,
                impressions=1500,
                ctr=0.10,
                position=4.8,
            ),
            # Low impressions query
            GSCRowSchema(
                property_url=prop,
                date_range="2026-01-01..2026-01-31",
                query="obscure long tail query",
                page_url="https://bugslayers.io/misc",
                clicks=1,
                impressions=50,
                ctr=0.02,
                position=12.0,
            ),
        ]

        result = connector.analyze_property(property_url=prop, rows=rows)

        assert isinstance(result, GSCConnectorResult)
        assert result.property_url == prop
        assert connector.get_baseline_snapshot(prop) is not None

        # Quick win found for 'ai seo audit tool'
        assert len(result.quick_wins) >= 1
        top_win = result.quick_wins[0]
        assert top_win.query == "ai seo audit tool"
        assert 4.0 <= top_win.position <= 20.0
        assert top_win.current_ctr < top_win.expected_bucket_ctr
        assert top_win.priority_score > 0.0

        # Cannibalization detected for 'ai seo audit tool'
        assert "ai seo audit tool" in result.cannibalized_queries
        assert len(result.cannibalized_queries["ai seo audit tool"]) == 2

    def test_ga4_connector_feature_flag(self) -> None:
        """GA4 connector respects its feature flag (V-62)."""
        disabled_ga4 = GA4FeatureFlaggedConnector(enabled=False)
        res_off = disabled_ga4.fetch_engagement_summary()
        assert res_off["enabled"] is False
        assert res_off["status"] == "disabled_by_feature_flag"

        enabled_ga4 = GA4FeatureFlaggedConnector(
            enabled=True,
            property_id="GA4-998877",
            access_token="oauth-token",
        )
        res_on = enabled_ga4.fetch_engagement_summary()
        assert res_on["enabled"] is True
        assert res_on["status"] == "ready"

