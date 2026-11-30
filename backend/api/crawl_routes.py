"""
Single-Page Crawl Endpoints (`architecture.md` §5.2):
  - `POST /api/crawl`     -> Crawl and extract a single URL (`PageData`)
  - `GET /api/crawl/{id}` -> Retrieve crawled `PageData` by `page_id`
"""
from __future__ import annotations

from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from backend.compat import APIRouter, HTTPException
from backend.dependencies import get_job_manager, get_orchestrator
from contracts.common import validate_http_url
from contracts.core_schemas import PageData

router = APIRouter(tags=["Crawl"])


class SingleCrawlRequest(BaseModel):
    """Input payload for `POST /api/crawl`."""

    model_config = ConfigDict(extra="forbid")

    url: str
    topic: str = Field(default="SEO & GEO Audit", min_length=2, max_length=300)
    is_target: bool = True
    html_override: Optional[str] = None

    @field_validator("url")
    @classmethod
    def check_url(cls, v: str) -> str:
        return validate_http_url(v)


@router.post("/crawl")
def crawl_page_endpoint(payload: SingleCrawlRequest) -> PageData:
    """Crawl or extract a single URL and store the resulting `PageData`."""
    orchestrator = get_orchestrator()
    page = orchestrator.crawl_single_url(
        url=payload.url,
        topic=payload.topic,
        is_target=payload.is_target,
        html_override=payload.html_override,
    )
    return page


@router.get("/crawl/{id}")
def get_crawled_page_endpoint(id: str) -> PageData:
    """Retrieve a previously crawled `PageData` by `page_id`."""
    try:
        pid = UUID(str(id))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Invalid page_id UUID: {id}") from exc

    jm = get_job_manager()
    page = jm.get_crawled_page(pid)
    if page is None:
        raise HTTPException(status_code=404, detail=f"Crawled page {id} not found")
    return page

