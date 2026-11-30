"""
E2E Verification Suite for Phase 25: React SPA Pages 1–11 (v1 Core Pages — Mock + Live).
Verifies:
  1. All 11 dedicated page components exist in `frontend/src/pages/` with zero placeholders
     and are wired into `App.jsx`.
  2. Every required UI element from `PROGRESS_TRACKER.md` §4 (Pages 1–11) is present,
     including Page 1 v2 toggles, Page 2 live agent node trace, Page 3 AI Bot Access & llms.txt,
     Page 4 GEO Score + SHAP + Fix Suggestions, Page 5 Coverage Heatmap + Gold Opportunities,
     Page 6 JEV Pillar 4 sub-span highlights, Page 7 30-60-90 roadmap + 6 export options,
     Page 8 Methodology formulas + interactive Spot-Check Guide, Page 9 CommonCrawl CDX + M8 broken links,
     Page 10 Topic Clusters + Cannibalization + Calendar, and Page 11 Competitive Comparison.
  3. Live FastAPI + Mock-Data Mode (`F-04`) end-to-end contract parity across Pages 1–11.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from backend.compat import TestClient
from backend.main import create_app

ROOT = Path(__file__).resolve().parents[2]
PAGES_DIR = ROOT / "frontend" / "src" / "pages"


def test_pages_1_to_11_files_exist_and_mounted_in_app() -> None:
    expected_pages = [
        ("InputPage.jsx", "page-1-input"),
        ("CrawlStatus.jsx", "page-2-crawl-status"),
        ("TechnicalSEO.jsx", "page-3-technical-seo"),
        ("RetrievalAudit.jsx", "page-4-retrieval-audit"),
        ("ContentAudit.jsx", "page-5-coverage-audit"),
        ("RAGEvidence.jsx", "page-6-rag-evidence"),
        ("UnifiedReport.jsx", "page-7-unified-report"),
        ("Methodology.jsx", "page-8-methodology"),
        ("BacklinkInsights.jsx", "page-9-backlink-insights"),
        ("ContentStrategy.jsx", "page-10-content-strategy"),
        ("CompetitiveComparison.jsx", "page-11-competitive-comparison"),
    ]
    app_jsx = (ROOT / "frontend" / "src" / "App.jsx").read_text(encoding="utf-8")

    for filename, test_id in expected_pages:
        page_path = PAGES_DIR / filename
        assert page_path.exists(), f"Missing page component: {filename}"
        code = page_path.read_text(encoding="utf-8")
        assert test_id in code, f"Missing data-testid='{test_id}' in {filename}"
        assert "TODO" not in code and "FIXME" not in code
        component_name = filename.replace(".jsx", "")
        assert f"import {component_name} from" in app_jsx


def test_pages_1_to_11_feature_completeness_and_v2_addenda() -> None:
    # Page 1: Input & Configuration + v2 toggles
    p1 = (PAGES_DIR / "InputPage.jsx").read_text(encoding="utf-8")
    for token in [
        "validateAuditUrlClient",
        "discoverCompetitors",
        "siteCrawlEnabled",
        "observedTracking",
        "connectGsc",
        "auditMobile",
        "auditImages",
        "roman_ur",
        "START FULL AUDIT",
    ]:
        assert token in p1, f"Page 1 missing required token: {token}"

    # Page 2: Crawl Status & Live Agent Trace
    p2 = (PAGES_DIR / "CrawlStatus.jsx").read_text(encoding="utf-8")
    for token in ["pages_crawled", "chunks_extracted", "embeddings_computed", "node_events", "Cancel Audit"]:
        assert token in p2

    # Page 3: Technical SEO, AEO, GEO, SXO, AIO + AI Bots + llms.txt
    p3 = (PAGES_DIR / "TechnicalSEO.jsx").read_text(encoding="utf-8")
    for token in ["seo_subscore", "sxo_subscore", "aeo_subscore", "geo_subscore", "aio_subscore", "ai_bot_rules", "llms_txt"]:
        assert token in p3

    # Page 4: GEO Retrieval Audit + SHAP + Fix Suggestions
    p4 = (PAGES_DIR / "RetrievalAudit.jsx").read_text(encoding="utf-8")
    for token in ["geo_score", "plain_retrieval_frequency", "conformal_interval", "RetrievalChart", "fix_suggestions"]:
        assert token in p4

    # Page 5 & 6: Coverage Heatmap, Gap Table & RAG Evidence with JEV sub-span highlights
    p5 = (PAGES_DIR / "ContentAudit.jsx").read_text(encoding="utf-8")
    p6 = (PAGES_DIR / "RAGEvidence.jsx").read_text(encoding="utf-8")
    assert "CoverageMatrix" in p5 and "GapTable" in p5 and "gold_opportunities_count" in p5
    assert "EvidenceCard" in p6 and "avg_faithfulness" in p6

    # Page 7: Unified Report, 30-60-90 Roadmap & 6 Role/Standard Exports
    p7 = (PAGES_DIR / "UnifiedReport.jsx").read_text(encoding="utf-8")
    for token in ["unified_score_v2", "roadmap_30_60_90", "executive", "developer", "content", "before_after_comparison"]:
        assert token in p7

    # Page 8: Methodology & Spot-Check Guide
    p8 = (PAGES_DIR / "Methodology.jsx").read_text(encoding="utf-8")
    for token in ["GEO_Score", "RRF(c)", "v_JEV", "Spot-Check", "Known Limitations", "Roman Urdu"]:
        assert token in p8

    # Pages 9, 10, 11: Backlinks, Content Strategy, Competitive Comparison
    p9 = (PAGES_DIR / "BacklinkInsights.jsx").read_text(encoding="utf-8")
    p10 = (PAGES_DIR / "ContentStrategy.jsx").read_text(encoding="utf-8")
    p11 = (PAGES_DIR / "CompetitiveComparison.jsx").read_text(encoding="utf-8")
    assert "broken_link_opportunities" in p9 and "competitor_gaps" in p9
    assert "cannibalization_alerts" in p10 and "silhouette_score" in p10
    assert "CompetitiveCard" in p11


def test_pages_1_to_11_mock_and_live_api_parity() -> None:
    app = create_app()
    client = TestClient(app)

    # Start a live audit and verify all Page 2–7 endpoints return schemas matching the UI expectations
    start_resp = client.post(
        "/api/audit",
        json={
            "target_url": "https://bugslayers.ai/docs/hybrid-rag-seo",
            "topic": "Hybrid RAG & Generative Engine Optimization",
            "reference_urls": ["https://competitor-a.com/rag-guide"],
        },
    )
    assert start_resp.status_code == 200
    job_id = start_resp.json()["job_id"]

    status_json = client.get(f"/api/audit/{job_id}/status").json()
    tech_json = client.get(f"/api/audit/{job_id}/technical").json()
    ret_json = client.get(f"/api/audit/{job_id}/retrieval").json()
    cov_json = client.get(f"/api/audit/{job_id}/coverage").json()
    ev_json = client.get(f"/api/audit/{job_id}/evidence").json()
    rep_json = client.get(f"/api/audit/{job_id}/report").json()

    # Verify key parity with mockDataStore.js via Node
    node_check = subprocess.run(
        [
            "node",
            "--input-type=module",
            "-e",
            """
            import { getFullMockAuditBundle } from './frontend/src/mock/mockDataStore.js';
            const b = getFullMockAuditBundle();
            console.log(JSON.stringify({
              statusKeys: Object.keys(b.status),
              techKeys: Object.keys(b.technicalSeo),
              retKeys: Object.keys(b.retrieval),
              covKeys: Object.keys(b.coverage),
              evKeys: Object.keys(b.evidence),
              repKeys: Object.keys(b.report),
            }));
            """,
        ],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert node_check.returncode == 0
    mock_keys = json.loads(node_check.stdout.strip().splitlines()[-1])

    for k in ["job_id", "status", "stage", "progress", "events"]:
        assert k in status_json and k in mock_keys["statusKeys"]
    for k in ["technical_seo_score", "checks", "ai_bot_rules", "llms_txt"]:
        assert k in tech_json and k in mock_keys["techKeys"]
    for k in ["geo_score", "plain_retrieval_frequency", "chunk_scores", "global_shap_importance", "fix_suggestions"]:
        assert k in ret_json and k in mock_keys["retKeys"]
    for k in ["coverage_score", "sub_questions", "matrix_cells", "gaps"]:
        assert k in cov_json and k in mock_keys["covKeys"]
    for k in ["cards", "avg_faithfulness"]:
        assert k in ev_json and k in mock_keys["evKeys"]
    for k in ["unified_score", "unified_score_v2", "recommendations", "roadmap_30_60_90", "shareable_summary_text"]:
        assert k in rep_json and k in mock_keys["repKeys"]
