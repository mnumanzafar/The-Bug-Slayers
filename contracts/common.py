"""
Shared enums, evidence-type labels, conformal intervals, and Phase 2 security hooks.
Single source of truth for contracts across core/, backend/, and frontend/.
"""
from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Optional
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator


def utc_now() -> datetime:
    """Return current timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class EvidenceLabel(str, Enum):
    """Mandatory v2.1 evidence-type label attached to every score, metric, and recommendation."""

    OBSERVED = "Observed"
    SIMULATED = "Simulated"
    RULE = "Rule"
    MODEL_ESTIMATE = "Model estimate"
    MODEL_OPINION = "Model opinion"


class GapType(str, Enum):
    """Semantic content gap classification (methodology.md §2.4)."""

    TYPE_A = "TYPE_A"  # Missing: target < 0.50, at least one ref >= 0.65
    TYPE_B = "TYPE_B"  # Weak: target 0.50-0.65, at least one ref >= 0.80 (takes precedence over TYPE_C)
    TYPE_C = "TYPE_C"  # Unstructured: max Sim < 0.65 AND mean Top3 >= 0.52
    TYPE_D = "TYPE_D"  # Competitive: target >= 0.50 and best ref - target >= 0.20
    GOLD = "GOLD"      # Gold Opportunity: target < 0.50 AND all refs < 0.50


class CoverageLevel(str, Enum):
    """Discrete semantic coverage tier (methodology.md §2.3)."""

    STRONG = "STRONG"      # >= 0.80
    PARTIAL = "PARTIAL"    # >= 0.65
    WEAK = "WEAK"          # >= 0.50
    NONE = "NONE"          # < 0.50


class RetrievalMethod(str, Enum):
    """Supported retrieval engines (methodology.md §1.3)."""

    BM25 = "bm25"
    DENSE = "dense"
    HYBRID = "hybrid"
    JEV = "jev"


class QueryGenerationMode(str, Enum):
    """Query variation and expansion modes for retrieval and ablation (validation_and_evaluation_plan.md §6)."""

    ORIGINAL = "original"
    TEMPLATES = "templates"
    LLM_VARIATIONS = "llm_variations"
    HYDE = "hyde"
    FAN_OUT = "fan_out"


class FaithfulnessMethod(str, Enum):
    """Evidence faithfulness verification method (project_scope_and_dataset.md §2.11)."""

    RAGAS = "ragas"
    SIMILARITY_KEYWORD_FALLBACK = "similarity_keyword_fallback"
    NLI = "nli"


class PriorityLevel(str, Enum):
    """Action plan recommendation priority tier."""

    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class CheckStatus(str, Enum):
    """Deterministic technical/site check outcome."""

    PASS = "pass"
    WARN = "warn"
    FAIL = "fail"
    INFO = "info"


class CompetitorClass(str, Enum):
    """Module 11 candidate domain classification (v2_modules_spec.md §M11)."""

    DIRECT_COMPETITOR = "direct_competitor"
    CONTENT_COMPETITOR = "content_competitor"
    SERP_AGGREGATOR = "serp_aggregator"
    AUTHORITY_REFERENCE = "authority_reference"
    UNRELATED = "unrelated"


class CompetitorConfirmation(str, Enum):
    """Module 11 user-supplied competitor confirmation status (methodology.md §6)."""

    CONFIRMED = "confirmed"
    WEAK = "weak"
    NOT_COMPETITOR = "not a content competitor"


class RenderVerdict(str, Enum):
    """Module 13 AI Crawler View parity verdict (methodology.md §8)."""

    AI_VISIBLE = "AI-visible"
    PARTIALLY_VISIBLE = "partially AI-visible"
    INVISIBLE_WITHOUT_JS = "invisible without JS"


class BrandClaimLabel(str, Enum):
    """Module 15 Brand Truth verification verdict (methodology.md §10)."""

    SUPPORTED = "supported"
    CONTRADICTED = "contradicted"
    UNVERIFIABLE = "unverifiable"


class AILikenessBand(str, Enum):
    """Module 16 probabilistic AI-likeness band (methodology.md §11)."""

    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    INCONCLUSIVE = "Inconclusive"


class QueryIntent(str, Enum):
    """Search and prompt intent classification."""

    INFORMATIONAL = "informational"
    NAVIGATIONAL = "navigational"
    TRANSACTIONAL = "transactional"
    COMPARISON = "comparison"
    LOCAL = "local"


class QueryPersona(str, Enum):
    """Module 14.1 prompt persona tag."""

    BEGINNER = "beginner"
    BUYER = "buyer"
    EXPERT = "expert"


class FunnelStage(str, Enum):
    """Module 14.1 marketing funnel stage."""

    AWARENESS = "awareness"
    CONSIDERATION = "consideration"
    DECISION = "decision"


class DomainAuthenticityType(str, Enum):
    """Module 7 referring domain TLD/category classification."""

    GOV = "gov"
    EDU = "edu"
    WIKIPEDIA = "wikipedia"
    NEWS = "news"
    BLOG = "blog"
    COM = "com"
    SPAM = "spam"
    OTHER = "other"


class AuditStage(str, Enum):
    """Lifecycle stages reported by Job Manager and Audit Orchestrator."""

    QUEUED = "queued"
    VALIDATING = "validating"
    DISCOVERING_COMPETITORS = "discovering_competitors"
    CRAWLING = "crawling"
    SITE_CRAWLING = "site_crawling"
    RENDER_PARITY = "render_parity"
    CHUNKING = "chunking"
    EMBEDDING = "embedding"
    TECHNICAL_SEO = "technical_seo"
    RETRIEVAL = "retrieval"
    COVERAGE = "coverage"
    RAG_EVIDENCE = "rag_evidence"
    AUTHENTICITY = "authenticity"
    VISIBILITY = "visibility"
    BRAND_TRUTH = "brand_truth"
    EXPERIENCE = "experience"
    LOCAL_SEO = "local_seo"
    RECOMMENDATIONS = "recommendations"
    REPORTING = "reporting"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Principal(BaseModel):
    """
    Phase 2 security hook (architecture.md §9.7):
    Every service call accepts a Principal and every persisted record carries owner_id.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    owner_id: str = Field(default="local_user", min_length=1, max_length=128)
    role: str = Field(default="admin", min_length=1, max_length=64)


