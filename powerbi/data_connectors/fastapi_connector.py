"""
Power BI Data Connector & Report Exporter (`powerbi/data_connectors/fastapi_connector.py`)
Feature IDs: `V-71`, `B-12`, `V-07`

Connects Power BI Desktop (via Python Script data source or exported CSV/JSON files)
to the FastAPI Service Layer (`/api/*`) or Core Engines, producing normalized relational
tables, DAX measure definitions, and Power Query M scripts for the 4 canonical reports
plus v2 Intelligence views:
  1. `SEO_Audit_Dashboard.pbix` (Executive Overview, Unified Score v1/v2, Site Health)
  2. `Coverage_Heatmap.pbix` (Sub-Question × Domain Coverage Matrix & Gap Taxonomy)
  3. `Retrieval_Analysis.pbix` (Stochastic RRF Simulation, 28 Features, JEV & SHAP)
  4. `Competitive_Comparison.pbix` (Competitor Benchmark, Share of Model SoM & Visibility Trend)
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from backend.compat import TestClient
from backend.main import create_app

POWERBI_ROOT = Path(__file__).resolve().parents[1]

REPORT_SPECS: Dict[str, Dict[str, Any]] = {
    "SEO_Audit_Dashboard": {
        "pbix_filename": "SEO_Audit_Dashboard.pbix",
        "title": "Executive Overview, Unified Score v2 & Site Health",
        "tables": ["audit_overview", "technical_checks", "site_health_summary", "recommendations_roadmap"],
        "dax_measures": {
            "UnifiedScoreV2": "AVERAGE(audit_overview[unified_score_v2])",
            "ConformalLower90": "AVERAGE(audit_overview[conformal_lower])",
            "ConformalUpper90": "AVERAGE(audit_overview[conformal_upper])",
            "TechnicalPassRate": "DIVIDE(COUNTROWS(FILTER(technical_checks, technical_checks[passed] = TRUE())), COUNTROWS(technical_checks), 0)",
        },
    },
    "Coverage_Heatmap": {
        "pbix_filename": "Coverage_Heatmap.pbix",
        "title": "Topic Decomposition Coverage Matrix & Gap Taxonomy (Types A/B/C/D + Gold)",
        "tables": ["coverage_matrix", "content_gaps", "sub_questions"],
        "dax_measures": {
            "CoverageScore": "AVERAGE(audit_overview[content_coverage_score])",
            "GoldOpportunitiesCount": "CALCULATE(COUNTROWS(content_gaps), content_gaps[gap_type] = \"gold\")",
            "AvgTargetSimilarity": "AVERAGE(coverage_matrix[similarity_score])",
        },
    },
    "Retrieval_Analysis": {
        "pbix_filename": "Retrieval_Analysis.pbix",
        "title": "Stochastic Hybrid RRF Retrieval, JEV 4-Pillar & SHAP Feature Attribution",
        "tables": ["retrieval_chunks", "shap_importance", "ablation_benchmarks"],
        "dax_measures": {
            "GEOScore": "AVERAGE(audit_overview[geo_retrieval_score])",
            "PlainRetrievalFrequency": "AVERAGE(retrieval_chunks[retrieval_frequency])",
            "MeanBLUFScore": "AVERAGE(retrieval_chunks[bluf_score])",
        },
    },
    "Competitive_Comparison": {
        "pbix_filename": "Competitive_Comparison.pbix",
        "title": "Competitor Discovery, Share of Model (SoM) & Visibility Trends",
        "tables": ["competitor_candidates", "ai_visibility_som", "monitoring_series"],
        "dax_measures": {
            "TargetShareOfModel": "CALCULATE(AVERAGE(ai_visibility_som[share_of_model]), ai_visibility_som[is_target] = TRUE())",
            "CitationShare": "CALCULATE(AVERAGE(ai_visibility_som[citation_share]), ai_visibility_som[is_target] = TRUE())",
            "TopCompetitorCompScore": "MAX(competitor_candidates[comp_score])",
        },
    },
}


class FastAPIPowerBIConnector:
    """
    Extracts live or simulated audit telemetry from FastAPI and transforms it into
    flat tabular datasets (list of dicts, CSV files, and JSON bundles) consumable by
    Power BI Desktop.
    """

    def __init__(self, base_url: str = "http://127.0.0.1:8000") -> None:
        self.base_url = base_url.rstrip("/")

    def fetch_audit_tables(
        self,
        target_url: str = "https://bugslayers.ai/docs/hybrid-rag-seo",
        topic: str = "Hybrid RAG & Generative Engine Optimization",
        reference_urls: Optional[List[str]] = None,
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        Execute or retrieve an audit via the in-process FastAPI service layer and normalize
        all v1 & v2 outputs into flat relational tables for Power BI.
        """
        app = create_app()
        client = TestClient(app)

        refs = reference_urls or ["https://competitor-a.com/rag-guide"]
        start_resp = client.post(
            "/api/audit",
            json={
                "target_url": target_url,
                "topic": topic,
                "reference_urls": refs,
            },
        )
        job_id = start_resp.json()["job_id"]

        tech = client.get(f"/api/audit/{job_id}/technical").json()
        ret = client.get(f"/api/audit/{job_id}/retrieval").json()
        cov = client.get(f"/api/audit/{job_id}/coverage").json()
        rep = client.get(f"/api/audit/{job_id}/report").json()
        comp = client.post(
            "/api/competitors/discover",
            json={"job_id": job_id, "target_url": target_url, "topic": topic},
        ).json()
        vis = client.post(
            "/api/visibility/run",
            json={
                "job_id": job_id,
                "topic": topic,
                "target_brand": "BugSlayers",
                "competitor_brands": ["CompetitorA"],
                "repeats_per_prompt": 3,
            },
        ).json()
        mon = client.post(
            "/api/monitors",
            json={"target_url": target_url, "topic": topic},
        ).json()

        conformal = rep.get("conformal_interval") or {}
        audit_overview = [
            {
                "job_id": job_id,
                "target_url": target_url,
                "topic": topic,
                "technical_seo_score": rep.get("technical_seo_score", 85.0),
                "geo_retrieval_score": rep.get("geo_retrieval_score", 76.4),
                "content_coverage_score": rep.get("content_coverage_score", 74.8),
                "authenticity_score": rep.get("authenticity_score", 81.5),
                "unified_score": rep.get("unified_score", 75.6),
                "unified_score_v2": rep.get("unified_score_v2", 79.4),
                "conformal_lower": conformal.get("lower", 74.8),
                "conformal_upper": conformal.get("upper", 84.0),
                "evidence_label": rep.get("evidence_label", "Simulated"),
            }
        ]

        technical_checks = [
            {
                "job_id": job_id,
                "check_id": c.get("check_id", ""),
                "name": c.get("name", ""),
                "category": c.get("category", "seo"),
                "passed": bool(c.get("passed", True)),
                "score": float(c.get("score", 1.0)),
                "evidence_label": c.get("evidence_label", "Rule"),
            }
            for c in tech.get("checks", [])
        ]

        retrieval_chunks = [
            {
                "job_id": job_id,
                "chunk_id": cs.get("chunk_id", ""),
                "heading": cs.get("heading", ""),
                "retrieval_frequency": float(cs.get("retrieval_frequency", 0.0)),
                "avg_rank": float(cs.get("avg_rank", 1.0)),
                "bluf_score": float(cs.get("bluf_score", 0.0)),
                "direct_answer_score": float(cs.get("direct_answer_score", 0.0)),
                "ml_quality_score": float(cs.get("ml_quality_score") or 0.0),
            }
            for cs in ret.get("chunk_scores", [])
        ]

        raw_shap = ret.get("global_shap_importance") or []
        if isinstance(raw_shap, dict):
            shap_importance = [
                {"job_id": job_id, "feature_name": feat, "mean_abs_shap": float(val)}
                for feat, val in raw_shap.items()
            ]
        else:
            shap_importance = [
                {
                    "job_id": job_id,
                    "feature_name": item.get("feature_name", ""),
                    "mean_abs_shap": float(item.get("mean_abs_shap", item.get("shap_value", 0.0))),
                }
                for item in raw_shap
            ]

        coverage_matrix = [
            {
                "job_id": job_id,
                "question_id": cell.get("question_id", ""),
                "page_url": cell.get("page_url", ""),
                "similarity_score": float(cell.get("similarity_score", 0.0)),
                "coverage_level": cell.get("coverage_level", ""),
            }
            for cell in cov.get("matrix_cells", [])
        ]

        content_gaps = [
            {
                "job_id": job_id,
                "gap_id": g.get("gap_id", ""),
                "question_text": g.get("question_text", ""),
                "gap_type": g.get("gap_type", ""),
                "severity": float(g.get("severity", 0.0)),
                "target_similarity": float(g.get("target_similarity", 0.0)),
                "best_competitor_similarity": float(g.get("best_competitor_similarity", 0.0)),
            }
            for g in cov.get("gaps", [])
        ]

        recommendations_roadmap = [
            {
                "job_id": job_id,
                "recommendation_id": r.get("recommendation_id", ""),
                "title": r.get("title", ""),
                "priority": r.get("priority", "high"),
                "priority_score": float(r.get("priority_score", 1.0)),
                "roadmap_horizon": r.get("roadmap_horizon", "0_30_days"),
                "evidence_label": r.get("evidence_label", "Simulated"),
            }
            for r in rep.get("recommendations", [])
        ]

        competitor_candidates = [
            {
                "job_id": job_id,
                "domain": cand.get("domain", ""),
                "url": cand.get("url", ""),
                "competitor_class": cand.get("competitor_class", ""),
                "comp_score": float(cand.get("comp_score", 0.0)),
                "promoted_to_reference": bool(cand.get("promoted_to_reference", False)),
            }
            for cand in comp.get("candidates", [])
        ]

        ai_visibility_som = [
            {
                "job_id": job_id,
                "brand_or_domain": bm.get("brand_or_domain", ""),
                "is_target": bool(bm.get("is_target", False)),
                "share_of_model": float(bm.get("share_of_model", 0.0)),
                "som_wilson_ci_low": float(bm.get("som_wilson_ci_low", 0.0)),
                "som_wilson_ci_high": float(bm.get("som_wilson_ci_high", 0.0)),
                "citation_share": float(bm.get("citation_share", 0.0)),
                "position_weighted_visibility": float(bm.get("position_weighted_visibility", 0.0)),
            }
            for bm in vis.get("brand_metrics", [])
        ]

        monitoring_series = [
            {
                "monitor_id": mon.get("monitor_id", ""),
                "timestamp": pt.get("timestamp", ""),
                "metric_name": pt.get("metric_name", "unified_score_v2"),
                "value": float(pt.get("value", 0.0)),
            }
            for pt in mon.get("series", [])
        ]

        return {
            "audit_overview": audit_overview,
            "technical_checks": technical_checks,
            "retrieval_chunks": retrieval_chunks,
            "shap_importance": shap_importance,
            "coverage_matrix": coverage_matrix,
            "content_gaps": content_gaps,
            "recommendations_roadmap": recommendations_roadmap,
            "competitor_candidates": competitor_candidates,
            "ai_visibility_som": ai_visibility_som,
            "monitoring_series": monitoring_series,
        }

    def export_tables_to_directory(
        self,
        output_dir: Path,
        tables: Optional[Dict[str, List[Dict[str, Any]]]] = None,
    ) -> Dict[str, Path]:
        """Write CSV and JSON files for every Power BI table into `output_dir`."""
        output_dir.mkdir(parents=True, exist_ok=True)
        data = tables if tables is not None else self.fetch_audit_tables()
        written_files: Dict[str, Path] = {}

        # Write combined JSON bundle
        bundle_path = output_dir / "powerbi_audit_bundle.json"
        bundle_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        written_files["bundle_json"] = bundle_path

        # Write individual CSV tables
        for table_name, rows in data.items():
            csv_path = output_dir / f"{table_name}.csv"
            if rows:
                fieldnames = list(rows[0].keys())
                with csv_path.open("w", newline="", encoding="utf-8") as f:
                    writer = csv.DictWriter(f, fieldnames=fieldnames)
                    writer.writeheader()
                    writer.writerows(rows)
            else:
                csv_path.write_text("", encoding="utf-8")
            written_files[table_name] = csv_path

        return written_files

    @staticmethod
    def generate_power_query_m_script(api_base_url: str = "http://127.0.0.1:8000/api") -> str:
        """Return Power Query M script for connecting Power BI Desktop directly to FastAPI."""
        return (
            "let\n"
            f'    Source = Json.Document(Web.Contents("{api_base_url}/validation/summary")),\n'
            '    ToTable = Record.ToTable(Source)\n'
            "in\n"
            "    ToTable"
        )
