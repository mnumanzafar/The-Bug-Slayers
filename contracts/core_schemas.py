"""
Pydantic v2 contracts for v1 Baseline Modules (Modules 0–10), 28 Engineered Features,
ML Scorer, Evaluation Framework, and Audit Orchestrator lifecycle.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from contracts.common import (
    AuditStage,
    CheckStatus,
    ConformalInterval,
    CoverageLevel,
    DomainAuthenticityType,
    EvidenceLabel,
    FaithfulnessMethod,
    GapType,
    Principal,
    PriorityLevel,
    QueryGenerationMode,
    QueryIntent,
    RetrievalMethod,
    utc_now,
    validate_http_url,
)


# =============================================================================
# 0. Audit Configuration & Job Lifecycle Contracts
# =============================================================================


class AuditConfig(BaseModel):
    """Complete configuration snapshot for reproducible audits and experiments."""

    model_config = ConfigDict(extra="forbid")

    retrieval_method: RetrievalMethod = Field(default=RetrievalMethod.HYBRID)
    query_mode: QueryGenerationMode = Field(default=QueryGenerationMode.TEMPLATES)
    simulation_runs: int = Field(default=10, ge=1, le=100)
    top_k: int = Field(default=5, ge=1, le=50)
    chunk_size: int = Field(default=300, ge=50, le=1000)
    chunk_overlap: int = Field(default=50, ge=0, le=500)
    coverage_threshold_strong: float = Field(default=0.80, ge=0.0, le=1.0)
    coverage_threshold_partial: float = Field(default=0.65, ge=0.0, le=1.0)
    coverage_threshold_weak: float = Field(default=0.50, ge=0.0, le=1.0)
    rrf_k: int = Field(default=60, ge=1, le=500)
    bm25_k1: float = Field(default=1.5, gt=0.0, le=5.0)
    bm25_b: float = Field(default=0.75, ge=0.0, le=1.0)
    noise_sigma: float = Field(default=0.01, ge=0.0, le=0.5)
    pool_sample_ratio: float = Field(default=0.85, gt=0.0, le=1.0)
    random_seed: int = Field(default=42, ge=0)
    retrieval_weight: float = Field(default=0.50, ge=0.0, le=1.0)
    coverage_weight: float = Field(default=0.50, ge=0.0, le=1.0)
    llm_provider: str = Field(default="none", max_length=64)
    language: Literal["en", "ur", "roman_ur", "auto"] = Field(default="en")
    enable_jev: bool = Field(default=False)
    enable_reranker: bool = Field(default=False)
    discover_competitors: bool = Field(default=False)
    site_crawl: bool = Field(default=False)
    site_crawl_cap: int = Field(default=100, ge=1, le=100)
    run_observed_visibility: bool = Field(default=False)
    run_experience_audit: bool = Field(default=False)
    lite_mode: bool = Field(default=False)

    @model_validator(mode="after")
    def validate_thresholds(self) -> "AuditConfig":
        if not (
            self.coverage_threshold_weak
            <= self.coverage_threshold_partial
            <= self.coverage_threshold_strong
        ):
            raise ValueError(
                "Coverage thresholds must satisfy weak <= partial <= strong"
            )
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("chunk_overlap must be strictly less than chunk_size")
        return self


class AuditRequest(BaseModel):
    """Input payload for POST /api/audit (Page 1 Input Form)."""

    model_config = ConfigDict(extra="forbid")

    target_url: str
    topic: str = Field(..., min_length=2, max_length=500)
    reference_urls: List[str] = Field(default_factory=list, max_length=10)
    config: AuditConfig = Field(default_factory=AuditConfig)
    principal: Principal = Field(default_factory=Principal)

    @field_validator("target_url")
    @classmethod
    def check_target_url(cls, v: str) -> str:
        return validate_http_url(v)

    @field_validator("reference_urls")
    @classmethod
    def check_reference_urls(cls, urls: List[str]) -> List[str]:
        if len(urls) > 10:
            raise ValueError("Maximum 10 reference URLs allowed")
        return [validate_http_url(u) for u in urls]

    @field_validator("topic")
    @classmethod
    def sanitize_topic(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Topic cannot be empty")
        if any(ch in cleaned for ch in ("\x00", "\r")):
            raise ValueError("Topic contains invalid control characters")
        return cleaned


class OrchestratorNodeEvent(BaseModel):
    """Live agentic state-machine trace event (architecture.md §9.3, Page 2)."""

    model_config = ConfigDict(extra="forbid")

    event_id: UUID = Field(default_factory=uuid4)
    job_id: UUID
    node_name: str
    stage: AuditStage
    status: Literal["started", "completed", "skipped", "failed", "unavailable"]
    skip_reason: Optional[str] = None
    message: str = ""
    progress_pct: float = Field(default=0.0, ge=0.0, le=100.0)
    duration_ms: Optional[int] = Field(default=None, ge=0)
    timestamp: datetime = Field(default_factory=utc_now)


class AuditStatusResponse(BaseModel):
    """Real-time progress status returned by GET /api/audit/{id}/status."""

    model_config = ConfigDict(extra="forbid")

    job_id: UUID
    status: AuditStage
    stage: AuditStage
    progress: float = Field(..., ge=0.0, le=100.0)
    target_url: str
    topic: str
    elapsed_seconds: float = Field(default=0.0, ge=0.0)
    estimated_remaining_seconds: Optional[float] = Field(default=None, ge=0.0)
    events: List[OrchestratorNodeEvent] = Field(default_factory=list)
    error_msg: Optional[str] = None
    owner_id: str = "local_user"
    created_at: datetime = Field(default_factory=utc_now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class AuditResponse(BaseModel):
    """Summary response returned when creating or querying an audit job."""

    model_config = ConfigDict(extra="forbid")

    job_id: UUID = Field(default_factory=uuid4)
    status: AuditStage = Field(default=AuditStage.QUEUED)
    target_url: str
    topic: str
    config: AuditConfig = Field(default_factory=AuditConfig)
    technical_seo_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    geo_retrieval_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    content_coverage_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    unified_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    unified_score_v2: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    owner_id: str = "local_user"
    created_at: datetime = Field(default_factory=utc_now)


# =============================================================================
# 1. Module 0: Crawl, Chunker & 28 Features Contracts
# =============================================================================


class ImageInfo(BaseModel):
    """Metadata extracted for an HTML <img> element."""

    model_config = ConfigDict(extra="forbid")

    src: str
    alt: str = ""
    width: Optional[int] = Field(default=None, ge=0)
    height: Optional[int] = Field(default=None, ge=0)
    loading: Optional[str] = None
    is_hero: bool = False


class InternalLinkItem(BaseModel):
    """Extracted internal link with anchor text for AIO link quality checks."""

    model_config = ConfigDict(extra="forbid")

    href: str
    anchor_text: str = ""
    rel: Optional[str] = None


class PageData(BaseModel):
    """Raw & extracted webpage data (project_scope_and_dataset.md §2.4.1)."""

    model_config = ConfigDict(extra="forbid")

    page_id: UUID = Field(default_factory=uuid4)
    job_id: Optional[UUID] = None
    url: str
    final_url: str
    status_code: int = Field(..., ge=100, le=599)
    content_type: str = "text/html; charset=utf-8"
    html_raw: str = ""
    title: str = ""
    meta_description: str = ""
    meta_robots: str = "index, follow"
    canonical_url: Optional[str] = None
    h1_tags: List[str] = Field(default_factory=list)
    h2_tags: List[str] = Field(default_factory=list)
    h3_tags: List[str] = Field(default_factory=list)
    clean_text: str = ""
    word_count: int = Field(default=0, ge=0)
    images: List[ImageInfo] = Field(default_factory=list)
    internal_links: List[str] = Field(default_factory=list)
    internal_link_items: List[InternalLinkItem] = Field(default_factory=list)
    external_links: List[str] = Field(default_factory=list)
    schema_org: List[Dict[str, Any]] = Field(default_factory=list)
    has_https: bool = True
    response_time_ms: int = Field(default=0, ge=0)
    content_hash: str = ""
    crawled_at: datetime = Field(default_factory=utc_now)
    is_target: bool = True
    cached: bool = False
    owner_id: str = "local_user"

    @field_validator("url", "final_url")
    @classmethod
    def check_urls(cls, v: str) -> str:
        return validate_http_url(v)


class ChunkFeatures28(BaseModel):
    """
    Complete 28-feature vector per chunk (project_scope_and_dataset.md §2.6.1 & §2.6.2).
    Features 1–20 are extracted during chunking; Features 21–28 are populated after retrieval/JEV.
    """

    model_config = ConfigDict(extra="forbid")

    # Chunk-level structural, semantic, AEO, AIO, SXO features (1–20)
    word_count: int = Field(..., ge=0)
    sentence_count: int = Field(..., ge=0)
    char_count: int = Field(..., ge=0)
    heading_depth: int = Field(default=0, ge=0, le=6)
    position_ratio: float = Field(default=0.0, ge=0.0, le=1.0)
    has_list: bool = False
    has_table: bool = False
    has_code: bool = False
    has_question: bool = False
    keyword_density: float = Field(default=0.0, ge=0.0, le=1.0)
    avg_sentence_length: float = Field(default=0.0, ge=0.0)
    readability_score: float = Field(default=0.0, ge=0.0, le=100.0)
    unique_word_ratio: float = Field(default=0.0, ge=0.0, le=1.0)
    link_density: float = Field(default=0.0, ge=0.0, le=1.0)
    heading_relevance: float = Field(default=0.0, ge=0.0, le=1.0)
    has_faq_pattern: bool = False
    direct_answer_score: float = Field(default=0.0, ge=0.0, le=1.0)
    entity_clarity: float = Field(default=0.0, ge=0.0, le=1.0)
    scannability_score: float = Field(default=0.0, ge=0.0, le=1.0)
    structured_answer_density: float = Field(default=0.0, ge=0.0, le=1.0)

    # Retrieval-derived & JEV features (21–28)
    bm25_score: float = Field(default=0.0, ge=0.0)
    dense_similarity: float = Field(default=0.0, ge=0.0, le=1.0)
    hybrid_rrf_score: float = Field(default=0.0, ge=0.0, le=1.0)
    retrieval_frequency: float = Field(default=0.0, ge=0.0, le=1.0)
    avg_rank: float = Field(default=6.0, ge=1.0)
    rank_consistency: float = Field(default=0.0, ge=0.0)
    jev_colbert_maxsim: float = Field(default=0.0, ge=0.0, le=1.0)
    jev_context_drift: float = Field(default=0.0, ge=0.0, le=1.0)


class ContentChunk(BaseModel):
    """Atomic unit of content analysis (project_scope_and_dataset.md §2.5.1)."""

    model_config = ConfigDict(extra="forbid")

    chunk_id: UUID = Field(default_factory=uuid4)
    page_id: UUID
    text: str = Field(..., min_length=1)
    heading_text: str = ""
    heading_depth: int = Field(default=0, ge=0, le=6)
    heading_path: str = ""
    word_count: int = Field(..., ge=1)
    sentence_count: int = Field(..., ge=1)
    char_count: int = Field(..., ge=1)
    position_ratio: float = Field(default=0.0, ge=0.0, le=1.0)
    has_list: bool = False
    has_table: bool = False
    has_code: bool = False
    has_question: bool = False
    keyword_density: float = Field(default=0.0, ge=0.0, le=1.0)
    avg_sentence_length: float = Field(default=0.0, ge=0.0)
    readability_score: float = Field(default=0.0, ge=0.0, le=100.0)
    unique_word_ratio: float = Field(default=0.0, ge=0.0, le=1.0)
    link_density: float = Field(default=0.0, ge=0.0, le=1.0)
    content_hash: str
    chroma_id: str
    source_url: str
    is_target: bool = True
    modality: Literal["text", "visual_ocr"] = "text"
    features: ChunkFeatures28
    owner_id: str = "local_user"


# =============================================================================
# 2. Module 1: Technical SEO, AEO & GEO Readiness Contracts
# =============================================================================


class TechnicalCheckItem(BaseModel):
    """Single automated check result in Module 1."""

    model_config = ConfigDict(extra="forbid")

    check_id: str
    name: str
    category: Literal["SEO", "AEO", "GEO", "AIO", "SXO"]
    status: CheckStatus
    value_summary: str
    fix_recommendation: Optional[str] = None
    severity_weight: float = Field(default=1.0, gt=0.0)
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.RULE)


class AIBotRule(BaseModel):
    """AI crawler access status parsed from robots.txt (Page 3)."""

    model_config = ConfigDict(extra="forbid")

    bot_name: str
    allowed: bool
    directive: str = "No disallow rule found"


class LlmsTxtGrade(BaseModel):
    """Existence and structural quality grading of /llms.txt."""

    model_config = ConfigDict(extra="forbid")

    exists: bool
    url: str
    quality_score: float = Field(default=0.0, ge=0.0, le=100.0)
    has_title: bool = False
    has_summary: bool = False
    has_page_links: bool = False
    issues: List[str] = Field(default_factory=list)


class TechnicalSEOResult(BaseModel):
    """Complete Module 1 output displayed on Page 3."""

    model_config = ConfigDict(extra="forbid")

    job_id: UUID
    page_id: UUID
    url: str
    technical_seo_score: float = Field(..., ge=0.0, le=100.0)
    passed_checks: int = Field(..., ge=0)
    total_checks: int = Field(..., ge=1)
    checks: List[TechnicalCheckItem] = Field(default_factory=list)
    ai_bot_rules: List[AIBotRule] = Field(default_factory=list)
    llms_txt: LlmsTxtGrade
    faq_schema_present: bool = False
    cross_page_consistency_score: float = Field(default=1.0, ge=0.0, le=1.0)
    internal_link_quality_score: float = Field(default=1.0, ge=0.0, le=1.0)
    entity_clarity_score: float = Field(default=0.0, ge=0.0, le=1.0)
    scannability_score: float = Field(default=0.0, ge=0.0, le=1.0)
    schema_types_detected: List[str] = Field(default_factory=list)
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.RULE)


# =============================================================================
# 3. Module 2: GEO Retrieval Audit & ML/Baseline Scoring Contracts
# =============================================================================


class SHAPFeatureContribution(BaseModel):
    """SHAP feature attribution value (Page 4)."""

    model_config = ConfigDict(extra="forbid")

    feature_name: str
    shap_value: float
    feature_value: float


class ChunkFixSuggestion(BaseModel):
    """Evidence-backed structural fix for a weak chunk (Page 4)."""

    model_config = ConfigDict(extra="forbid")

    chunk_id: UUID
    heading: str
    retrieval_frequency: float = Field(..., ge=0.0, le=1.0)
    chunk_score: float = Field(..., ge=0.0, le=1.0)
    weak_feature: str
    weak_feature_value: float
    recommendation: str
    competitor_evidence: Optional[str] = None
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.SIMULATED)


class ChunkRetrievalScore(BaseModel):
    """Per-chunk retrieval simulation metrics & ML/Baseline score (Page 4 table)."""

    model_config = ConfigDict(extra="forbid")

    chunk_id: UUID
    page_id: UUID
    heading_text: str
    is_target: bool = True
    retrieval_frequency: float = Field(..., ge=0.0, le=1.0)
    avg_rank: float = Field(..., ge=1.0)
    rank_consistency: float = Field(..., ge=0.0)
    bm25_score: float = Field(default=0.0, ge=0.0)
    dense_similarity: float = Field(default=0.0, ge=0.0, le=1.0)
    hybrid_rrf_score: float = Field(default=0.0, ge=0.0, le=1.0)
    jev_total_score: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    jev_colbert_maxsim: float = Field(default=0.0, ge=0.0, le=1.0)
    jev_context_drift: float = Field(default=0.0, ge=0.0, le=1.0)
    quality_score: float = Field(..., ge=0.0, le=1.0)
    scoring_mode: Literal["BASELINE", "ML"] = "BASELINE"
    bluf_passed: bool = False
    direct_answer_score: float = Field(default=0.0, ge=0.0, le=1.0)
    structured_answer_density: float = Field(default=0.0, ge=0.0, le=1.0)
    shap_contributions: List[SHAPFeatureContribution] = Field(default_factory=list)


class RetrievalAuditResult(BaseModel):
    """Complete Module 2 output displayed on Page 4."""

    model_config = ConfigDict(extra="forbid")

    job_id: UUID
    geo_score: float = Field(..., ge=0.0, le=100.0)  # Rank-weighted (methodology.md §1.5)
    plain_retrieval_frequency: float = Field(..., ge=0.0, le=100.0)  # Unweighted mean %
    simulation_runs: int = Field(..., ge=1)
    top_k: int = Field(..., ge=1)
    retrieval_method: RetrievalMethod
    scoring_mode: Literal["BASELINE", "ML"] = "BASELINE"
    bluf_section_ratio: float = Field(default=0.0, ge=0.0, le=1.0)
    avg_direct_answer_score: float = Field(default=0.0, ge=0.0, le=1.0)
    structured_answer_readiness: float = Field(default=0.0, ge=0.0, le=1.0)
    query_variations: List[str] = Field(default_factory=list)
    chunk_scores: List[ChunkRetrievalScore] = Field(default_factory=list)
    global_shap_importance: List[SHAPFeatureContribution] = Field(default_factory=list)
    fix_suggestions: List[ChunkFixSuggestion] = Field(default_factory=list)
    conformal_interval: Optional[ConformalInterval] = None
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.SIMULATED)


# =============================================================================
# 4. Module 3: Content Coverage & Gap Detection Contracts
# =============================================================================


class SubQuestion(BaseModel):
    """Decomposed topic sub-question (project_scope_and_dataset.md §2.9)."""

    model_config = ConfigDict(extra="forbid")

    sub_question_id: UUID = Field(default_factory=uuid4)
    job_id: Optional[UUID] = None
    text: str = Field(..., min_length=3)
    intent: QueryIntent = Field(default=QueryIntent.INFORMATIONAL)
    source: Literal["llm", "template"] = "template"
    importance_weight: float = Field(default=1.0, gt=0.0, le=1.0)


class CoverageCell(BaseModel):
    """Single cell (sub-question × page) in the Coverage Matrix (§2.10)."""

    model_config = ConfigDict(extra="forbid")

    sub_question_id: UUID
    sub_question_text: str
    page_id: UUID
    page_url: str
    is_target: bool
    coverage_score: float = Field(..., ge=0.0, le=1.0)
    mean_top3_similarity: float = Field(default=0.0, ge=0.0, le=1.0)
    coverage_level: CoverageLevel
    best_matching_chunk_id: Optional[UUID] = None
    best_matching_similarity: float = Field(default=0.0, ge=0.0, le=1.0)
    gap_type: Optional[GapType] = None
    is_gold_opportunity: bool = False


class GapItem(BaseModel):
    """Detected gap row for Page 5 Gap Analysis Table."""

    model_config = ConfigDict(extra="forbid")

    sub_question_id: UUID
    sub_question_text: str
    gap_type: GapType
    priority: PriorityLevel
    target_score: float = Field(..., ge=0.0, le=1.0)
    best_competitor_score: float = Field(..., ge=0.0, le=1.0)
    best_competitor_url: Optional[str] = None
    recommended_action: str
    is_gold_opportunity: bool = False


class CoverageAuditResult(BaseModel):
    """Complete Module 3 output displayed on Page 5."""

    model_config = ConfigDict(extra="forbid")

    job_id: UUID
    coverage_score: float = Field(..., ge=0.0, le=100.0)
    sub_questions: List[SubQuestion] = Field(default_factory=list)
    matrix_cells: List[CoverageCell] = Field(default_factory=list)
    gaps: List[GapItem] = Field(default_factory=list)
    gold_opportunities_count: int = Field(default=0, ge=0)
    entity_coverage_ratio: float = Field(default=0.0, ge=0.0, le=1.0)
    missing_entities: List[str] = Field(default_factory=list)
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.SIMULATED)


# =============================================================================
# 5. Module 4: RAG Evidence Engine Contracts
# =============================================================================


class EvidencePassage(BaseModel):
    """Competitor passage proving a content gap (project_scope_and_dataset.md §2.11)."""

    model_config = ConfigDict(extra="forbid")

    evidence_id: UUID = Field(default_factory=uuid4)
    job_id: UUID
    sub_question_id: UUID
    sub_question_text: str
    gap_type: GapType
    chunk_id: UUID
    chunk_text: str
    best_matching_span: str = ""  # JEV Pillar 4 sub-span highlight
    source_url: str
    page_title: str = ""
    heading_path: str = ""
    similarity_score: float = Field(..., ge=0.0, le=1.0)
    retrieval_method: RetrievalMethod = Field(default=RetrievalMethod.HYBRID)
    faithfulness_score: float = Field(..., ge=0.0, le=1.0)
    faithfulness_method: FaithfulnessMethod = Field(
        default=FaithfulnessMethod.SIMILARITY_KEYWORD_FALLBACK
    )
    modality: Literal["text", "visual_ocr"] = "text"
    rank: int = Field(..., ge=1)
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.SIMULATED)


class GapEvidenceCard(BaseModel):
    """Grouped evidence card per gap for Page 6."""

    model_config = ConfigDict(extra="forbid")

    sub_question_id: UUID
    sub_question_text: str
    gap_type: GapType
    target_coverage: float = Field(..., ge=0.0, le=1.0)
    best_competitor_coverage: float = Field(..., ge=0.0, le=1.0)
    passages: List[EvidencePassage] = Field(default_factory=list)
    recommendation_summary: str
    suggested_outline: List[str] = Field(default_factory=list)


class EvidenceCollection(BaseModel):
    """Complete Module 4 output displayed on Page 6."""

    model_config = ConfigDict(extra="forbid")

    job_id: UUID
    cards: List[GapEvidenceCard] = Field(default_factory=list)
    avg_faithfulness: float = Field(default=0.0, ge=0.0, le=1.0)
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.SIMULATED)


# =============================================================================
# 6. Module 5 & Module 6: Recommendations, Roadmap & Unified Report Contracts
# =============================================================================


class RecommendationItem(BaseModel):
    """Prioritized action item (project_scope_and_dataset.md §2.12.2 & methodology.md §4.1)."""

    model_config = ConfigDict(extra="forbid")

    recommendation_id: UUID = Field(default_factory=uuid4)
    job_id: UUID
    title: str
    description: str
    priority: PriorityLevel
    priority_score: float = Field(..., ge=0.0)
    gap_severity: float = Field(..., ge=0.0, le=1.0)
    question_relevance: float = Field(..., ge=0.0, le=1.0)
    evidence_strength: float = Field(..., ge=0.0, le=1.0)
    estimated_effort: int = Field(..., ge=1, le=5)
    estimated_impact: float = Field(..., ge=0.0, le=100.0)
    source_module: str
    gap_type: Optional[GapType] = None
    evidence_ids: List[UUID] = Field(default_factory=list)
    affected_chunk_ids: List[UUID] = Field(default_factory=list)
    roadmap_bucket: Literal["days_0_30", "days_30_60", "days_60_90"] = "days_0_30"
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.SIMULATED)


class Roadmap306090(BaseModel):
    """Module 5 v2 extension: 30-60-90 day implementation roadmap."""

    model_config = ConfigDict(extra="forbid")

    days_0_30_critical_tech: List[RecommendationItem] = Field(default_factory=list)
    days_30_60_onpage_quick_wins: List[RecommendationItem] = Field(default_factory=list)
    days_60_90_content_and_links: List[RecommendationItem] = Field(default_factory=list)


class ScoreComparisonDelta(BaseModel):
    """Single row in Before / After historical comparison table (Page 7)."""

    model_config = ConfigDict(extra="forbid")

    metric_name: str
    before_value: float
    after_value: float
    delta: float
    improved: bool


class BeforeAfterComparison(BaseModel):
    """Historical comparison against previous audit of the same target URL."""

    model_config = ConfigDict(extra="forbid")

    previous_job_id: UUID
    previous_audit_date: datetime
    deltas: List[ScoreComparisonDelta] = Field(default_factory=list)


class UnifiedReport(BaseModel):
    """Complete Module 6 Unified Visibility Report displayed on Page 7."""

    model_config = ConfigDict(extra="forbid")

    job_id: UUID
    target_url: str
    topic: str
    created_at: datetime = Field(default_factory=utc_now)
    technical_seo_score: float = Field(..., ge=0.0, le=100.0)
    geo_retrieval_score: float = Field(..., ge=0.0, le=100.0)
    content_coverage_score: float = Field(..., ge=0.0, le=100.0)
    unified_score: float = Field(..., ge=0.0, le=100.0)
    unified_score_v2: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    conformal_interval: Optional[ConformalInterval] = None
    included_v2_components: List[str] = Field(default_factory=list)
    excluded_v2_components: List[str] = Field(default_factory=list)
    recommendations: List[RecommendationItem] = Field(default_factory=list)
    roadmap_30_60_90: Roadmap306090 = Field(default_factory=Roadmap306090)
    total_estimated_improvement: float = Field(default=0.0, ge=0.0, le=100.0)
    before_after: Optional[BeforeAfterComparison] = None
    shareable_summary_text: str = ""
    owner_id: str = "local_user"


# =============================================================================
# 7. Modules 7, 8, 9, 10 Contracts (Backlinks, Link Opps, Strategy, Authenticity v1)
# =============================================================================


class BacklinkRecord(BaseModel):
    """CommonCrawl CDX backlink item (Module 7)."""

    model_config = ConfigDict(extra="forbid")

    source_url: str
    source_domain: str
    target_url: str
    domain_type: DomainAuthenticityType
    crawled_date: Optional[str] = None


class CompetitorBacklinkGap(BaseModel):
    """Competitor referring domain gap row (Page 9)."""

    model_config = ConfigDict(extra="forbid")

    referring_domain: str
    domain_type: DomainAuthenticityType
    your_links: int = Field(default=0, ge=0)
    competitor_links: Dict[str, int] = Field(default_factory=dict)
    gap_delta: int


class BacklinkInsightsResult(BaseModel):
    """Complete Module 7 output displayed on Page 9."""

    model_config = ConfigDict(extra="forbid")

    job_id: UUID
    backlinks_found: int = Field(default=0, ge=0)
    referring_domains: int = Field(default=0, ge=0)
    domain_quality_score: float = Field(default=0.0, ge=0.0, le=100.0)
    distribution_by_type: Dict[DomainAuthenticityType, int] = Field(default_factory=dict)
    competitor_gaps: List[CompetitorBacklinkGap] = Field(default_factory=list)
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.OBSERVED)


class BrokenLinkOpportunity(BaseModel):
    """Module 8 broken link detected on a competitor page."""

    model_config = ConfigDict(extra="forbid")

    competitor_url: str
    broken_target_url: str
    status_code: int
    anchor_text: str = ""
    suggested_replacement_section: str = ""


class CitationOpportunity(BaseModel):
    """Module 8 uncited mention or resource page opportunity."""

    model_config = ConfigDict(extra="forbid")

    source_url: str
    opportunity_type: Literal[
        "digital_pr", "guest_contribution", "resource_page", "broken_link", "unlinked_mention"
    ]
    context_snippet: str
    recommended_pitch: str


class LinkBuildingResult(BaseModel):
    """Complete Module 8 output."""

    model_config = ConfigDict(extra="forbid")

    job_id: UUID
    broken_link_opportunities: List[BrokenLinkOpportunity] = Field(default_factory=list)
    citation_opportunities: List[CitationOpportunity] = Field(default_factory=list)
    avoid_warnings: List[str] = Field(default_factory=list)


class TopicClusterNode(BaseModel):
    """Module 9 topic cluster node (Page 10)."""

    model_config = ConfigDict(extra="forbid")

    cluster_id: str
    label: str
    role: Literal["pillar", "cluster", "missing"]
    coverage_score: float = Field(default=0.0, ge=0.0, le=1.0)
    x_2d: float = 0.0
    y_2d: float = 0.0
    sub_questions: List[str] = Field(default_factory=list)


class CannibalizationIssue(BaseModel):
    """Module 9 keyword/sub-question cannibalization finding."""

    model_config = ConfigDict(extra="forbid")

    topic_or_query: str
    competing_urls: List[str] = Field(default_factory=list)
    embedding_similarity: float = Field(..., ge=0.0, le=1.0)
    recommendation: str


class RefreshRecommendation(BaseModel):
    """Module 9 outdated page refresh recommendation."""

    model_config = ConfigDict(extra="forbid")

    url: str
    detected_date: Optional[str] = None
    staleness_days: int = Field(default=0, ge=0)
    recommended_updates: List[str] = Field(default_factory=list)


class ContentCalendarItem(BaseModel):
    """Module 9 suggested content calendar entry."""

    model_config = ConfigDict(extra="forbid")

    week_number: int = Field(..., ge=1, le=52)
    title: str
    target_gap_type: GapType
    target_sub_question: str
    estimated_impact: float = Field(..., ge=0.0, le=100.0)


class ContentStrategyResult(BaseModel):
    """Complete Module 9 output displayed on Page 10."""

    model_config = ConfigDict(extra="forbid")

    job_id: UUID
    clusters: List[TopicClusterNode] = Field(default_factory=list)
    silhouette_score: Optional[float] = Field(default=None, ge=-1.0, le=1.0)
    cannibalization_issues: List[CannibalizationIssue] = Field(default_factory=list)
    refresh_recommendations: List[RefreshRecommendation] = Field(default_factory=list)
    calendar: List[ContentCalendarItem] = Field(default_factory=list)


class AuthenticityV1Result(BaseModel):
    """Module 10 Content Authenticity, Trust & E-E-A-T v1 output."""

    model_config = ConfigDict(extra="forbid")

    job_id: UUID
    page_id: UUID
    author_detected: bool = False
    author_name: Optional[str] = None
    last_updated_date: Optional[str] = None
    freshness_score: float = Field(default=0.0, ge=0.0, le=1.0)
    credible_citations_count: int = Field(default=0, ge=0)
    credible_citation_score: float = Field(default=0.0, ge=0.0, le=1.0)
    originality_score: float = Field(default=1.0, ge=0.0, le=1.0)
    expert_quotes_count: int = Field(default=0, ge=0)
    sourced_stats_count: int = Field(default=0, ge=0)
    faq_pattern_score: float = Field(default=0.0, ge=0.0, le=1.0)
    entity_clarity_score: float = Field(default=0.0, ge=0.0, le=1.0)
    scannability_score: float = Field(default=0.0, ge=0.0, le=1.0)
    eeat_composite_score: float = Field(default=0.0, ge=0.0, le=100.0)
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.RULE)


# =============================================================================
# 8. ML Scorer & Evaluation Framework Contracts (B-11, B-13, NIAI Mod 4)
# =============================================================================


class TrainingSampleSchema(BaseModel):
    """Auto-labeled or ground-truth labeled sample (project_scope_and_dataset.md §2.8)."""

    model_config = ConfigDict(extra="forbid")

    sample_id: UUID = Field(default_factory=uuid4)
    audit_id: UUID
    site_domain: str
    query: str
    chunk_id: UUID
    features: ChunkFeatures28
    label: Literal[0, 1]
    label_source: Literal["simulator_weak", "ground_truth_real"] = "simulator_weak"
    confidence: float = Field(..., ge=0.0, le=1.0)
    labeled_at: datetime = Field(default_factory=utc_now)


class ModelComparisonRow(BaseModel):
    """NIAI Module 4 Supervised Learning benchmark row (validation_and_evaluation_plan.md §12)."""

    model_config = ConfigDict(extra="forbid")

    model_name: Literal[
        "LogisticRegression", "SVM", "DecisionTree", "RandomForest", "LightGBM", "BaselineHeuristic"
    ]
    auroc: float = Field(..., ge=0.0, le=1.0)
    pr_auc: float = Field(..., ge=0.0, le=1.0)
    f1_score: float = Field(..., ge=0.0, le=1.0)
    ece: float = Field(..., ge=0.0, le=1.0)
    beats_baseline: bool = False
    is_selected_winner: bool = False


class ExperimentConfig(BaseModel):
    """Configuration for standardized evaluation experiments 1–7 (architecture.md §3.3 Engine 10)."""

    model_config = ConfigDict(extra="forbid")

    experiment_id: UUID = Field(default_factory=uuid4)
    experiment_type: Literal[
        "exp1_bm25_vs_dense_vs_hybrid",
        "exp2_query_variation_count",
        "exp3_chunk_size_sensitivity",
        "exp4_retrieval_k_sensitivity",
        "exp5_coverage_threshold_sensitivity",
        "exp6_ml_reranking_ablation",
        "exp7_rag_evidence_ablation",
    ]
    audit_config: AuditConfig = Field(default_factory=AuditConfig)
    random_seeds: List[int] = Field(default_factory=lambda: [42, 100, 2026])


class ExperimentResult(BaseModel):
    """Measured output of an evaluation experiment."""

    model_config = ConfigDict(extra="forbid")

    experiment_id: UUID
    experiment_type: str
    metrics_mean: Dict[str, float] = Field(default_factory=dict)
    metrics_std: Dict[str, float] = Field(default_factory=dict)
    per_variant_results: List[Dict[str, Any]] = Field(default_factory=list)
    completed_at: datetime = Field(default_factory=utc_now)

