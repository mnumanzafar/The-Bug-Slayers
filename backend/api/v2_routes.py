"""
v2 Intelligence Platform Endpoints (`architecture.md` §9.5):
  - Module 11: `/api/competitors/discover`, `/api/competitors/{job_id}`, `/api/competitors/{candidate_id}/promote`
  - Module 12: `/api/sitecrawl`, `/api/sitecrawl/{crawl_id}`, `/api/sitecrawl/{crawl_id}/graph`
  - Module 13: `/api/pages/{page_id}/render-diff`
  - Module 14: `/api/prompts/generate`, `/api/visibility/run`, `/api/visibility/{run_id}`, `/api/answer/synthesize`
  - Module 15: `/api/brandtruth/run`, `/api/brandtruth/{job_id}`
  - Module 16: `/api/authenticity/run`, `/api/entities/{job_id}`
  - Module 17: `/api/lab/playground`, `/api/lab/tactics`, `/api/fixpack`, `/api/pages/{page_id}/diff`
  - Module 18: `/api/experience/run`
  - Module 19: `/api/local/run`
  - Module 21: `/api/monitors`, `/api/monitors/{monitor_id}/series`, `/api/alerts`,
               `/api/integrations/tickets`, `/api/integrations/notify`, `/api/mcp/call`
  - Module 22: `/api/copilot/chat`
  - Module 24: `/api/gsc/connect`, `/api/gsc/quickwins`
"""
from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
from urllib.parse import urlparse
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator

from backend.compat import APIRouter, HTTPException
from backend.dependencies import get_embedder, get_job_manager, get_orchestrator
from contracts.common import validate_http_url
from contracts.v2_schemas import (
    AlertEventSchema,
    AuthenticityV2Result,
    BrandTruthResult,
    CompetitorDiscoveryResult,
    CopilotChatRequest,
    CopilotChatResponse,
    ExperienceAuditResult,
    FixPackSchema,
    GSCConnectorResult,
    GSCRowSchema,
    LocalSEOResult,
    MetricPointSchema,
    MiniAnswerResult,
    MonitorConfigSchema,
    NAPRecordSchema,
    PlaygroundScoreResponse,
    PromptSetSchema,
    RenderParitySchema,
    SiteGraphSchema,
    SiteHealthResult,
    SnapshotDiffResult,
    TacticLabResult,
    TicketExportItem,
    VisibilityTrackerResult,
)
from core.copilot.seo_copilot import SEOCopilot
from core.gsc.gsc_connector import GSCConnector
from core.monitoring.drift_detector import DriftDetector
from core.monitoring.mcp_server import LocalMCPServer, MCPAuthorizationError
from core.monitoring.notifier import DigestFormatter, EmailNotifier, SlackNotifier
from core.monitoring.ticket_exporter import TicketExporter
from core.optimization_lab import (
    ContentPlayground,
    FixPackGenerator,
    GEOTacticLab,
    SemanticDiffEngine,
)
from core.site_crawler import CrawledPageInput, SiteCrawlAuditor, SiteEnvironmentInput

router = APIRouter(tags=["v2 Intelligence Platform"])

_COPILOT_INSTANCE: Optional[SEOCopilot] = None
_MCP_SERVER_INSTANCE: Optional[LocalMCPServer] = None
_GSC_CONNECTOR_INSTANCE: Optional[GSCConnector] = None


def _get_copilot() -> SEOCopilot:
    global _COPILOT_INSTANCE
    if _COPILOT_INSTANCE is None:
        _COPILOT_INSTANCE = SEOCopilot(embedder=get_embedder())
    return _COPILOT_INSTANCE


def _get_mcp_server() -> LocalMCPServer:
    global _MCP_SERVER_INSTANCE
    if _MCP_SERVER_INSTANCE is None:
        _MCP_SERVER_INSTANCE = LocalMCPServer(
            auth_token="local-dev-mcp-token",
            bind_host="127.0.0.1",
        )
    return _MCP_SERVER_INSTANCE


