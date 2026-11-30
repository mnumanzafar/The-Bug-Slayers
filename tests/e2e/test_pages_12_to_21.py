"""
Phase 26 E2E Tests: React SPA Pages 12–21 (v2 Intelligence Pages — Mock + Live `B-12`).
Verifies:
1. All 10 v2 Page components (`Pages 12–21`) exist, contain zero placeholders, and expose all
   required interactive elements, tabs, and `EvidenceBadge` provenance indicators.
2. `frontend/src/App.jsx` mounts all 21 page components (`1..21`) with zero placeholder views.
3. End-to-end Mock `F-04` bundle (`mockDataStore.js`) and Live FastAPI v2 endpoints (`/api/*`)
   satisfy every data contract required by Pages 12–21.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from backend.compat import TestClient

from backend.main import create_app

ROOT_DIR = Path(__file__).resolve().parents[2]
FRONTEND_SRC = ROOT_DIR / "frontend" / "src"
PAGES_DIR = FRONTEND_SRC / "pages"

V2_PAGES_SPEC = {
    12: ("CompetitorDiscovery.jsx", "page-12-competitor-discovery", ["discovered-competitors-table", "confirmed-competitors-table", "rediscover-competitors-btn"]),
    13: ("SiteHealthAndCrawlerView.jsx", "page-13-site-health", ["site-health-panel-scorecard", "site-health-panel-crawler", "export-site-issues-btn"]),
    14: ("AIVisibilityTracker.jsx", "page-14-ai-visibility", ["som-brand-table", "provider-breakdown-table", "simulated-mini-answer-card", "citation-gaps-table"]),
    15: ("BrandTruth.jsx", "page-15-brand-truth", ["brand-truth-claims-table", "brand-truth-verdict-filter"]),
    16: ("ContentAuthenticity.jsx", "page-16-content-authenticity", ["authenticity-epistemic-disclaimer", "authenticity-panel-signals", "authenticity-panel-infogain"]),
    17: ("OptimizationLab.jsx", "page-17-optimization-lab", ["opt-lab-panel-playground", "opt-lab-panel-tactics", "opt-lab-panel-fixpack", "opt-lab-panel-diff"]),
    18: ("ExperienceAndImages.jsx", "page-18-experience-images", ["mobile-viewport-card", "cwv-metrics-card", "image-intelligence-table"]),
    19: ("MonitoringAndGSC.jsx", "page-19-monitoring-gsc", ["drift-alert-banner", "monitoring-panel-trends", "monitoring-panel-alerts", "monitoring-panel-gsc", "monitoring-panel-integrations"]),
    20: ("SEOCopilot.jsx", "page-20-seo-copilot", ["copilot-chat-log", "copilot-chat-form", "copilot-quick-refusal-btn"]),
    21: ("ValidationAndBenchmarks.jsx", "page-21-validation-benchmarks", ["ml-model-comparison-table", "defect-benchmark-table", "ablation-grid-table", "urdu-benchmark-table"]),
}


def test_v2_pages_12_to_21_exist_and_have_complete_elements() -> None:
    """Verify all 10 v2 Page files exist, contain required testids, and have zero TODO/FIXME."""
    for page_num, (filename, root_testid, required_testids) in V2_PAGES_SPEC.items():
        page_path = PAGES_DIR / filename
        assert page_path.exists(), f"Missing Page {page_num} component: {page_path}"
        content = page_path.read_text(encoding="utf-8")
        assert root_testid in content, f"{filename} missing root data-testid={root_testid}"
        for tid in required_testids:
            assert tid in content, f"{filename} missing required element data-testid={tid}"
        assert "TODO" not in content and "FIXME" not in content, f"{filename} contains placeholder"

    # Verify App.jsx mounts all 21 pages with zero placeholder route views
    app_jsx = (FRONTEND_SRC / "App.jsx").read_text(encoding="utf-8")
    assert "V2PlaceholderRouteView" not in app_jsx
    for page_num, (filename, _, _) in V2_PAGES_SPEC.items():
        component_name = filename.replace(".jsx", "")
        assert component_name in app_jsx, f"App.jsx does not mount {component_name} (Page {page_num})"


def test_node_mock_store_and_v2_pages_contract_alignment() -> None:
    """Execute Node.js verification of mockDataStore.js keys for Pages 12–21."""
    node_script = """
    import { getFullMockAuditBundle, PAGE_ROUTES } from './frontend/src/mock/mockDataStore.js';
    import { apiClient } from './frontend/src/api/client.js';

    const bundle = getFullMockAuditBundle();
    if (PAGE_ROUTES.length !== 21) throw new Error('Expected 21 routes');

    // Page 12: Competitor Discovery
    if (!bundle.competitors.candidates || bundle.competitors.candidates.length < 3) {
      throw new Error('Page 12 candidates missing');
    }
    // Page 13: Site Health & Render Parity
    if (bundle.siteHealth.site_health_score < 0 || !bundle.siteHealth.render_parity.verdict) {
      throw new Error('Page 13 siteHealth or render_parity missing');
    }
    // Page 14: AI Visibility Tracker
    if (!bundle.visibility.brand_metrics.length || !bundle.visibility.mini_answer.citations.length) {
      throw new Error('Page 14 visibility metrics missing');
    }
    // Page 15: Brand Truth
    if (bundle.brandTruth.brand_truth_score !== 88.0 || !bundle.brandTruth.claims.length) {
      throw new Error('Page 15 brandTruth missing');
    }
    // Page 16: Content Authenticity v2
    if (!bundle.authenticityV2.disclaimer || !bundle.authenticityV2.subgroup_fpr_note) {
      throw new Error('Page 16 disclaimer or subgroup_fpr_note missing');
    }
    // Page 17: Optimization Lab
    if (!bundle.optimizationLab.tactic_lab.tactics || bundle.optimizationLab.tactic_lab.tactics.length !== 9) {
      throw new Error('Page 17 must have 9 GEO tactics');
    }
    if (!bundle.optimizationLab.fix_pack.artifacts || bundle.optimizationLab.fix_pack.artifacts.length !== 5) {
      throw new Error('Page 17 must have 5 validated Fix Pack artifacts');
    }
    // Page 18: Experience & Images
    if (bundle.experience.mobile.viewport_width !== 390 || !bundle.experience.images.length) {
      throw new Error('Page 18 mobile/images missing');
    }
    // Page 19: Monitoring & GSC
    if (!bundle.monitoringGsc.alerts.length || !bundle.monitoringGsc.gsc.quick_wins.length) {
      throw new Error('Page 19 alerts/gsc missing');
    }
    // Page 20: Grounded SEO Copilot refusal check
    const refusalRes = await apiClient.sendCopilotChat({ question: 'Can you guarantee rank #1?' }, true);
    if (!refusalRes.refused) {
      throw new Error('Page 20 Copilot must refuse guaranteed ranking questions');
    }
    // Page 21: Validation & Benchmarks
    if (bundle.validationBenchmarks.simulator_vs_reality.spearman_rho !== 0.52) {
      throw new Error('Page 21 Spearman rho mismatch');
    }
    if (bundle.validationBenchmarks.defect_benchmark.total_fixtures !== 312) {
      throw new Error('Page 21 312-fixture benchmark mismatch');
    }
    console.log('PAGES_12_TO_21_CONTRACT_OK');
    """
    proc = subprocess.run(
        ["node", "--input-type=module", "-e", node_script],
        cwd=str(ROOT_DIR),
        capture_output=True,
        text=True,
        check=True,
    )
    assert "PAGES_12_TO_21_CONTRACT_OK" in proc.stdout


def test_live_fastapi_v2_endpoints_for_pages_12_to_21() -> None:
    """Verify Live FastAPI v2 endpoints backing Pages 12–21 return valid JSON payloads."""
    app = create_app()
    client = TestClient(app)

    # Start an audit first to obtain a valid live job_id
    create_resp = client.post(
        "/api/audit",
        json={
            "target_url": "https://example.com/hybrid-rag-seo",
            "topic": "Hybrid RAG & Generative Engine Optimization",
            "reference_urls": ["https://competitor-a.com/rag-guide"],
        },
    )
    assert create_resp.status_code == 200
    job_id = create_resp.json()["job_id"]

    # Page 12: Competitor Discovery & Confirmation
    disc_resp = client.post(
        "/api/competitors/discover",
        json={
            "job_id": job_id,
            "target_url": "https://example.com/hybrid-rag-seo",
            "topic": "Hybrid RAG & Generative Engine Optimization",
        },
    )
    assert disc_resp.status_code == 200
    assert "candidates" in disc_resp.json()

    # Page 14: AI Visibility Tracker
    vis_resp = client.post(
        "/api/visibility/run",
        json={
            "job_id": job_id,
            "topic": "Hybrid RAG & Generative Engine Optimization",
            "target_brand": "ExampleBrand",
            "competitor_brands": ["CompetitorA"],
            "repeats_per_prompt": 3,
        },
    )
    assert vis_resp.status_code == 200
    assert "brand_metrics" in vis_resp.json()

    # Page 15: Brand Truth
    bt_resp = client.get(f"/api/brandtruth/{job_id}")
    assert bt_resp.status_code == 200
    assert "brand_truth_score" in bt_resp.json()

    # Page 16: Content Authenticity v2
    auth_resp = client.get(f"/api/authenticity/{job_id}")
    assert auth_resp.status_code == 200
    assert "ai_likeness_band" in auth_resp.json()

    # Page 17: Optimization Lab (Playground, Tactic Lab, Fix Pack)
    play_resp = client.post(
        "/api/lab/playground",
        json={
            "job_id": job_id,
            "original_text": "Deployment requires planning.",
            "edited_text": "Hybrid RAG deployment uses 90 MB RAM with ONNX INT8 quantization and 18 ms CPU latency.",
            "heading": "Deployment Considerations",
            "topic": "Hybrid RAG & Generative Engine Optimization",
        },
    )
    assert play_resp.status_code == 200
    assert "after_retrieval_freq" in play_resp.json()

    tactics_resp = client.post(
        "/api/lab/tactics",
        json={
            "original_text": "Hybrid RAG combines lexical and dense vectors.",
            "topic": "Hybrid RAG & Generative Engine Optimization",
        },
    )
    assert tactics_resp.status_code == 200
    assert "tactics" in tactics_resp.json()

    fix_resp = client.post("/api/fixpack", json={"job_id": job_id})
    assert fix_resp.status_code == 200
    assert "artifacts" in fix_resp.json()

    # Page 20: Grounded SEO Copilot
    chat_resp = client.post(
        "/api/copilot/chat",
        json={
            "job_id": job_id,
            "question": "What is my technical SEO score?",
        },
    )
    assert chat_resp.status_code == 200
    assert "answer" in chat_resp.json()

    # Page 21: Validation & Benchmarks
    val_resp = client.get("/api/validation/summary")
    assert val_resp.status_code == 200
    assert "spearman_rho" in val_resp.json()
