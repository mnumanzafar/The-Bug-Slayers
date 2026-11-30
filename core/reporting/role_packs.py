"""
Module 6 & Module 21.4 (V-67): Role-Based Output Pack Generator.
Produces tailored deliverable packs from a `UnifiedReport` (and optional `EvidenceCollection`):
  1. Executive 1-Page Summary Pack (Markdown + 1-Page PDF bytes)
  2. Developer Technical Pack (JSON + Markdown with acceptance criteria)
  3. Content Writer Brief Pack (Markdown with BLUF, Gap Outlines, and E-E-A-T checklists)
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import List, Optional

from contracts.core_schemas import (
    EvidenceCollection,
    RecommendationItem,
    UnifiedReport,
)
from core.reporting.exporters import export_report_to_pdf_bytes


@dataclass
class RoleBasedExportPacks:
    """Container holding all 3 role-specific export packs (`V-67`)."""

    executive_summary_markdown: str
    executive_pdf_bytes: bytes
    developer_pack_json: str
    developer_markdown: str
    content_brief_markdown: str


def _filter_developer_items(items: List[RecommendationItem]) -> List[RecommendationItem]:
    dev_items = [
        r
        for r in items
        if any(
            k in r.source_module.upper() or k in r.title.upper()
            for k in ("M1", "M12", "M13", "TECH", "SCHEMA", "ROBOTS", "LLMS", "CANONICAL", "HTTPS")
        )
        or r.roadmap_bucket == "days_0_30"
    ]
    return dev_items if dev_items else items[:5]


def _filter_content_items(items: List[RecommendationItem]) -> List[RecommendationItem]:
    content_items = [
        r
        for r in items
        if any(
            k in r.source_module.upper() or k in r.title.upper()
            for k in ("M2", "M3", "M4", "M10", "COVERAGE", "GAP", "GOLD", "CHUNK", "E-E-A-T")
        )
        or r.gap_type is not None
    ]
    return content_items if content_items else items[:5]


def generate_role_based_packs(
    report: UnifiedReport,
    evidence_collection: Optional[EvidenceCollection] = None,
) -> RoleBasedExportPacks:
    """
    Generate the Executive 1-Page Summary, Developer Technical Pack, and Content Writer Brief (`V-67`).
    """
    ci_str = (
        f"±{report.conformal_interval.half_width:.1f} ({int(report.conformal_interval.coverage_target * 100)}% CI)"
        if report.conformal_interval is not None
        else "N/A"
    )
    headline_v2 = (
        f"{report.unified_score_v2:.1f}/100 ({ci_str})"
        if report.unified_score_v2 is not None
        else f"{report.unified_score:.1f}/100 ({ci_str})"
    )

    # 1. Executive 1-Page Summary Pack
    top_3 = report.recommendations[:3]
    exec_lines = [
        f"# Executive 1-Page Visibility Summary — {report.topic}",
        f"**Target URL:** {report.target_url}",
        f"**Unified Visibility Score (v2):** {headline_v2}",
        f"**Core Scores:** Technical SEO `{report.technical_seo_score:.1f}` | GEO Retrieval `{report.geo_retrieval_score:.1f}` | Content Coverage `{report.content_coverage_score:.1f}`",
        f"**Estimated Total Uplift:** `+{report.total_estimated_improvement:.1f} pts`",
        "",
        "## Top 3 Highest-ROI Strategic Priorities",
    ]
    for idx, r in enumerate(top_3, start=1):
        exec_lines.append(
            f"{idx}. **{r.title}** (`{r.priority.value}`, Effort `{r.estimated_effort}/5`, "
            f"Impact `+{r.estimated_impact:.1f}`, Evidence `{r.evidence_label.value}`) — {r.description}"
        )
    exec_lines.extend(
        [
            "",
            "## 30-60-90 Day Roadmap Snapshot",
            f"- **Days 0–30 (Critical Technical & Crawl):** {len(report.roadmap_30_60_90.days_0_30_critical_tech)} actions",
            f"- **Days 30–60 (On-Page AEO/GEO Quick Wins):** {len(report.roadmap_30_60_90.days_30_60_onpage_quick_wins)} actions",
            f"- **Days 60–90 (Deep Content Gaps & Authority):** {len(report.roadmap_30_60_90.days_60_90_content_and_links)} actions",
        ]
    )
    exec_md = "\n".join(exec_lines)
    exec_pdf = export_report_to_pdf_bytes(
        report=report,
        title_override=f"Executive 1-Page Summary: {report.topic}",
    )

    # 2. Developer Technical Pack
    dev_recs = _filter_developer_items(report.recommendations)
    dev_payload = {
        "job_id": str(report.job_id),
        "target_url": report.target_url,
        "technical_seo_score": report.technical_seo_score,
        "tasks": [
            {
                "recommendation_id": str(r.recommendation_id),
                "title": r.title,
                "priority": r.priority.value,
                "effort_1_to_5": r.estimated_effort,
                "roadmap_bucket": r.roadmap_bucket,
                "evidence_label": r.evidence_label.value,
                "implementation_spec": r.description,
                "acceptance_test": (
                    f"Re-crawl {report.target_url} and verify check passes with status=PASS "
                    "and zero Schema.org / robots.txt / canonical regressions."
                ),
            }
            for r in dev_recs
        ],
    }
    dev_json = json.dumps(dev_payload, indent=2)
    dev_md_lines = [
        f"# Developer Technical Implementation Pack — {report.target_url}",
        f"**Technical SEO Score:** `{report.technical_seo_score:.1f}/100`",
        "",
        "## Engineering Action Items & Acceptance Criteria",
    ]
    for idx, t in enumerate(dev_payload["tasks"], start=1):
        dev_md_lines.append(
            f"### {idx}. {t['title']} (`{t['priority']}` | `{t['evidence_label']}`)\n"
            f"- **Specification:** {t['implementation_spec']}\n"
            f"- **Acceptance Test:** {t['acceptance_test']}"
        )
    dev_md = "\n".join(dev_md_lines)

    # 3. Content Writer Brief Pack
    content_recs = _filter_content_items(report.recommendations)
    brief_lines = [
        f"# AI-First Content & AEO/GEO Writer Brief — {report.topic}",
        f"**Target URL:** {report.target_url}",
        f"**Current Coverage Score:** `{report.content_coverage_score:.1f}/100` | **GEO Retrieval Score:** `{report.geo_retrieval_score:.1f}/100`",
        "",
        "## Mandatory Structural & E-E-A-T Rules",
        "1. **BLUF (Bottom Line Up Front):** Every H2/H3 section must open with a 40–60 word declarative definition or direct answer before elaborating.",
        "2. **Structured Extractability:** Include semantic HTML `<table>`, `<ul>`/`<ol>` lists, and `FAQPage` Q&A blocks.",
        "3. **Anti-Fabrication & Primary Sourcing:** Never invent statistics or quotes; cite `.gov`, `.edu`, DOI, or primary industry benchmarks.",
        "",
        "## Prioritized Section Additions & Rewrites",
    ]
    for idx, r in enumerate(content_recs, start=1):
        gap_badge = f" | Gap: `{r.gap_type.value}`" if r.gap_type else ""
        brief_lines.append(
            f"### {idx}. {r.title} (`{r.priority.value}`{gap_badge})\n"
            f"- **Editorial Guidance:** {r.description}"
        )

    if evidence_collection is not None and evidence_collection.cards:
        brief_lines.append("\n## Competitor Evidence & Suggested Section Outlines")
        for card in evidence_collection.cards:
            brief_lines.append(f"### Sub-Question: {card.sub_question_text} (`{card.gap_type.value}`)")
            for step in card.suggested_outline:
                brief_lines.append(f"- {step}")
            if card.passages:
                top_p = card.passages[0]
                brief_lines.append(
                    f"- **Competitor Key Span ({top_p.page_title}):** \"{top_p.best_matching_span}\""
                )

    content_md = "\n".join(brief_lines)

    return RoleBasedExportPacks(
        executive_summary_markdown=exec_md,
        executive_pdf_bytes=exec_pdf,
        developer_pack_json=dev_json,
        developer_markdown=dev_md,
        content_brief_markdown=content_md,
    )