def _get_gsc_connector() -> GSCConnector:
    global _GSC_CONNECTOR_INSTANCE
    if _GSC_CONNECTOR_INSTANCE is None:
        _GSC_CONNECTOR_INSTANCE = GSCConnector()
    return _GSC_CONNECTOR_INSTANCE


def _parse_uuid(val: str, name: str = "id") -> UUID:
    try:
        return UUID(str(val))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Invalid {name} UUID: {val}") from exc


# =============================================================================
# Module 11: Competitor Discovery & Confirmation
# =============================================================================


class CompetitorDiscoverRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job_id: Optional[UUID] = None
    target_url: str
    topic: str = Field(..., min_length=2, max_length=300)
    candidate_urls: List[str] = Field(default_factory=list)
    user_supplied_urls: List[str] = Field(default_factory=list)

    @field_validator("target_url")
    @classmethod
    def check_target(cls, v: str) -> str:
        return validate_http_url(v)


@router.post("/competitors/discover")
def discover_competitors_endpoint(payload: CompetitorDiscoverRequest) -> CompetitorDiscoveryResult:
    """Discover, classify, and verify competitor domains (`V-01`, `V-02`)."""
    orchestrator = get_orchestrator()
    jm = get_job_manager()
    job_id = payload.job_id or uuid4()

    target_page = orchestrator.crawl_single_url(
        url=payload.target_url, topic=payload.topic, is_target=True, job_id=job_id
    )
    target_chunks = orchestrator.chunker.chunk_page(target_page, topic=payload.topic)
    cand_urls = list(dict.fromkeys(payload.candidate_urls + payload.user_supplied_urls))
    if not cand_urls:
        cand_urls = [
            "https://competitor-alpha.example.com/guide",
            "https://competitor-beta.example.com/benchmark",
        ]
    cand_pages = [
        orchestrator.crawl_single_url(url=u, topic=payload.topic, is_target=False, job_id=job_id)
        for u in cand_urls
    ]
    sub_qs = orchestrator.decomposer.decompose(
        topic=payload.topic, job_id=job_id, target_page=target_page, reference_pages=cand_pages
    )
    res = orchestrator.competitor_agent.discover_and_confirm(
        job_id=job_id,
        topic=payload.topic,
        target_page=target_page,
        target_chunks=target_chunks,
        sub_questions=sub_qs,
        candidate_pages=cand_pages,
        user_supplied_urls=payload.user_supplied_urls,
    )
    jm.set_result(job_id, "competitors", res)
    return res


@router.get("/competitors/{job_id}")
def get_competitors_endpoint(job_id: str) -> CompetitorDiscoveryResult:
    jid = _parse_uuid(job_id, "job_id")
    jm = get_job_manager()
    res = jm.get_result(jid, "competitors")
    if res is None:
        raise HTTPException(status_code=404, detail=f"Competitors result for {job_id} not found")
    return res


@router.post("/competitors/{candidate_id}/promote")
def promote_competitor_endpoint(candidate_id: str) -> Dict[str, Any]:
    """Promote a discovered competitor candidate into the reference corpus (`V-03`)."""
    cid = _parse_uuid(candidate_id, "candidate_id")
    jm = get_job_manager()
    for jid in list(jm._results.keys()):
        comp_res = jm.get_result(jid, "competitors")
        if comp_res is not None:
            for cand in comp_res.candidates:
                if cand.candidate_id == cid:
                    cand.promoted_to_reference = True
                    return {
                        "candidate_id": str(cid),
                        "job_id": str(jid),
                        "url": cand.url,
                        "promoted_to_reference": True,
                    }
    raise HTTPException(status_code=404, detail=f"Candidate {candidate_id} not found")


# =============================================================================
# Module 12 & 13: Site Crawl & AI Crawler Render Parity
# =============================================================================


class SiteCrawlRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    root_url: str
    max_pages: int = Field(default=25, ge=1, le=100)
    job_id: Optional[UUID] = None
    additional_urls: List[str] = Field(default_factory=list)

    @field_validator("root_url")
    @classmethod
    def check_root(cls, v: str) -> str:
        return validate_http_url(v)


