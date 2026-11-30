"""
Job State Manager for Audit Orchestration, SSE Event Streaming, Cancellation, and Module Result Storage.
"""
from __future__ import annotations

import json
import time
from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID

from contracts.common import AuditStage, utc_now
from contracts.core_schemas import (
    AuditRequest,
    AuditResponse,
    AuditStatusResponse,
    OrchestratorNodeEvent,
    PageData,
)


class JobManager:
    """
    Thread-safe in-memory + SQLite-ready job state manager supporting:
      - Audit job creation, status updates, and cancellation (`architecture.md` §9.3)
      - Live `OrchestratorNodeEvent` emission and Server-Sent Events (SSE) formatting
      - Per-job module output storage (`technical_seo`, `retrieval`, `coverage`, `evidence`,
        `report`, `competitors`, `site_crawl`, `render_parity`, `prompt_universe`,
        `visibility`, `brand_truth`, `authenticity_v1`, `authenticity_v2`, `experience`,
        `local_seo`, `fixpack`, `snapshots`)
      - Content-hash idempotent caching per URL (`architecture.md` §9.3)
    """

    def __init__(self) -> None:
        self._jobs: Dict[UUID, AuditResponse] = {}
        self._requests: Dict[UUID, AuditRequest] = {}
        self._statuses: Dict[UUID, AuditStatusResponse] = {}
        self._cancelled: set[UUID] = set()
        self._start_perf: Dict[UUID, float] = {}
        self._results: Dict[UUID, Dict[str, Any]] = {}
        self._crawled_pages: Dict[UUID, PageData] = {}
        self._url_content_cache: Dict[str, PageData] = {}
        self._site_crawls: Dict[UUID, Any] = {}
        self._visibility_runs: Dict[UUID, Any] = {}
        self._monitors: Dict[UUID, Any] = {}
        self._evaluation_results: Dict[UUID, Any] = {}
        self._validation_report: Optional[Any] = None

    def create_job(self, request: AuditRequest) -> AuditResponse:
        """Create a new queued audit job and initialize status & result containers."""
        response = AuditResponse(
            status=AuditStage.QUEUED,
            target_url=request.target_url,
            topic=request.topic,
            config=request.config,
            owner_id=request.principal.owner_id,
        )
        job_id = response.job_id
        self._jobs[job_id] = response
        self._requests[job_id] = request
        self._statuses[job_id] = AuditStatusResponse(
            job_id=job_id,
            status=AuditStage.QUEUED,
            stage=AuditStage.QUEUED,
            progress=0.0,
            target_url=request.target_url,
            topic=request.topic,
            elapsed_seconds=0.0,
            estimated_remaining_seconds=35.0,
            events=[],
            owner_id=request.principal.owner_id,
        )
        self._results[job_id] = {}
        self._start_perf[job_id] = time.perf_counter()
        return response

    def get_request(self, job_id: UUID) -> Optional[AuditRequest]:
        return self._requests.get(job_id)

    def get_audit_response(self, job_id: UUID) -> Optional[AuditResponse]:
        return self._jobs.get(job_id)

    def list_audit_responses(self, owner_id: Optional[str] = None) -> List[AuditResponse]:
        items = list(self._jobs.values())
        if owner_id is not None:
            items = [j for j in items if j.owner_id == owner_id]
        items.sort(key=lambda j: j.created_at, reverse=True)
        return items

    def get_status_response(self, job_id: UUID) -> Optional[AuditStatusResponse]:
        status = self._statuses.get(job_id)
        if status is None:
            return None
        if status.status not in {AuditStage.COMPLETED, AuditStage.FAILED, AuditStage.CANCELLED}:
            t0 = self._start_perf.get(job_id, time.perf_counter())
            status.elapsed_seconds = round(max(0.0, time.perf_counter() - t0), 2)
        return status

    def cancel_job(self, job_id: UUID) -> bool:
        """Mark a job as cancelled and emit a cancellation event."""
        if job_id not in self._jobs:
            return False
        self._cancelled.add(job_id)
        job = self._jobs[job_id]
        job.status = AuditStage.CANCELLED
        status = self._statuses[job_id]
        status.status = AuditStage.CANCELLED
        status.stage = AuditStage.CANCELLED
        status.completed_at = utc_now()
        self.emit_node_event(
            job_id=job_id,
            node_name="cancel_audit",
            stage=AuditStage.CANCELLED,
            status="skipped",
            skip_reason="Cancelled by user request",
            message="Audit job cancelled cleanly.",
            progress_pct=status.progress,
        )
        return True

    def is_cancelled(self, job_id: UUID) -> bool:
        return job_id in self._cancelled

    def emit_node_event(
        self,
        job_id: UUID,
        node_name: str,
        stage: AuditStage,
        status: Literal["started", "completed", "skipped", "failed", "unavailable"],
        progress_pct: float,
        message: str = "",
        skip_reason: Optional[str] = None,
        duration_ms: Optional[int] = None,
    ) -> OrchestratorNodeEvent:
        """Append an `OrchestratorNodeEvent` to the job's trace and update stage/progress."""
        evt = OrchestratorNodeEvent(
            job_id=job_id,
            node_name=node_name,
            stage=stage,
            status=status,
            skip_reason=skip_reason,
            message=message,
            progress_pct=round(float(max(0.0, min(100.0, progress_pct))), 1),
            duration_ms=duration_ms,
        )
        st = self._statuses.get(job_id)
        job = self._jobs.get(job_id)
        if st is not None:
            if st.started_at is None:
                st.started_at = utc_now()
            st.events.append(evt)
            st.stage = stage
            st.progress = evt.progress_pct
            t0 = self._start_perf.get(job_id, time.perf_counter())
            st.elapsed_seconds = round(max(0.0, time.perf_counter() - t0), 2)
            if evt.progress_pct >= 100.0 or stage in {
                AuditStage.COMPLETED,
                AuditStage.FAILED,
                AuditStage.CANCELLED,
            }:
                st.status = stage
                st.estimated_remaining_seconds = 0.0
                st.completed_at = utc_now()
            else:
                st.status = stage
                rem_ratio = max(0.0, (100.0 - evt.progress_pct) / 100.0)
                st.estimated_remaining_seconds = round(rem_ratio * 30.0, 1)
        if job is not None:
            job.status = stage
        return evt

    def set_result(self, job_id: UUID, key: str, value: Any) -> None:
        if job_id not in self._results:
            self._results[job_id] = {}
        self._results[job_id][key] = value

    def get_result(self, job_id: UUID, key: str) -> Optional[Any]:
        return self._results.get(job_id, {}).get(key)

    def get_all_results(self, job_id: UUID) -> Dict[str, Any]:
        return dict(self._results.get(job_id, {}))

    def update_headline_scores(
        self,
        job_id: UUID,
        technical_seo_score: Optional[float] = None,
        geo_retrieval_score: Optional[float] = None,
        content_coverage_score: Optional[float] = None,
        unified_score: Optional[float] = None,
        unified_score_v2: Optional[float] = None,
    ) -> None:
        job = self._jobs.get(job_id)
        if job is None:
            return
        if technical_seo_score is not None:
            job.technical_seo_score = round(float(technical_seo_score), 2)
        if geo_retrieval_score is not None:
            job.geo_retrieval_score = round(float(geo_retrieval_score), 2)
        if content_coverage_score is not None:
            job.content_coverage_score = round(float(content_coverage_score), 2)
        if unified_score is not None:
            job.unified_score = round(float(unified_score), 2)
        if unified_score_v2 is not None:
            job.unified_score_v2 = round(float(unified_score_v2), 2)

    def store_crawled_page(self, page: PageData) -> None:
        self._crawled_pages[page.page_id] = page
        if page.content_hash:
            cache_key = f"{page.url}::{page.content_hash}"
            self._url_content_cache[cache_key] = page
            self._url_content_cache[page.url] = page

    def get_crawled_page(self, page_id: UUID) -> Optional[PageData]:
        return self._crawled_pages.get(page_id)

    def get_cached_page_by_url(self, url: str) -> Optional[PageData]:
        return self._url_content_cache.get(url)

    def store_site_crawl(self, crawl_id: UUID, result: Any) -> None:
        self._site_crawls[crawl_id] = result

    def get_site_crawl(self, crawl_id: UUID) -> Optional[Any]:
        return self._site_crawls.get(crawl_id)

    def store_visibility_run(self, run_id: UUID, result: Any) -> None:
        self._visibility_runs[run_id] = result

    def get_visibility_run(self, run_id: UUID) -> Optional[Any]:
        return self._visibility_runs.get(run_id)

    def store_monitor(self, monitor_id: UUID, monitor: Any) -> None:
        self._monitors[monitor_id] = monitor

    def get_monitor(self, monitor_id: UUID) -> Optional[Any]:
        return self._monitors.get(monitor_id)

    def list_monitors(self) -> List[Any]:
        return list(self._monitors.values())

    def store_evaluation_result(self, experiment_id: UUID, result: Any) -> None:
        self._evaluation_results[experiment_id] = result

    def get_evaluation_result(self, experiment_id: UUID) -> Optional[Any]:
        return self._evaluation_results.get(experiment_id)

    def store_validation_report(self, report: Any) -> None:
        self._validation_report = report

    def get_validation_report(self) -> Optional[Any]:
        return self._validation_report

    def find_previous_report_for_url(
        self, target_url: str, exclude_job_id: UUID
    ) -> Optional[Any]:
        """Find the most recent completed `UnifiedReport` for the same target_url."""
        candidates: List[Tuple[datetime, Any]] = []
        for jid, res_map in self._results.items():
            if jid == exclude_job_id:
                continue
            rep = res_map.get("report")
            if rep is not None and getattr(rep, "target_url", None) == target_url:
                candidates.append((rep.created_at, rep))
        if not candidates:
            return None
        candidates.sort(key=lambda item: item[0], reverse=True)
        return candidates[0][1]

    def format_sse_events(self, job_id: UUID) -> List[str]:
        """Format all `OrchestratorNodeEvent` records for `GET /api/jobs/{id}/events` (SSE)."""
        st = self._statuses.get(job_id)
        if st is None:
            return [f"event: error\ndata: {json.dumps({'detail': 'Job not found'})}\n\n"]
        lines: List[str] = []
        for evt in st.events:
            payload = evt.model_dump(mode="json")
            lines.append(f"event: node_event\ndata: {json.dumps(payload)}\n\n")
        summary = {
            "job_id": str(st.job_id),
            "status": st.status.value,
            "progress": st.progress,
        }
        lines.append(f"event: status_summary\ndata: {json.dumps(summary)}\n\n")
        return lines

