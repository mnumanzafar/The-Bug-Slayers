"""
SQLAlchemy 2.0 ORM models for all v1 Core Tables (5) and v2 Intelligence Tables (20).
Every persisted record carries owner_id (default 'local') for Phase 2 multi-tenant readiness (F-07).
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    """Declarative base for all 25 SQLite WAL tables."""


# ==============================================================================
# 1. V1 CORE TABLES (5 Tables — architecture.md §5)
# ==============================================================================


class AuditJobModel(Base):
    """Job metadata, status, progress, configuration, and timestamps."""

    __tablename__ = "audit_jobs"

    job_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False, default="local", index=True)
    target_url: Mapped[str] = mapped_column(Text, nullable=False)
    topic: Mapped[str] = mapped_column(String(300), nullable=False)
    status: Mapped[str] = mapped_column(String(64), nullable=False, default="queued", index=True)
    current_stage: Mapped[str] = mapped_column(String(64), nullable=False, default="queued")
    progress_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    config_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    node_events_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, onupdate=_utc_now
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class PageModel(Base):
    """Crawled page HTML, clean text, metadata, status code, and SHA-256 content hash."""

    __tablename__ = "pages"
    __table_args__ = (Index("ix_pages_job_url", "job_id", "url"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("audit_jobs.job_id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False, default="local", index=True)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    final_url: Mapped[str] = mapped_column(Text, nullable=False)
    canonical_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_target: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    status_code: Mapped[int] = mapped_column(Integer, nullable=False, default=200)
    title: Mapped[str] = mapped_column(Text, nullable=False, default="")
    meta_description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    h1_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    raw_html: Mapped[str] = mapped_column(Text, nullable=False, default="")
    clean_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    word_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    language: Mapped[str] = mapped_column(String(16), nullable=False, default="en")
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, default="", index=True)
    schema_org_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    metadata_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    crawled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)


class ChunkModel(Base):
    """Semantic content chunks, heading path, 28 features JSON, and ML scores."""

    __tablename__ = "chunks"
    __table_args__ = (Index("ix_chunks_job_url", "job_id", "source_url"),)

    chunk_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    job_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("audit_jobs.job_id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False, default="local", index=True)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    is_target: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    heading_path_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    text: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, default="", index=True)
    features_28_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    bluf_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    ml_retrievability_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    heuristic_retrievability_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    shap_values_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)


class QuestionModel(Base):
    """Decomposed sub-questions, coverage scores, and gap classifications."""

    __tablename__ = "questions"

    question_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    job_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("audit_jobs.job_id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False, default="local", index=True)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    intent: Mapped[str] = mapped_column(String(32), nullable=False, default="informational")
    importance_weight: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    target_max_sim: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    target_top3_mean_sim: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    best_competitor_sim: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    coverage_level: Mapped[str] = mapped_column(String(32), nullable=False, default="NONE")
    gap_type: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    matched_chunk_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    competitor_scores_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)


class AuditResultModel(Base):
    """Final unified scores, recommendations, evidence items, and serialized UnifiedReport JSON."""

    __tablename__ = "audit_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("audit_jobs.job_id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False, default="local", index=True)
    target_url: Mapped[str] = mapped_column(Text, nullable=False)
    topic: Mapped[str] = mapped_column(String(300), nullable=False)
    technical_seo_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    aeo_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    geo_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    coverage_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    eeat_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    unified_score_v1: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    unified_score_v2: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    report_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)


# ==============================================================================
# 2. V2 INTELLIGENCE & AUTOMATION TABLES (20 Tables — architecture.md §9.4)
# ==============================================================================


class CompetitorModel(Base):
    """1/20 (M11): Discovered & user-supplied competitors, classification, CompScore, promotion flag."""

    __tablename__ = "competitors"
    __table_args__ = (UniqueConstraint("job_id", "url", name="uq_competitors_job_url"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("audit_jobs.job_id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False, default="local", index=True)
    domain: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    competitor_class: Mapped[str] = mapped_column(String(64), nullable=False, default="content_competitor")
    comp_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    serp_overlap: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    llm_citation_overlap: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    topic_cosine_sim: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    schema_type_match: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    is_user_supplied: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    confirmation_status: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    promoted_to_reference: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    evidence_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)


class CrawlRunModel(Base):
    """2/20 (M12): Site-level crawl run metadata, SiteHealth score, and summary counts."""

    __tablename__ = "crawl_runs"

    crawl_run_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    job_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("audit_jobs.job_id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False, default="local", index=True)
    root_url: Mapped[str] = mapped_column(Text, nullable=False)
    max_pages: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    pages_crawled: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    site_health_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    checklist_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    schema_id_graph_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)


class CrawlPageModel(Base):
    """3/20 (M12): Per-page status, redirect chain, canonical, indexability, click depth, hashes."""

    __tablename__ = "crawl_pages"
    __table_args__ = (Index("ix_crawl_pages_run_url", "crawl_run_id", "url"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    crawl_run_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("crawl_runs.crawl_run_id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False, default="local", index=True)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    status_code: Mapped[int] = mapped_column(Integer, nullable=False, default=200)
    click_depth: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    in_links: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    out_links: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_orphan: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_indexable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_soft_404: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    canonical_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    redirect_chain_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    title: Mapped[str] = mapped_column(Text, nullable=False, default="")
    word_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, default="")


class CrawlLinkModel(Base):
    """4/20 (M12): Directed internal/external link graph edges with anchor text and status."""

    __tablename__ = "crawl_links"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    crawl_run_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("crawl_runs.crawl_run_id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False, default="local", index=True)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    target_url: Mapped[str] = mapped_column(Text, nullable=False)
    anchor_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_internal: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_generic_anchor: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    rel_nofollow: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    target_status_code: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)


class RenderSnapshotModel(Base):
    """5/20 (M13): Raw vs JS-rendered HTML parity scores, missing blocks, and verdict."""

    __tablename__ = "render_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("audit_jobs.job_id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False, default="local", index=True)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    raw_word_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rendered_word_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    content_parity: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    link_parity: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    meta_parity: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    js_only_headings_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    js_only_schema_types_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    verdict: Mapped[str] = mapped_column(String(64), nullable=False, default="AI-visible")
    diff_summary_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)


class PromptSetModel(Base):
    """6/20 (M14.1): Versioned prompt universe metadata."""

    __tablename__ = "prompt_sets"

    prompt_set_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    job_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("audit_jobs.job_id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False, default="local", index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    topic: Mapped[str] = mapped_column(String(300), nullable=False)
    language: Mapped[str] = mapped_column(String(16), nullable=False, default="en")
    prompt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)


class PromptModel(Base):
    """7/20 (M14.1): Individual prompts with intent, persona, funnel stage, and cluster ID."""

    __tablename__ = "prompts"

    prompt_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    prompt_set_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("prompt_sets.prompt_set_id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False, default="local", index=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    intent: Mapped[str] = mapped_column(String(32), nullable=False, default="informational")
    persona: Mapped[str] = mapped_column(String(32), nullable=False, default="buyer")
    funnel_stage: Mapped[str] = mapped_column(String(32), nullable=False, default="consideration")
    cluster_id: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    language: Mapped[str] = mapped_column(String(16), nullable=False, default="en")


class LLMAnswerModel(Base):
    """8/20 (M14.2): Observed or simulated LLM answers, citations, mentions, and sentiment."""

    __tablename__ = "llm_answers"
    __table_args__ = (Index("ix_llm_answers_job_prompt", "job_id", "prompt_id"),)

    answer_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    job_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("audit_jobs.job_id", ondelete="CASCADE"), nullable=False, index=True
    )
    prompt_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False, default="local", index=True)
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    model_name: Mapped[str] = mapped_column(String(128), nullable=False)
    run_index: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    answer_text: Mapped[str] = mapped_column(Text, nullable=False)
    cited_urls_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    cited_domains_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    brand_mentioned: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    mention_rank: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    sentiment: Mapped[str] = mapped_column(String(32), nullable=False, default="neutral")
    evidence_label: Mapped[str] = mapped_column(String(32), nullable=False, default="Observed")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)


class VisibilityMetricModel(Base):
    """9/20 (M14.2): Aggregated Share of Model (SoM), Citation Share (CS), PWV, and Wilson CIs."""

    __tablename__ = "visibility_metrics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("audit_jobs.job_id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False, default="local", index=True)
    brand_or_domain: Mapped[str] = mapped_column(String(255), nullable=False)
    share_of_model: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    som_wilson_low: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    som_wilson_high: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    citation_share: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    position_weighted_visibility: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    provider_breakdown_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    evidence_label: Mapped[str] = mapped_column(String(32), nullable=False, default="Observed")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)


class BrandFactModel(Base):
    """10/20 (M15): Ground-truth brand facts extracted from target site & Schema.org."""

    __tablename__ = "brand_facts"

    fact_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    job_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("audit_jobs.job_id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False, default="local", index=True)
    category: Mapped[str] = mapped_column(String(64), nullable=False, default="general")
    statement: Mapped[str] = mapped_column(Text, nullable=False)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    source_chunk_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)


class BrandClaimModel(Base):
    """11/20 (M15): Atomic LLM claims verified against site evidence (supported/contradicted/unverifiable)."""

    __tablename__ = "brand_claims"

    claim_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    job_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("audit_jobs.job_id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False, default="local", index=True)
    claim_text: Mapped[str] = mapped_column(Text, nullable=False)
    source_provider: Mapped[str] = mapped_column(String(64), nullable=False)
    verdict: Mapped[str] = mapped_column(String(32), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    matched_site_passage: Mapped[str] = mapped_column(Text, nullable=False, default="")
    matched_site_url: Mapped[str] = mapped_column(Text, nullable=False, default="")
    remediation_suggestion: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)


class AuthenticityScanModel(Base):
    """12/20 (M16): Signals S1-S7, AI-likeness band, GenericContentScore, InformationGain, Entity Graph."""

    __tablename__ = "authenticity_scans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("audit_jobs.job_id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False, default="local", index=True)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    ai_likeness_band: Mapped[str] = mapped_column(String(32), nullable=False, default="Low")
    calibrated_probability: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    generic_content_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    authenticity_score_v2: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    signals_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    entity_graph_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    expert_questions_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)


class TacticExperimentModel(Base):
    """13/20 (M17.2): GEO Tactic Lab rewrite experiments, ΔRetrievalFreq, ΔGEOScore, and 95% CIs."""

    __tablename__ = "tactic_experiments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("audit_jobs.job_id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False, default="local", index=True)
    chunk_id: Mapped[str] = mapped_column(String(128), nullable=False)
    tactic_name: Mapped[str] = mapped_column(String(128), nullable=False)
    is_negative_control: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    rewritten_text: Mapped[str] = mapped_column(Text, nullable=False)
    placeholders_inserted_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    delta_retrieval_freq: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    delta_geo_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    ci_95_low: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    ci_95_high: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)


class FixPackModel(Base):
    """14/20 (M17.3): Validated ready-to-paste fix artefacts (JSON-LD, llms.txt, robots.txt, etc.)."""

    __tablename__ = "fix_packs"

    fix_pack_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    job_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("audit_jobs.job_id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False, default="local", index=True)
    all_passed_validation: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    items_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)


class PageSnapshotModel(Base):
    """15/20 (M17.4): Point-in-time page & chunk snapshots for Hungarian semantic diffing."""

    __tablename__ = "page_snapshots"
    __table_args__ = (Index("ix_page_snapshots_url", "url"),)

    snapshot_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    job_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("audit_jobs.job_id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False, default="local", index=True)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    geo_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    coverage_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    chunks_snapshot_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)


class NAPProfileModel(Base):
    """16/20 (M19): Local SEO Name-Address-Phone profile, E.164 normalization, consistency score."""

    __tablename__ = "nap_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("audit_jobs.job_id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False, default="local", index=True)
    business_name: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    address_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    phone_e164: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    consistency_score: Mapped[float] = mapped_column(Float, nullable=False, default=100.0)
    local_business_schema_completeness: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    mismatches_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)


class MonitorConfigModel(Base):
    """17/20 (M21.1): Recurring APScheduler audit monitor configuration."""

    __tablename__ = "monitor_configs"

    monitor_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False, default="local", index=True)
    target_url: Mapped[str] = mapped_column(Text, nullable=False)
    topic: Mapped[str] = mapped_column(String(300), nullable=False)
    cron_expression: Mapped[str] = mapped_column(String(64), nullable=False, default="0 3 * * 1")
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    ewma_lambda: Mapped[float] = mapped_column(Float, nullable=False, default=0.3)
    ewma_l_sigma: Mapped[float] = mapped_column(Float, nullable=False, default=3.0)
    notify_slack: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    notify_email: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)


class MonitorRunModel(Base):
    """18/20 (M21.1): Historical time-series metric points for EWMA and PELT drift detection."""

    __tablename__ = "monitor_runs"

    run_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    monitor_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("monitor_configs.monitor_id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False, default="local", index=True)
    unified_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    geo_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    share_of_model: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    site_health_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    ewma_value: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)


class AlertEventModel(Base):
    """19/20 (M21.1/21.2): Triggered EWMA/PELT drift alerts and notification status."""

    __tablename__ = "alert_events"

    alert_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    monitor_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("monitor_configs.monitor_id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False, default="local", index=True)
    metric_name: Mapped[str] = mapped_column(String(64), nullable=False)
    previous_value: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    current_value: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    z_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    is_changepoint: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    linked_snapshot_diff_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    notified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)


class ExportedTicketModel(Base):
    """20/20 (M21.3): Deduplicated GitHub Issues / Jira ticket export records."""

    __tablename__ = "exported_tickets"
    __table_args__ = (
        UniqueConstraint("owner_id", "dedup_hash", name="uq_exported_tickets_owner_dedup"),
    )

    ticket_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    job_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("audit_jobs.job_id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False, default="local", index=True)
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    external_key: Mapped[str] = mapped_column(String(128), nullable=False, default="")
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    body_markdown: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[str] = mapped_column(String(32), nullable=False, default="HIGH")
    dedup_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)


EXPECTED_V1_TABLES: List[str] = [
    "audit_jobs",
    "pages",
    "chunks",
    "questions",
    "audit_results",
]

EXPECTED_V2_TABLES: List[str] = [
    "competitors",
    "crawl_runs",
    "crawl_pages",
    "crawl_links",
    "render_snapshots",
    "prompt_sets",
    "prompts",
    "llm_answers",
    "visibility_metrics",
    "brand_facts",
    "brand_claims",
    "authenticity_scans",
    "tactic_experiments",
    "fix_packs",
    "page_snapshots",
    "nap_profiles",
    "monitor_configs",
    "monitor_runs",
    "alert_events",
    "exported_tickets",
]

ALL_EXPECTED_TABLES: List[str] = EXPECTED_V1_TABLES + EXPECTED_V2_TABLES