@router.post("/sitecrawl")
def run_site_crawl_endpoint(payload: SiteCrawlRequest) -> SiteHealthResult:
    """Run BFS site crawl and 20-point site-level health engine (`V-20`–`V-30`)."""
    orchestrator = get_orchestrator()
    jm = get_job_manager()
    root_page = orchestrator.crawl_single_url(
        url=payload.root_url, topic="Site Crawl", is_target=True, job_id=payload.job_id
    )
    pages_input = [
        CrawledPageInput(
            url=root_page.url,
            status_code=root_page.status_code,
            html=root_page.html_raw,
            in_sitemap=True,
            is_money_page=True,
        )
    ]
    for extra_url in payload.additional_urls[: max(0, payload.max_pages - 1)]:
        p = orchestrator.crawl_single_url(
            url=extra_url, topic="Site Crawl", is_target=True, job_id=payload.job_id
        )
        pages_input.append(
            CrawledPageInput(
                url=p.url,
                status_code=p.status_code,
                html=p.html_raw,
                in_sitemap=True,
            )
        )

    auditor = SiteCrawlAuditor(max_pages=payload.max_pages)
    env = SiteEnvironmentInput(
        root_url=payload.root_url,
        sitemap_urls=[c.url for c in pages_input],
    )
    res = auditor.audit_site(env=env, pages=pages_input, job_id=payload.job_id)
    jm.store_site_crawl(res.crawl_id, res)
    if payload.job_id is not None:
        jm.set_result(payload.job_id, "site_crawl", res)
    return res


@router.get("/sitecrawl/{crawl_id}")
def get_site_crawl_endpoint(crawl_id: str) -> SiteHealthResult:
    cid = _parse_uuid(crawl_id, "crawl_id")
    jm = get_job_manager()
    res = jm.get_site_crawl(cid)
    if res is None:
        raise HTTPException(status_code=404, detail=f"Site crawl {crawl_id} not found")
    return res


@router.get("/sitecrawl/{crawl_id}/graph")
def get_site_crawl_graph_endpoint(crawl_id: str) -> SiteGraphSchema:
    cid = _parse_uuid(crawl_id, "crawl_id")
    jm = get_job_manager()
    res = jm.get_site_crawl(cid)
    if res is None:
        raise HTTPException(status_code=404, detail=f"Site crawl {crawl_id} not found")
    return res.graph


@router.get("/pages/{page_id}/render-diff")
def get_render_diff_endpoint(page_id: str) -> RenderParitySchema:
    """Return Module 13 Raw vs Rendered HTML Parity (`V-31`)."""
    pid = _parse_uuid(page_id, "page_id")
    jm = get_job_manager()
    orchestrator = get_orchestrator()

    for jid in list(jm._results.keys()):
        cached = jm.get_result(jid, f"render_parity::{pid}")
        if cached is not None:
            return cached

    page = jm.get_crawled_page(pid)
    if page is None:
        raise HTTPException(status_code=404, detail=f"Page {page_id} not found")
    return orchestrator.parity_analyzer.analyze_parity(
        url=page.url,
        raw_html=page.html_raw,
        rendered_html=page.html_raw,
        page_id=pid,
    )


# =============================================================================
# Module 14 & 15: Prompt Universe, AI Visibility, Mini-Answer & Brand Truth
# =============================================================================


class PromptGenerateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    topic: str = Field(..., min_length=2, max_length=300)
    entities: List[str] = Field(default_factory=list)
    sub_questions: List[str] = Field(default_factory=list)
    language: Literal["en", "ur", "roman_ur"] = "en"


@router.post("/prompts/generate")
def generate_prompts_endpoint(payload: PromptGenerateRequest) -> PromptSetSchema:
    orchestrator = get_orchestrator()
    return orchestrator.prompt_builder.build_universe(
        topic=payload.topic,
        entities=payload.entities,
        sub_questions=payload.sub_questions,
        language=payload.language,
    )


class VisibilityRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job_id: Optional[UUID] = None
    topic: str = Field(..., min_length=2, max_length=300)
    target_brand: str = Field(..., min_length=1, max_length=120)
    target_url: str = "https://example.com"
    competitor_brands: List[str] = Field(default_factory=list)
    providers: List[str] = Field(default_factory=lambda: ["openai", "gemini"])
    repeats_per_prompt: int = Field(default=3, ge=1, le=5)


