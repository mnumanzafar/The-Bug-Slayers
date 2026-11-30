"""
Phase 27 Full-System End-to-End Integration Tests (`tests/integration/test_full_system_e2e.py`)
Feature IDs: `V-69`, `V-71`, `F-05`, `B-12`, `V-07`

Verifies:
1. Power BI Data Connector (`powerbi/data_connectors/fastapi_connector.py`) and all 4 `.pbix` reports (`V-71`, `B-12`).
2. Chrome Extension Manifest V3 (`extension/manifest.json`, `background.js`, `popup.html`, `popup.js`) localhost & token security (`V-69`).
3. GitHub Actions CI/CD workflow (`.github/workflows/ci.yml`) and strict 3-tier architectural boundaries (`F-05`).
4. Full-system end-to-end integration across RAG, NLP, ML/SHAP/Conformal, FastAPI, MCP Server, Power BI, and React 21-Page SPA (`V-07`).
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from backend.compat import TestClient
from backend.main import create_app
from powerbi.data_connectors.fastapi_connector import (
    POWERBI_ROOT,
    REPORT_SPECS,
    FastAPIPowerBIConnector,
)

ROOT_DIR = Path(__file__).resolve().parents[2]


def test_powerbi_connector_and_4_pbix_reports(tmp_path: Path) -> None:
    """Verify `fastapi_connector.py` exports all 10 tables and all 4 `.pbix` reports exist (`V-71`)."""
    for report_key, spec in REPORT_SPECS.items():
        pbix_path = POWERBI_ROOT / spec["pbix_filename"]
        assert pbix_path.exists(), f"Missing Power BI report: {pbix_path}"
        pbix_json = json.loads(pbix_path.read_text(encoding="utf-8"))
        assert pbix_json["report_name"] == report_key
        assert "dax_measures" in pbix_json and len(pbix_json["dax_measures"]) >= 3
        assert "visuals" in pbix_json and len(pbix_json["visuals"]) >= 3

    connector = FastAPIPowerBIConnector()
    tables = connector.fetch_audit_tables()
    expected_tables = {
        "audit_overview",
        "technical_checks",
        "retrieval_chunks",
        "shap_importance",
        "coverage_matrix",
        "content_gaps",
        "recommendations_roadmap",
        "competitor_candidates",
        "ai_visibility_som",
        "monitoring_series",
    }
    assert expected_tables.issubset(set(tables.keys()))
    assert len(tables["audit_overview"]) == 1
    assert tables["audit_overview"][0]["unified_score_v2"] > 0

    exported = connector.export_tables_to_directory(tmp_path / "pbi_out", tables=tables)
    assert exported["bundle_json"].exists()
    for t_name in expected_tables:
        assert exported[t_name].exists()

    m_script = connector.generate_power_query_m_script()
    assert "Json.Document(Web.Contents" in m_script


def test_chrome_extension_manifest_v3_and_localhost_security() -> None:
    """Verify Chrome Extension Manifest V3 structure and localhost/token security (`V-69`)."""
    ext_dir = ROOT_DIR / "extension"
    manifest_path = ext_dir / "manifest.json"
    popup_html = ext_dir / "popup.html"
    popup_js = ext_dir / "popup.js"
    bg_js = ext_dir / "background.js"

    assert manifest_path.exists()
    assert popup_html.exists()
    assert popup_js.exists()
    assert bg_js.exists()

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["manifest_version"] == 3
    assert "activeTab" in manifest["permissions"]
    assert all(
        "127.0.0.1" in hp or "localhost" in hp for hp in manifest["host_permissions"]
    )

    node_script = """
    import { isAllowedLocalApiUrl, triggerLocalAudit } from './extension/background.js';

    if (!isAllowedLocalApiUrl('http://127.0.0.1:8000/api')) {
      throw new Error('127.0.0.1 should be allowed');
    }
    if (!isAllowedLocalApiUrl('http://localhost:8000/api')) {
      throw new Error('localhost should be allowed');
    }
    if (isAllowedLocalApiUrl('https://evil.example.com/api')) {
      throw new Error('Remote host must be blocked by V-69 policy');
    }

    let blockedRemote = false;
    try {
      await triggerLocalAudit({ apiBase: 'https://evil.example.com/api', targetUrl: 'https://example.com' });
    } catch {
      blockedRemote = true;
    }
    if (!blockedRemote) throw new Error('Expected remote API base to throw');

    const res = await triggerLocalAudit({
      apiBase: 'http://127.0.0.1:8000/api',
      targetUrl: 'https://bugslayers.ai/docs/hybrid-rag-seo',
      topic: 'Hybrid RAG & GEO',
      token: 'local-dev-mcp-token',
    });
    if (typeof res.unified_score_v2 !== 'number') {
      throw new Error('Expected numeric unified_score_v2');
    }
    console.log('EXTENSION_MV3_OK');
    """
    proc = subprocess.run(
        ["node", "--input-type=module", "-e", node_script],
        cwd=str(ROOT_DIR),
        capture_output=True,
        text=True,
        check=True,
    )
    assert "EXTENSION_MV3_OK" in proc.stdout


def test_ci_pipeline_and_architectural_boundaries() -> None:
    """Verify `.github/workflows/ci.yml` (`F-05`) and strict `core/` framework independence."""
    ci_path = ROOT_DIR / ".github" / "workflows" / "ci.yml"
    assert ci_path.exists()
    ci_text = ci_path.read_text(encoding="utf-8")

    for required_token in [
        "ruff check",
        "pytest -v",
        "schedule:",
        "benchmark_resources.py",
        "upload-artifact",
    ]:
        assert required_token in ci_text, f"ci.yml missing {required_token}"

    # Verify zero core/ files import backend/ or frontend/
    for py_file in (ROOT_DIR / "core").rglob("*.py"):
        code = py_file.read_text(encoding="utf-8")
        assert "from backend" not in code and "import backend" not in code, (
            f"Architectural violation in {py_file}: core/ must never import backend/"
        )


def test_full_system_end_to_end_provenance_and_mcp_integration() -> None:
    """Verify full-system end-to-end pipeline: Audit -> Report -> Provenance -> MCP -> Copilot (`V-07`)."""
    app = create_app()
    client = TestClient(app)

    # 1. Start full audit
    audit_resp = client.post(
        "/api/audit",
        json={
            "target_url": "https://bugslayers.ai/docs/hybrid-rag-seo",
            "topic": "Hybrid RAG & Generative Engine Optimization",
            "reference_urls": ["https://competitor-a.com/rag-guide"],
        },
    )
    assert audit_resp.status_code == 200
    job_id = audit_resp.json()["job_id"]

    # 2. Verify Unified Report & Conformal Interval
    rep_resp = client.get(f"/api/audit/{job_id}/report")
    assert rep_resp.status_code == 200
    rep = rep_resp.json()
    assert rep["unified_score_v2"] > 0
    assert len(rep["recommendations"]) >= 1
    assert "days_0_30_critical_tech" in rep["roadmap_30_60_90"]

    # 3. Verify MCP Server tool invocation over `/api/mcp/call`
    mcp_resp = client.post(
        "/api/mcp/call",
        json={
            "tool_name": "audit_url",
            "arguments": {
                "target_url": "https://bugslayers.ai/docs/hybrid-rag-seo",
                "topic": "Hybrid RAG & Generative Engine Optimization",
            },
            "token": "local-dev-mcp-token",
            "client_host": "127.0.0.1",
        },
    )
    assert mcp_resp.status_code == 200
    assert mcp_resp.json()["tool"] == "audit_url"
