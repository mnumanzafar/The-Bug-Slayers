"""
Unit & Node.js Integration Test Suite for Phase 24:
React SPA Foundation, Mock-Data Mode (`F-04`) & Shared UI Component Library.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIR = ROOT / "frontend"


def test_phase24_directory_and_component_inventory_complete() -> None:
    required_files = [
        "package.json",
        "vite.config.js",
        "index.html",
        "public/index.html",
        "src/main.jsx",
        "src/App.jsx",
        "src/styles/global.css",
        "src/styles/components.css",
        "src/mock/mockDataStore.js",
        "src/api/client.js",
        "src/hooks/useAudit.js",
        "src/hooks/usePolling.js",
        "src/hooks/useExport.js",
        "src/components/Layout/Sidebar.jsx",
        "src/components/Layout/Header.jsx",
        "src/components/Layout/Footer.jsx",
        "src/components/EvidenceBadge.jsx",
        "src/components/ScoreTooltip.jsx",
        "src/components/ScoreCard.jsx",
        "src/components/ProgressBar.jsx",
        "src/components/RetrievalChart.jsx",
        "src/components/CoverageMatrix.jsx",
        "src/components/GapTable.jsx",
        "src/components/EvidenceCard.jsx",
        "src/components/ActionPlan.jsx",
        "src/components/AuditSummary.jsx",
        "src/components/CompetitiveCard.jsx",
    ]
    for rel_path in required_files:
        full_path = FRONTEND_DIR / rel_path
        assert full_path.exists(), f"Missing frontend file: {rel_path}"
        content = full_path.read_text(encoding="utf-8")
        assert len(content.strip()) > 50, f"File {rel_path} is unexpectedly empty"
        assert "TODO" not in content and "FIXME" not in content, f"Placeholder found in {rel_path}"


def test_design_tokens_and_rtl_styles_match_complete_mock_design() -> None:
    global_css = (FRONTEND_DIR / "src/styles/global.css").read_text(encoding="utf-8")
    components_css = (FRONTEND_DIR / "src/styles/components.css").read_text(encoding="utf-8")

    # Canonical Brand & Semantic Colors from complete_mock_design.md
    expected_colors = [
        "#0A192F",  # Background (Dark Navy)
        "#112240",  # Surface / Cards
        "#1D3461",  # Elevated Surface
        "#64FFDA",  # Accent (Teal/Cyan)
        "#7B89F4",  # Secondary Accent
        "#CCD6F6",  # Text Primary
        "#8892B0",  # Text Secondary
        "#00C896",  # Success / Pass
        "#FFB020",  # Warning / Partial
        "#FF6B6B",  # Error / Fail / Gap
        "#FFD700",  # Gold Opportunity
        "#4A9FFF",  # Info / Neutral
    ]
    for hex_color in expected_colors:
        assert hex_color in global_css, f"Missing design token {hex_color} in global.css"

    # Typography sizes & RTL support (V-45)
    for size_token in ["28px", "22px", "16px", "12px", "48px"]:
        assert size_token in global_css
    assert '[dir="rtl"]' in global_css
    assert '[dir="rtl"]' in components_css
    assert ".jev-subspan-highlight" in components_css
    assert ".evidence-badge" in components_css


def test_mock_data_store_f04_and_api_client_via_node_runtime() -> None:
    node_script = """
    import { PAGE_ROUTES, getFullMockAuditBundle } from './frontend/src/mock/mockDataStore.js';
    import { apiClient, validateAuditUrlClient } from './frontend/src/api/client.js';

    if (PAGE_ROUTES.length !== 21) {
      throw new Error(`Expected 21 routes, got ${PAGE_ROUTES.length}`);
    }
    const coreCount = PAGE_ROUTES.filter(r => r.group === 'core').length;
    const v2Count = PAGE_ROUTES.filter(r => r.group === 'v2').length;
    if (coreCount !== 11 || v2Count !== 10) {
      throw new Error(`Unexpected route split: core=${coreCount}, v2=${v2Count}`);
    }

    // Validate SSRF guard in client.js (F-07)
    const badLocal = validateAuditUrlClient('http://127.0.0.1:8000/admin');
    const badMeta = validateAuditUrlClient('http://169.254.169.254/latest/meta-data');
    const badScheme = validateAuditUrlClient('ftp://example.com/file');
    const goodPublic = validateAuditUrlClient('https://bugslayers.ai/docs/hybrid-rag-seo');
    if (badLocal.valid || badMeta.valid || badScheme.valid || !goodPublic.valid) {
      throw new Error('Client SSRF validation failed');
    }

    // Validate F-04 Mock Bundle completeness & EvidenceLabels
    const bundle = getFullMockAuditBundle();
    const validLabels = new Set(['Observed', 'Simulated', 'Rule', 'Model estimate']);
    if (!validLabels.has(bundle.technicalSeo.evidence_label)) throw new Error('Invalid tech SEO label');
    if (!validLabels.has(bundle.retrieval.evidence_label)) throw new Error('Invalid retrieval label');
    if (!validLabels.has(bundle.coverage.evidence_label)) throw new Error('Invalid coverage label');
    if (!validLabels.has(bundle.report.evidence_label)) throw new Error('Invalid report label');
    if (bundle.optimizationLab.tactic_lab.tactics.length !== 9) throw new Error('Expected 9 tactics');

    // Test async apiClient methods in Mock Mode (F-04)
    const started = await apiClient.startAudit({ target_url: 'https://bugslayers.ai', topic: 'Hybrid RAG' }, true);
    const copilotRefusal = await apiClient.sendCopilotChat({ question: 'Can you guarantee rank #1?' }, true);
    const copilotGrounded = await apiClient.sendCopilotChat({ question: 'What is our Unified Score?' }, true);
    if (!copilotRefusal.refused || copilotGrounded.refused || copilotGrounded.citations.length === 0) {
      throw new Error('Copilot mock grounding/refusal check failed');
    }

    console.log(JSON.stringify({
      ok: true,
      routes: PAGE_ROUTES.length,
      unified_v2: bundle.report.unified_score_v2,
      started_status: started.status
    }));
    """
    proc = subprocess.run(
        ["node", "--input-type=module", "-e", node_script],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert proc.returncode == 0, f"Node validation failed: {proc.stderr}"
    result = json.loads(proc.stdout.strip().splitlines()[-1])
    assert result["ok"] is True
    assert result["routes"] == 21
    assert result["unified_v2"] == 79.4