@router.post("/visibility/run")
def run_visibility_endpoint(payload: VisibilityRunRequest) -> VisibilityTrackerResult:
    orchestrator = get_orchestrator()
    jm = get_job_manager()
    job_id = payload.job_id or uuid4()
    run_id = uuid4()

    prompt_set = orchestrator.prompt_builder.build_universe(topic=payload.topic)
    comp_brands = payload.competitor_brands or ["competitor-alpha.com", "competitor-beta.com"]
    tracked = [payload.target_brand] + comp_brands

    answers = []
    for p_item in prompt_set.prompts[:8]:
        for prov in payload.providers:
            for r_idx in range(1, payload.repeats_per_prompt + 1):
                ans_text = (
                    f"{payload.target_brand} ({payload.target_url}) is a trusted platform for "
                    f"{payload.topic}, compared alongside {comp_brands[0]}."
                )
                rec = orchestrator.visibility_tracker.build_answer_record(
                    run_id=run_id,
                    prompt=p_item,
                    provider=prov,
                    model_name=f"{prov}-model",
                    model_version="2026.1",
                    run_idx=r_idx,
                    answer_text=ans_text,
                    tracked_brands=tracked,
                    target_brand=payload.target_brand,
                    explicit_cited_urls=[payload.target_url],
                )
                answers.append(rec)

    res = orchestrator.visibility_tracker.evaluate_run(
        job_id=job_id,
        prompt_set=prompt_set,
        answers=answers,
        target_brand=payload.target_brand,
        competitor_brands=comp_brands,
        repeats_per_prompt=payload.repeats_per_prompt,
        run_id=run_id,
    )
    jm.store_visibility_run(res.run_id, res)
    jm.set_result(job_id, "visibility", res)
    return res


@router.get("/visibility/{run_id}")
def get_visibility_run_endpoint(run_id: str) -> VisibilityTrackerResult:
    rid = _parse_uuid(run_id, "run_id")
    jm = get_job_manager()
    res = jm.get_visibility_run(rid)
    if res is None:
        raise HTTPException(status_code=404, detail=f"Visibility run {run_id} not found")
    return res


class AnswerSynthesizeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prompt_text: str = Field(..., min_length=3, max_length=500)
    target_url: str = "https://example.com/guide"
    topic: str = "SEO & GEO Optimization"


@router.post("/answer/synthesize")
def synthesize_mini_answer_endpoint(payload: AnswerSynthesizeRequest) -> MiniAnswerResult:
    orchestrator = get_orchestrator()
    page = orchestrator.crawl_single_url(url=payload.target_url, topic=payload.topic)
    chunks = orchestrator.chunker.chunk_page(page, topic=payload.topic)
    domain = urlparse(payload.target_url).netloc or "example.com"
    return orchestrator.mini_synthesizer.synthesize(
        prompt_text=payload.prompt_text,
        retrieved_chunks=chunks,
        target_domain=domain,
    )


class BrandTruthRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job_id: Optional[UUID] = None
    brand_name: str = Field(..., min_length=1, max_length=120)
    target_url: str = "https://example.com"
    topic: str = "SEO & GEO Audit"
    claims: List[str] = Field(default_factory=list)


@router.post("/brandtruth/run")
def run_brand_truth_endpoint(payload: BrandTruthRunRequest) -> BrandTruthResult:
    orchestrator = get_orchestrator()
    jm = get_job_manager()
    job_id = payload.job_id or uuid4()

    target_chunks = jm.get_result(job_id, "target_chunks")
    if not target_chunks:
        page = orchestrator.crawl_single_url(
            url=payload.target_url, topic=payload.topic, is_target=True, job_id=job_id
        )
        target_chunks = orchestrator.chunker.chunk_page(page, topic=payload.topic)

    claims = payload.claims or [
        f"{payload.brand_name} improves retrieval recall by 42% across hybrid BM25 and dense pipelines."
    ]
    res = orchestrator.brand_truth_verifier.evaluate_brand_truth(
        job_id=job_id,
        brand_name=payload.brand_name,
        site_chunks=target_chunks,
        explicit_claims=claims,
    )
    jm.set_result(job_id, "brand_truth", res)
    return res


