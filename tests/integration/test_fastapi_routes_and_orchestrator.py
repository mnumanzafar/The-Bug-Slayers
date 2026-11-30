"""
Integration Tests for Phase 23: FastAPI Service Layer & Agentic Audit Orchestrator
(`backend/main.py`, `backend/api/`, `backend/services/`, `backend/middleware/`).
"""
from __future__ import annotations

from uuid import uuid4

from backend.compat import TestClient
from backend.main import app, create_app


client = TestClient(app)


def test_health_and_readiness_routes() -> None:
    resp_health = client.get("/api/health")
    assert resp_health.status_code == 200
    data_h = resp_health.json()
    assert data_h["status"] == "ok"
    assert data_h["version"] == "2.1.0"
    assert "x-process-time-ms" in {k.lower() for k in resp_health.headers.keys()}

    resp_ready = client.get("/api/ready")
    assert resp_ready.status_code == 200
    data_r = resp_ready.json()
    assert data_r["status"] == "ready"
    assert data_r["subsystems"]["embedder"] == "ready"


def test_crawl_and_idempotent_cache_routes() -> None:
    resp = client.post(
        "/api/crawl",
        json={
            "url": "https://docs.example.com/rag-architecture",
            "topic": "Hybrid RAG Architecture",
            "is_target": True,
        },
    )
    assert resp.status_code == 200
    page = resp.json()
    assert page["url"] == "https://docs.example.com/rag-architecture"
    assert page["cached"] is False
    page_id = page["page_id"]

    # Retrieve by page_id
    resp_get = client.get(f"/api/crawl/{page_id}")
    assert resp_get.status_code == 200
    assert resp_get.json()["page_id"] == page_id

    # Second crawl of identical URL hits content-hash idempotent cache
    resp_cached = client.post(
        "/api/crawl",
        json={
            "url": "https://docs.example.com/rag-architecture",
            "topic": "Hybrid RAG Architecture",
            "is_target": True,
        },
    )
    assert resp_cached.status_code == 200
    assert resp_cached.json()["cached"] is True


