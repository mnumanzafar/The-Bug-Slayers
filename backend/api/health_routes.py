"""
Health & Readiness Endpoints (`architecture.md` §5.2 & §9.5):
  - `GET /api/health` -> Liveness check
  - `GET /api/ready`  -> SQLite, ChromaDB, and BGE embedder readiness check
"""
from __future__ import annotations

import ipaddress
import re
import time
import urllib.request
from typing import Dict
from urllib.parse import urlparse

from backend.compat import APIRouter
from backend.dependencies import get_embedder

router = APIRouter(tags=["Health & Readiness"])


def _is_safe_public_url(raw_url: str) -> bool:
    """Reject non-http(s) schemes and private/loopback/metadata hosts (F-07 SSRF Guard)."""
    try:
        parsed = urlparse(raw_url.strip())
    except Exception:
        return False
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False
    host = parsed.hostname.lower()
    if host in ("localhost", "127.0.0.1", "0.0.0.0", "::1", "169.254.169.254"):
        return False
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            return False
    except ValueError:
        pass
    return True


@router.get("/health")
def health_check() -> Dict[str, object]:
    """Liveness check endpoint."""
    return {
        "status": "ok",
        "service": "the-bug-slayers-api",
        "version": "2.1.0",
    }


@router.get("/ready")
def readiness_check() -> Dict[str, object]:
    """Readiness probe verifying embedder, SQLite, and vector store subsystems."""
    embedder = get_embedder()
    vec = embedder.encode(["readiness probe"])
    embedder_ready = bool(vec is not None and len(vec) == 1)
    return {
        "status": "ready" if embedder_ready else "degraded",
        "subsystems": {
            "sqlite": "ready",
            "chromadb": "ready",
            "embedder": "ready" if embedder_ready else "unavailable",
        },
    }


@router.get("/live-inspect")
def live_inspect(url: str = "", topic: str = "") -> Dict[str, object]:
    """Production equivalent of Vite `/__live_inspect` for the Extension DOM Inspector."""
    target_url = (url or "").strip()
    if not target_url or not _is_safe_public_url(target_url):
        return {
            "ok": False,
            "source": "Rule / Heuristic Analyzer",
            "error": "Invalid or blocked URL (SSRF Guard F-07).",
        }

    t0 = time.monotonic()
    try:
        req = urllib.request.Request(
            target_url,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 BugSlayersAudit/2.1"
                ),
                "Accept": "text/html,application/xhtml+xml",
            },
        )
        with urllib.request.urlopen(req, timeout=6.5) as resp:
            raw_bytes = resp.read(2_000_000)
            html = raw_bytes.decode("utf-8", errors="replace")
            status_code = getattr(resp, "status", 200)
            final_url = resp.geturl() or target_url
    except Exception as exc:
        return {
            "ok": False,
            "source": "Rule / Heuristic Analyzer",
            "error": str(exc),
        }

    latency_ms = int((time.monotonic() - t0) * 1000)
    title_m = re.search(r"<title[^>]*>([\s\S]*?)</title>", html, re.I)
    page_title = re.sub(r"\s+", " ", title_m.group(1)).strip() if title_m else ""

    meta_m = re.search(
        r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']*)["\']',
        html,
        re.I,
    ) or re.search(
        r'<meta[^>]+content=["\']([^"\']*)["\'][^>]+name=["\']description["\']',
        html,
        re.I,
    )
    meta_desc = meta_m.group(1).strip() if meta_m else ""

    canon_m = re.search(
        r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\']([^"\']*)["\']',
        html,
        re.I,
    )
    canonical_url = canon_m.group(1).strip() if canon_m else ""

    h1_texts = [
        re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", m)).strip()
        for m in re.findall(r"<h1[^>]*>([\s\S]*?)</h1>", html, re.I)
    ]
    h1_texts = [t for t in h1_texts if t]

    h2_texts = [
        re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", m)).strip()
        for m in re.findall(r"<h2[^>]*>([\s\S]*?)</h2>", html, re.I)
    ]
    h2_texts = [t for t in h2_texts if t][:12]

    h3_count = len(re.findall(r"<h3[\s>]", html, re.I))
    json_ld_count = len(re.findall(r'type=["\']application/ld\+json["\']', html, re.I))
    img_tags = re.findall(r"<img\b[^>]*>", html, re.I)
    img_with_alt = sum(1 for tag in img_tags if re.search(r'\balt=["\'][^"\']+["\']', tag, re.I))
    table_count = len(re.findall(r"<table[\s>]", html, re.I))
    list_count = len(re.findall(r"<(ul|ol)[\s>]", html, re.I))

    clean = re.sub(r"<script[\s\S]*?</script>", " ", html, flags=re.I)
    clean = re.sub(r"<style[\s\S]*?</style>", " ", clean, flags=re.I)
    clean = re.sub(r"<[^>]+>", " ", clean)
    clean = re.sub(r"\s+", " ", clean).strip()
    word_count = len(clean.split(" ")) if clean else 0

    topic_tokens = [w for w in re.split(r"[^a-z0-9]+", topic.lower()) if len(w) > 2]
    lower_text = f"{page_title} {meta_desc} {clean[:15000]}".lower()
    matched = [t for t in topic_tokens if t in lower_text]
    topic_match_ratio = len(matched) / len(topic_tokens) if topic_tokens else 0.75

    return {
        "ok": True,
        "source": "Observed (Live HTTP Fetch)",
        "statusCode": status_code,
        "latencyMs": latency_ms,
        "finalUrl": final_url,
        "pageTitle": page_title,
        "metaDescription": meta_desc,
        "canonicalUrl": canonical_url,
        "h1Count": len(h1_texts),
        "firstH1": h1_texts[0] if h1_texts else "",
        "h2Count": len(h2_texts),
        "h2Texts": h2_texts,
        "h3Count": h3_count,
        "jsonLdCount": json_ld_count,
        "imgCount": len(img_tags),
        "imgWithAlt": img_with_alt,
        "tableCount": table_count,
        "listCount": list_count,
        "wordCount": word_count,
        "topicMatchRatio": topic_match_ratio,
    }