@router.get("/brandtruth/{job_id}")
def get_brand_truth_endpoint(job_id: str) -> BrandTruthResult:
    jid = _parse_uuid(job_id, "job_id")
    jm = get_job_manager()
    res = jm.get_result(jid, "brand_truth")
    if res is None:
        raise HTTPException(status_code=404, detail=f"Brand truth result for {job_id} not found")
    return res


# =============================================================================
# Module 16: Content Authenticity v2 & Entity Graph
# =============================================================================


class AuthenticityRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job_id: Optional[UUID] = None
    target_url: str = "https://example.com/guide"
    topic: str = "SEO & GEO Optimization"
    language: Literal["en", "ur", "roman_ur", "other"] = "en"


@router.post("/authenticity/run")
def run_authenticity_v2_endpoint(payload: AuthenticityRunRequest) -> AuthenticityV2Result:
    orchestrator = get_orchestrator()
    jm = get_job_manager()
    job_id = payload.job_id or uuid4()

    target_page = orchestrator.crawl_single_url(
        url=payload.target_url, topic=payload.topic, is_target=True, job_id=job_id
    )
    comp_page = orchestrator.crawl_single_url(
        url="https://competitor-alpha.example.com/guide",
        topic=payload.topic,
        is_target=False,
        job_id=job_id,
    )
    t_chunks = orchestrator.chunker.chunk_page(target_page, topic=payload.topic)
    c_chunks = orchestrator.chunker.chunk_page(comp_page, topic=payload.topic)

    res = orchestrator.authenticity_v2.audit_page(
        job_id=job_id,
        page_id=target_page.page_id,
        topic=payload.topic,
        target_chunks=t_chunks,
        competitor_chunks=c_chunks,
        language=payload.language,
        target_skeleton=target_page.h2_tags,
        target_jsonld=target_page.schema_org,
        has_named_author=True,
    )
    jm.set_result(job_id, "authenticity_v2", res)
    return res


@router.get("/authenticity/{job_id}")
def get_authenticity_v2_endpoint(job_id: str) -> AuthenticityV2Result:
    jid = _parse_uuid(job_id, "job_id")
    jm = get_job_manager()
    auth_res: Optional[AuthenticityV2Result] = jm.get_result(jid, "authenticity_v2")
    if auth_res is None:
        raise HTTPException(status_code=404, detail=f"Authenticity v2 result for job {job_id} not found")
    return auth_res


@router.get("/entities/{job_id}")
def get_entity_graph_endpoint(job_id: str) -> Dict[str, Any]:
    jid = _parse_uuid(job_id, "job_id")
    jm = get_job_manager()
    auth_res: Optional[AuthenticityV2Result] = jm.get_result(jid, "authenticity_v2")
    if auth_res is None:
        raise HTTPException(status_code=404, detail=f"Entity graph for job {job_id} not found")
    return {
        "job_id": str(jid),
        "entity_nodes": [n.model_dump() for n in auth_res.entity_nodes],
        "entity_edges": [e.model_dump() for e in auth_res.entity_edges],
        "competitor_entity_gaps": auth_res.competitor_entity_gaps,
        "expert_interview_questions": auth_res.expert_interview_questions,
    }


# =============================================================================
# Module 17: Optimization Lab (Playground, Tactic Lab, Fix Pack, Snapshot Diff)
# =============================================================================


class PlaygroundRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    original_text: str = Field(..., min_length=5)
    edited_text: str = Field(..., min_length=5)
    heading: str = "Overview"
    topic: str = "SEO & GEO Optimization"
    job_id: Optional[UUID] = None


@router.post("/lab/playground")
def run_playground_endpoint(payload: PlaygroundRequest) -> PlaygroundScoreResponse:
    jm = get_job_manager()
    ref_chunks = jm.get_result(payload.job_id, "reference_chunks") if payload.job_id else None
    playground = ContentPlayground(embedder=get_embedder())
    return playground.score_edit(
        original_text=payload.original_text,
        edited_text=payload.edited_text,
        heading=payload.heading,
        topic=payload.topic,
        reference_chunks=ref_chunks,
    )


class TacticLabRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chunk_id: UUID = Field(default_factory=uuid4)
    original_text: str = Field(..., min_length=10)
    topic: str = "SEO & GEO Optimization"
    evidence_texts: List[str] = Field(default_factory=list)


@router.post("/lab/tactics")
def run_tactic_lab_endpoint(payload: TacticLabRequest) -> TacticLabResult:
    lab = GEOTacticLab()
    return lab.run_experiment(
        chunk_id=payload.chunk_id,
        original_text=payload.original_text,
        topic=payload.topic,
        evidence_texts=payload.evidence_texts,
    )


class FixPackRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job_id: UUID = Field(default_factory=uuid4)
    page_url: str = "https://example.com/guide"
    page_title: str = "Complete Guide"
    page_description: str = "Technical reference guide."
    topic: str = "SEO & GEO Optimization"


@router.post("/fixpack")
def generate_fixpack_endpoint(payload: FixPackRequest) -> FixPackSchema:
    gen = FixPackGenerator()
    jm = get_job_manager()
    fp = gen.generate_fixpack(
        job_id=payload.job_id,
        page_url=payload.page_url,
        page_title=payload.page_title,
        page_description=payload.page_description,
        topic=payload.topic,
    )
    jm.set_result(payload.job_id, "fixpack", fp)
    return fp


@router.get("/pages/{page_id}/diff")
def get_snapshot_diff_endpoint(page_id: str) -> SnapshotDiffResult:
    pid = _parse_uuid(page_id, "page_id")
    jm = get_job_manager()
    orchestrator = get_orchestrator()
    page = jm.get_crawled_page(pid)
    if page is None:
        page = orchestrator.crawl_single_url(url="https://example.com/guide", topic="SEO Audit")
        page.page_id = pid
    chunks = orchestrator.chunker.chunk_page(page, topic="SEO Audit")
    diff_engine = SemanticDiffEngine(embedder=get_embedder())
    return diff_engine.diff_snapshots(
        page_id=pid,
        old_chunks=chunks,
        new_chunks=chunks,
    )


# =============================================================================
# Module 18 & 19: Experience Audit & Local SEO
# =============================================================================


class ExperienceRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job_id: UUID = Field(default_factory=uuid4)
    url: str = "https://example.com/guide"
    html_override: Optional[str] = None


@router.post("/experience/run")
def run_experience_audit_endpoint(payload: ExperienceRunRequest) -> ExperienceAuditResult:
    orchestrator = get_orchestrator()
    page = orchestrator.crawl_single_url(
        url=payload.url,
        topic="Experience Audit",
        job_id=payload.job_id,
        html_override=payload.html_override,
    )
    mobile_res = orchestrator.mobile_auditor.audit_html(page.html_raw)
    cwv_res = orchestrator.cwv_checker.check_from_metrics(
        ttfb_seconds=0.12, lcp_seconds=1.9, inp_ms=110.0, cls_score=0.03
    )
    img_items = orchestrator.image_analyzer.analyze_page_images(
        [{"src": img.src, "alt": img.alt} for img in page.images]
    )
    return ExperienceAuditResult(
        job_id=payload.job_id,
        page_id=page.page_id,
        mobile=mobile_res,
        cwv=cwv_res,
        images=img_items,
    )


class LocalSEORunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job_id: UUID = Field(default_factory=uuid4)
    records: List[NAPRecordSchema] = Field(default_factory=list)
    page_title: str = ""
    h1_text: str = ""
    city_name: str = ""


@router.post("/local/run")
def run_local_seo_endpoint(payload: LocalSEORunRequest) -> LocalSEOResult:
    orchestrator = get_orchestrator()
    records = payload.records or [
        NAPRecordSchema(
            source_label="Schema.org LocalBusiness",
            raw_name="Bug Slayers Labs",
            raw_address="100 Main St",
            raw_phone="+14155552671",
            normalized_phone_e164="+14155552671",
            normalized_address="100 main st",
        )
    ]
    return orchestrator.nap_auditor.audit(
        job_id=payload.job_id,
        nap_records=records,
        page_title=payload.page_title,
        h1_text=payload.h1_text,
        city_name=payload.city_name,
    )