class ConformalInterval(BaseModel):
    """
    Split-conformal prediction interval for headline scores (validation_and_evaluation_plan.md §7).
    """

    model_config = ConfigDict(extra="forbid")

    point_estimate: float = Field(..., ge=0.0, le=100.0)
    lower_bound: float = Field(..., ge=0.0, le=100.0)
    upper_bound: float = Field(..., ge=0.0, le=100.0)
    half_width: float = Field(..., ge=0.0, le=100.0)
    coverage_target: float = Field(default=0.90, gt=0.0, lt=1.0)
    low_confidence: bool = Field(default=False)
    calibration_n: int = Field(default=0, ge=0)
    calibrated_at: datetime = Field(default_factory=utc_now)

    @field_validator("upper_bound")
    @classmethod
    def validate_bounds_order(cls, v: float, info) -> float:
        lower = info.data.get("lower_bound")
        if lower is not None and v < lower:
            raise ValueError("upper_bound must be >= lower_bound")
        return v


def validate_http_url(url: str) -> str:
    """
    Validate URL scheme, host presence, and maximum length (architecture.md §7).
    Full DNS-level SSRF resolution runs in the crawler security layer (F-07).
    """
    cleaned = url.strip()
    if not cleaned:
        raise ValueError("URL cannot be empty")
    if len(cleaned) > 2048:
        raise ValueError("URL exceeds maximum allowed length of 2048 characters")
    parsed = urlparse(cleaned)
    if parsed.scheme.lower() not in ("http", "https"):
        raise ValueError("URL scheme must be http or https")
    if not parsed.netloc:
        raise ValueError("URL must include a valid hostname")
    return cleaned