def test_full_audit_orchestrator_results_sse_and_exports() -> None:
    audit_payload = {
        "target_url": "https://platform.example.com/geo-guide",
        "topic": "Generative Engine Optimization & Hybrid Retrieval",
        "reference_urls": [
            "https://comp1.example.com/geo-guide",
            "https://comp2.example.com/geo-benchmark",
        ],
        "config": {
            "simulation_runs": 5,
            "top_k": 5,
            "enable_jev": True,
            "discover_competitors": True,
            "site_crawl": True,
            "run_observed_visibility": False,
        },
    }
    resp = client.post("/api/audit", json=audit_payload)
    assert resp.status_code == 200
    audit_summary = resp.json()
    job_id = audit_summary["job_id"]
    assert audit_summary["status"].lower() == "completed"
    assert audit_summary["technical_seo_score"] is not None
    assert audit_summary["geo_retrieval_score"] is not None
    assert audit_summary["content_coverage_score"] is not None
    assert audit_summary["unified_score"] is not None
    assert audit_summary["unified_score_v2"] is not None

    # Status & OrchestratorNodeEvent trace
    st_resp = client.get(f"/api/audit/{job_id}/status")
    assert st_resp.status_code == 200
    st_data = st_resp.json()
    assert st_data["progress"] == 100.0
    events = st_data["events"]
    assert len(events) >= 6
    # Verify graceful skip of observed_visibility when no BYOK LLM key is configured
    obs_events = [e for e in events if e["node_name"] == "observed_visibility"]
    assert len(obs_events) == 1
    assert obs_events[0]["status"] == "skipped"
    assert obs_events[0]["skip_reason"] == "no LLM API key configured"

    # SSE stream endpoint
    sse_resp = client.get(f"/api/jobs/{job_id}/events")
    assert sse_resp.status_code == 200
    assert "event: node_event" in sse_resp.text
    assert "event: status_summary" in sse_resp.text

    # Module 1, 2, 3, 4, 6 result endpoints
    tech_r = client.get(f"/api/audit/{job_id}/technical")
    assert tech_r.status_code == 200
    assert tech_r.json()["technical_seo_score"] > 0

    ret_r = client.get(f"/api/audit/{job_id}/retrieval")
    assert ret_r.status_code == 200
    assert len(ret_r.json()["chunk_scores"]) > 0
    assert ret_r.json()["conformal_interval"] is not None

    cov_r = client.get(f"/api/audit/{job_id}/coverage")
    assert cov_r.status_code == 200
    assert len(cov_r.json()["sub_questions"]) >= 10
    assert len(cov_r.json()["matrix_cells"]) > 0

    ev_r = client.get(f"/api/audit/{job_id}/evidence")
    assert ev_r.status_code == 200
    assert "cards" in ev_r.json()

    rep_r = client.get(f"/api/audit/{job_id}/report")
    assert rep_r.status_code == 200
    rep_json = rep_r.json()
    assert rep_json["unified_score_v2"] > 0
    assert "ai_visibility_som" in rep_json["excluded_v2_components"]
    assert len(rep_json["recommendations"]) > 0

    # Export endpoints (PDF, JSON, CSV)
    pdf_r = client.get(f"/api/audit/{job_id}/export/pdf")
    assert pdf_r.status_code == 200
    assert pdf_r.content.startswith(b"%PDF-1.4")

    json_r = client.get(f"/api/audit/{job_id}/export/json")
    assert json_r.status_code == 200
    assert "unified_score_v2" in json_r.text

    csv_r = client.get(f"/api/audit/{job_id}/export/csv")
    assert csv_r.status_code == 200
    assert "priority_score" in csv_r.text

    # Cancel endpoint
    cancel_r = client.post(f"/api/audit/{job_id}/cancel")
    assert cancel_r.status_code == 200
    assert cancel_r.json()["cancelled"] is True


def test_v2_competitors_sitecrawl_render_diff_and_entities() -> None:
    # Competitor Discovery & Promote
    disc_r = client.post(
        "/api/competitors/discover",
        json={
            "target_url": "https://target.example.com/guide",
            "topic": "Enterprise Vector Search",
            "user_supplied_urls": ["https://rival.example.com/vector-search"],
        },
    )
    assert disc_r.status_code == 200
    disc_data = disc_r.json()
    job_id = disc_data["job_id"]
    assert len(disc_data["candidates"]) >= 1
    assert len(disc_data["user_confirmations"]) == 1
    cand_id = disc_data["candidates"][0]["candidate_id"]

    get_comp = client.get(f"/api/competitors/{job_id}")
    assert get_comp.status_code == 200

    prom_r = client.post(f"/api/competitors/{cand_id}/promote")
    assert prom_r.status_code == 200
    assert prom_r.json()["promoted_to_reference"] is True

    # Site Crawl & Graph
    sc_r = client.post(
        "/api/sitecrawl",
        json={
            "root_url": "https://site.example.com/",
            "max_pages": 10,
            "additional_urls": ["https://site.example.com/docs"],
        },
    )
    assert sc_r.status_code == 200
    sc_data = sc_r.json()
    crawl_id = sc_data["crawl_id"]
    assert len(sc_data["checks"]) == 20

    sc_get = client.get(f"/api/sitecrawl/{crawl_id}")
    assert sc_get.status_code == 200

    graph_get = client.get(f"/api/sitecrawl/{crawl_id}/graph")
    assert graph_get.status_code == 200
    assert len(graph_get.json()["pages"]) == 2

    # Authenticity v2 & Entity Graph
    auth_r = client.post(
        "/api/authenticity/run",
        json={
            "target_url": "https://site.example.com/docs",
            "topic": "Vector Search Optimization",
            "language": "en",
        },
    )
    assert auth_r.status_code == 200
    auth_job_id = auth_r.json()["job_id"]
    page_id = auth_r.json()["page_id"]

    ent_r = client.get(f"/api/entities/{auth_job_id}")
    assert ent_r.status_code == 200
    assert "entity_nodes" in ent_r.json()

    # Render Diff & Snapshot Diff
    rd_r = client.get(f"/api/pages/{page_id}/render-diff")
    assert rd_r.status_code == 200
    assert rd_r.json()["content_parity"] == 1.0

    diff_r = client.get(f"/api/pages/{page_id}/diff")
    assert diff_r.status_code == 200
    assert "chunk_diffs" in diff_r.json()