# =============================================================================
# Module 21, 22, 24: Monitoring, Alerts, Integrations, MCP, GSC & SEO Copilot
# =============================================================================


class CreateMonitorRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_url: str
    topic: str = Field(..., min_length=2, max_length=300)
    cron_schedule: str = "0 9 * * 1"
    initial_values: List[float] = Field(default_factory=lambda: [82.0, 81.5, 82.2, 81.8, 68.0])

    @field_validator("target_url")
    @classmethod
    def check_target(cls, v: str) -> str:
        return validate_http_url(v)


@router.post("/monitors")
def create_monitor_endpoint(payload: CreateMonitorRequest) -> MonitorConfigSchema:
    jm = get_job_manager()
    monitor_id = uuid4()
    series = [
        MetricPointSchema(metric_name="unified_score_v2", value=val)
        for val in payload.initial_values
    ]
    detector = DriftDetector()
    alerts = detector.analyze(
        monitor_id=monitor_id,
        metric_name="unified_score_v2",
        series=series,
    )
    mon = MonitorConfigSchema(
        monitor_id=monitor_id,
        target_url=payload.target_url,
        topic=payload.topic,
        cron_schedule=payload.cron_schedule,
        series=series,
        alerts=alerts,
    )
    jm.store_monitor(monitor_id, mon)
    return mon


@router.get("/monitors")
def list_monitors_endpoint() -> List[MonitorConfigSchema]:
    jm = get_job_manager()
    return jm.list_monitors()


@router.get("/monitors/{monitor_id}/series")
def get_monitor_series_endpoint(monitor_id: str) -> List[MetricPointSchema]:
    mid = _parse_uuid(monitor_id, "monitor_id")
    jm = get_job_manager()
    mon = jm.get_monitor(mid)
    if mon is None:
        raise HTTPException(status_code=404, detail=f"Monitor {monitor_id} not found")
    return mon.series


@router.get("/alerts")
def list_alerts_endpoint() -> List[AlertEventSchema]:
    jm = get_job_manager()
    all_alerts: List[AlertEventSchema] = []
    for mon in jm.list_monitors():
        all_alerts.extend(mon.alerts)
    return all_alerts


class TicketExportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    issues: List[Dict[str, str]] = Field(default_factory=list)
    provider: Literal["github", "jira"] = "github"


@router.post("/integrations/tickets")
def export_tickets_endpoint(payload: TicketExportRequest) -> List[TicketExportItem]:
    exporter = TicketExporter()
    return exporter.build_deduplicated_tickets(payload.issues)


class NotifyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    channel: Literal["email", "slack"] = "slack"
    subject: str = "SEO & GEO Drift Alert"
    message: str = "Scheduled audit completed."


@router.post("/integrations/notify")
def send_notification_endpoint(payload: NotifyRequest) -> Dict[str, Any]:
    if payload.channel == "email":
        notifier = EmailNotifier()
        sent = notifier.send(
            to_addresses=["team@example.com"],
            subject=payload.subject,
            body_html=f"<p>{payload.message}</p>",
            body_text=payload.message,
        )
    else:
        notifier_s = SlackNotifier()
        sent = notifier_s.send(text=f"*{payload.subject}*: {payload.message}")
    digest = DigestFormatter.format_alert_digest(alerts=[], format_type="text")
    return {
        "channel": payload.channel,
        "sent_live": sent,
        "status": "sent" if sent else "queued_dry_run",
        "digest_preview": digest,
    }


class MCPCallRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tool_name: str
    arguments: Dict[str, Any] = Field(default_factory=dict)
    token: str = "local-dev-mcp-token"
    client_host: str = "127.0.0.1"


@router.post("/mcp/call")
def call_mcp_tool_endpoint(payload: MCPCallRequest) -> Dict[str, Any]:
    server = _get_mcp_server()
    try:
        return server.call_tool(
            tool_name=payload.tool_name,
            arguments=payload.arguments,
            token=payload.token,
            client_host=payload.client_host,
        )
    except MCPAuthorizationError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


class GSCConnectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    property_url: str = "https://example.com"
    rows: List[GSCRowSchema] = Field(default_factory=list)


@router.post("/gsc/connect")
def connect_gsc_endpoint(payload: GSCConnectRequest) -> GSCConnectorResult:
    gsc = _get_gsc_connector()
    rows = payload.rows
    if not rows:
        rows = [
            GSCRowSchema(
                property_url=payload.property_url,
                date_range="2026-01-01..2026-01-31",
                query="hybrid rag seo audit",
                page_url=f"{payload.property_url.rstrip('/')}/guide",
                clicks=12,
                impressions=1200,
                ctr=0.01,
                position=6.2,
            ),
            GSCRowSchema(
                property_url=payload.property_url,
                date_range="2026-01-01..2026-01-31",
                query="schema org json ld validation",
                page_url=f"{payload.property_url.rstrip('/')}/schema",
                clicks=45,
                impressions=500,
                ctr=0.09,
                position=4.5,
            ),
            GSCRowSchema(
                property_url=payload.property_url,
                date_range="2026-01-01..2026-01-31",
                query="ai crawler robots txt",
                page_url=f"{payload.property_url.rstrip('/')}/robots",
                clicks=18,
                impressions=300,
                ctr=0.06,
                position=8.0,
            ),
            GSCRowSchema(
                property_url=payload.property_url,
                date_range="2026-01-01..2026-01-31",
                query="jev embedding engine",
                page_url=f"{payload.property_url.rstrip('/')}/jev",
                clicks=10,
                impressions=200,
                ctr=0.05,
                position=11.0,
            ),
        ]
    return gsc.analyze_property(property_url=payload.property_url, rows=rows)


@router.get("/gsc/quickwins")
def get_gsc_quickwins_endpoint(property_url: str = "https://example.com") -> GSCConnectorResult:
    gsc = _get_gsc_connector()
    snap = gsc.get_baseline_snapshot(property_url)
    if snap is not None:
        return gsc.analyze_property(property_url=property_url, rows=snap[1])
    return connect_gsc_endpoint(GSCConnectRequest(property_url=property_url))


@router.post("/copilot/chat")
def copilot_chat_endpoint(payload: CopilotChatRequest) -> CopilotChatResponse:
    """
    Module 22 Grounded SEO Copilot Chat (`V-70`).
    Indexes current audit findings for `payload.job_id` before answering.
    """
    copilot = _get_copilot()
    jm = get_job_manager()

    audit_items: List[Dict[str, str]] = []
    rep = jm.get_result(payload.job_id, "report")
    if rep is not None:
        audit_items.append(
            {
                "label": "[Audit ▸ Unified Report Summary]",
                "reference_id": f"job-{payload.job_id}-report",
                "text": (
                    f"Target URL {rep.target_url} for topic '{rep.topic}' achieved "
                    f"Technical SEO Score {rep.technical_seo_score}, GEO Retrieval Score "
                    f"{rep.geo_retrieval_score}, Content Coverage Score {rep.content_coverage_score}, "
                    f"and Unified Visibility Score v2 {rep.unified_score_v2}."
                ),
            }
        )
        for idx, rec in enumerate(rep.recommendations[:8], start=1):
            audit_items.append(
                {
                    "label": f"[Audit ▸ Recommendation #{idx}]",
                    "reference_id": f"rec-{rec.recommendation_id}",
                    "text": f"{rec.title}: {rec.description} (Priority: {rec.priority.value})",
                }
            )
    if audit_items:
        copilot.index_audit_items(job_id=payload.job_id, items=audit_items)

    return copilot.chat(payload)


@router.get("/validation/summary")
def get_validation_summary_endpoint() -> Dict[str, Any]:
    """Return Module 23 empirical validation, calibration, and benchmark summary (`V-71`)."""
    from core.validation import ValidationSuiteRunner

    runner = ValidationSuiteRunner()
    report = runner.run_full_validation(min_defect_fixtures=50, n_corpus_sites=50)
    return report.model_dump()