def test_v2_visibility_brandtruth_lab_experience_local_monitors_mcp_gsc_copilot() -> None:
    # Prompts & Visibility
    pr_r = client.post(
        "/api/prompts/generate",
        json={"topic": "Hybrid Search RRF", "entities": ["BM25", "ChromaDB"], "language": "en"},
    )
    assert pr_r.status_code == 200
    assert len(pr_r.json()["prompts"]) >= 50

    vis_r = client.post(
        "/api/visibility/run",
        json={
            "topic": "Hybrid Search RRF",
            "target_brand": "BugSlayers",
            "target_url": "https://bugslayers.example.com",
            "providers": ["openai", "gemini"],
            "repeats_per_prompt": 2,
        },
    )
    assert vis_r.status_code == 200
    run_id = vis_r.json()["run_id"]
    assert len(vis_r.json()["brand_metrics"]) >= 2

    vis_get = client.get(f"/api/visibility/{run_id}")
    assert vis_get.status_code == 200

    ans_r = client.post(
        "/api/answer/synthesize",
        json={
            "prompt_text": "What is Hybrid Search RRF?",
            "target_url": "https://bugslayers.example.com/guide",
            "topic": "Hybrid Search RRF",
        },
    )
    assert ans_r.status_code == 200
    assert ans_r.json()["evidence_label"] == "Simulated"

    # Brand Truth
    bt_r = client.post(
        "/api/brandtruth/run",
        json={
            "brand_name": "BugSlayers",
            "target_url": "https://bugslayers.example.com/guide",
            "topic": "Hybrid Search RRF",
        },
    )
    assert bt_r.status_code == 200
    bt_job_id = bt_r.json()["job_id"]
    assert client.get(f"/api/brandtruth/{bt_job_id}").status_code == 200

    # Optimization Lab: Playground, Tactic Lab, Fix Pack
    pg_r = client.post(
        "/api/lab/playground",
        json={
            "original_text": "Hybrid search combines lexical and dense retrieval.",
            "edited_text": "Hybrid search is an information retrieval architecture that combines BM25 lexical matching and dense vector embeddings via Reciprocal Rank Fusion (k=60) to improve top-5 recall by 42%.",
            "heading": "What is Hybrid Search?",
            "topic": "Hybrid Search RRF",
        },
    )
    assert pg_r.status_code == 200
    assert "shap_deltas" in pg_r.json()

    tac_r = client.post(
        "/api/lab/tactics",
        json={
            "original_text": "Many teams use hybrid search because it shows substantial improvements in accuracy.",
            "topic": "Hybrid Search RRF",
        },
    )
    assert tac_r.status_code == 200
    assert len(tac_r.json()["tactics"]) == 9

    fp_r = client.post(
        "/api/fixpack",
        json={
            "page_url": "https://bugslayers.example.com/guide",
            "page_title": "Hybrid Search Guide",
            "page_description": "Complete guide to Hybrid Search RRF.",
            "topic": "Hybrid Search RRF",
        },
    )
    assert fp_r.status_code == 200
    assert fp_r.json()["all_validated"] is True

    # Experience & Local SEO
    exp_r = client.post("/api/experience/run", json={"url": "https://bugslayers.example.com/guide"})
    assert exp_r.status_code == 200
    assert exp_r.json()["mobile"]["viewport_meta_present"] is True

    loc_r = client.post("/api/local/run", json={"city_name": "Lahore", "page_title": "Best SEO Agency in Lahore"})
    assert loc_r.status_code == 200
    assert loc_r.json()["city_keywords_in_title_h1"] is True

    # Monitors, Alerts, Tickets, Notifications, MCP
    mon_r = client.post(
        "/api/monitors",
        json={
            "target_url": "https://bugslayers.example.com/guide",
            "topic": "Hybrid Search RRF",
            "initial_values": [85.0, 84.8, 85.2, 84.9, 65.0],
        },
    )
    assert mon_r.status_code == 200
    mon_id = mon_r.json()["monitor_id"]
    assert client.get("/api/monitors").status_code == 200
    assert client.get(f"/api/monitors/{mon_id}/series").status_code == 200
    assert len(client.get("/api/alerts").json()) >= 1

    tk_r = client.post(
        "/api/integrations/tickets",
        json={
            "issues": [
                {"title": "Missing FAQ Schema", "problem_statement": "No FAQPage JSON-LD found."},
                {"title": "Missing FAQ Schema", "problem_statement": "No FAQPage JSON-LD found."},
            ]
        },
    )
    assert tk_r.status_code == 200
    assert len(tk_r.json()) == 1

    not_r = client.post("/api/integrations/notify", json={"channel": "slack", "message": "Drift alert triggered."})
    assert not_r.status_code == 200

    mcp_ok = client.post(
        "/api/mcp/call",
        json={
            "tool_name": "audit_url",
            "arguments": {"target_url": "https://example.com", "topic": "SEO"},
            "token": "local-dev-mcp-token",
        },
    )
    assert mcp_ok.status_code == 200
    assert mcp_ok.json()["tool"] == "audit_url"

    mcp_bad = client.post(
        "/api/mcp/call",
        json={
            "tool_name": "audit_url",
            "arguments": {"target_url": "https://example.com", "topic": "SEO"},
            "token": "wrong-token",
        },
    )
    assert mcp_bad.status_code == 403

    # GSC & SEO Copilot
    gsc_r = client.post("/api/gsc/connect", json={"property_url": "https://example.com"})
    assert gsc_r.status_code == 200
    assert len(gsc_r.json()["quick_wins"]) >= 1
    assert client.get("/api/gsc/quickwins").status_code == 200

    cop_ok = client.post(
        "/api/copilot/chat",
        json={
            "job_id": str(uuid4()),
            "question": "What are the Core Web Vitals thresholds for LCP and CLS?",
        },
    )
    assert cop_ok.status_code == 200
    assert cop_ok.json()["refused_for_lack_of_evidence"] is False
    assert len(cop_ok.json()["citations"]) >= 1

    cop_refuse = client.post(
        "/api/copilot/chat",
        json={
            "job_id": str(uuid4()),
            "question": "What was the stock price of Mars Colony Corp in 2099?",
        },
    )
    assert cop_refuse.status_code == 200
    assert cop_refuse.json()["refused_for_lack_of_evidence"] is True
    assert cop_refuse.json()["answer"] == "I don't have evidence for that"


def test_evaluation_validation_and_rate_limiter() -> None:
    exp_r = client.post(
        "/api/evaluation/run",
        json={"experiment_type": "exp1_bm25_vs_dense_vs_hybrid"},
    )
    assert exp_r.status_code == 200
    exp_id = exp_r.json()["experiment_id"]
    assert client.get(f"/api/evaluation/{exp_id}").status_code == 200

    val_r = client.get("/api/validation/report")
    assert val_r.status_code == 200
    assert val_r.json()["ground_truth_pairs_count"] >= 2000
    assert val_r.json()["defect_fixtures_count"] >= 300

    # Rate limiter test with tight window
    limited_app = create_app(max_requests_per_window=2, window_seconds=60)
    limited_client = TestClient(limited_app)
    assert limited_client.get("/api/health").status_code == 200
    assert limited_client.get("/api/health").status_code == 200
    r3 = limited_client.get("/api/health")
    assert r3.status_code == 429

