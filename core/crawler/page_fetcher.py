"""
Ethical Webpage Fetcher (Module 0 — httpx sync & async + SSRF redirect guard + Playwright SPA fallback + Layer 1 Cache).
Enforces:
  - Pre-request and per-redirect SSRF validation (F-07)
  - Per-domain rate limiting (default 1 req/sec)
  - Streaming response size cap (default 5 MB)
  - Exponential backoff retries (default 3 retries)
  - robots.txt compliance check
  - Playwright JS-rendering fallback when static word count < 50
"""
from __future__ import annotations

import asyncio
import threading
import time
from dataclasses import dataclass, field
from typing import Awaitable, Callable, Dict, List, Optional, Tuple, Union
from urllib.parse import urlparse
from uuid import UUID

import httpx

from contracts.core_schemas import PageData
from core.config import get_settings
from core.crawler.canonical import normalize_url
from core.crawler.html_cleaner import HTMLCleaner
from core.crawler.robots_checker import ParsedRobotsPolicy, RobotsTxtChecker
from core.crawler.ssrf_guard import SSRFGuard, SSRFViolationError
from core.persistence.cache import URLCrawlCache


class CrawlBlockedByRobotsError(PermissionError):
    """Raised when target URL is disallowed by the site's robots.txt policy."""


class ResponseTooLargeError(ValueError):
    """Raised when an HTTP response body exceeds max_response_bytes (5 MB)."""


@dataclass
class FetchArtifacts:
    """Complete result of fetching a URL including PageData, redirect chain, and robots/llms.txt metadata."""

    page_data: PageData
    redirect_chain: List[Tuple[str, int]] = field(default_factory=list)
    used_playwright_fallback: bool = False
    robots_policy: Optional[ParsedRobotsPolicy] = None


class PageFetcher:
    """
    HTTP fetcher (both synchronous and asynchronous) with strict SSRF protection on every redirect hop,
    5 MB streaming body limit, per-domain rate limiting, Layer 1 URL cache,
    and optional Playwright headless fallback for JS-heavy SPAs.
    """

    def __init__(
        self,
        ssrf_guard: Optional[SSRFGuard] = None,
        html_cleaner: Optional[HTMLCleaner] = None,
        robots_checker: Optional[RobotsTxtChecker] = None,
        url_cache: Optional[URLCrawlCache] = None,
        transport: Optional[Union[httpx.BaseTransport, httpx.AsyncBaseTransport]] = None,
        js_renderer: Optional[
            Union[Callable[[str], Optional[str]], Callable[[str], Awaitable[Optional[str]]]]
        ] = None,
        user_agent: Optional[str] = None,
        timeout_sec: Optional[float] = None,
        max_retries: Optional[int] = None,
        max_response_bytes: Optional[int] = None,
        max_redirects: Optional[int] = None,
        rate_limit_rps: Optional[float] = None,
        respect_robots_txt: bool = True,
        enable_playwright_fallback: bool = True,
        spa_min_word_threshold: int = 50,
    ) -> None:
        settings = get_settings()
        self.user_agent = user_agent or settings.crawl_user_agent
        self.timeout_sec = float(
            timeout_sec if timeout_sec is not None else settings.crawl_timeout_sec
        )
        self.max_retries = (
            max_retries if max_retries is not None else settings.crawl_max_retries
        )
        self.max_response_bytes = (
            max_response_bytes
            if max_response_bytes is not None
            else settings.crawl_max_response_bytes
        )
        self.max_redirects = (
            max_redirects if max_redirects is not None else settings.crawl_max_redirects
        )
        self.rate_limit_rps = float(
            rate_limit_rps if rate_limit_rps is not None else settings.crawl_rate_limit_rps
        )
        self.respect_robots_txt = respect_robots_txt
        self.enable_playwright_fallback = enable_playwright_fallback
        self.spa_min_word_threshold = spa_min_word_threshold

        self.ssrf_guard = ssrf_guard or SSRFGuard(
            enabled=settings.ssrf_protection_enabled,
            max_redirects=self.max_redirects,
        )
        self.html_cleaner = html_cleaner or HTMLCleaner()
        self.robots_checker = robots_checker or RobotsTxtChecker(user_agent=self.user_agent)
        self.url_cache = url_cache
        self.transport = transport
        self.js_renderer = js_renderer

        self._domain_last_request_ts: Dict[str, float] = {}
        self._sync_lock = threading.Lock()
        self._robots_raw_cache: Dict[str, Tuple[Optional[str], int]] = {}

    def _enforce_rate_limit_sync(self, url: str) -> None:
        """Ensure at most rate_limit_rps requests per second to the same domain (synchronous)."""
        if self.rate_limit_rps <= 0:
            return
        domain = (urlparse(url).hostname or "").lower()
        if not domain:
            return
        min_interval = 1.0 / self.rate_limit_rps
        with self._sync_lock:
            now = time.monotonic()
            last_ts = self._domain_last_request_ts.get(domain)
            if last_ts is not None:
                elapsed = now - last_ts
                if elapsed < min_interval:
                    time.sleep(min_interval - elapsed)
            self._domain_last_request_ts[domain] = time.monotonic()

    async def _enforce_rate_limit_async(self, url: str) -> None:
        """Ensure at most rate_limit_rps requests per second to the same domain (asynchronous)."""
        if self.rate_limit_rps <= 0:
            return
        domain = (urlparse(url).hostname or "").lower()
        if not domain:
            return
        min_interval = 1.0 / self.rate_limit_rps
        with self._sync_lock:
            now = time.monotonic()
            last_ts = self._domain_last_request_ts.get(domain)
            wait_sec = 0.0
            if last_ts is not None:
                elapsed = now - last_ts
                if elapsed < min_interval:
                    wait_sec = min_interval - elapsed
            self._domain_last_request_ts[domain] = now + wait_sec
        if wait_sec > 0:
            await asyncio.sleep(wait_sec)

    def _get_streaming_bytes_sync(
        self, client: httpx.Client, url: str
    ) -> Tuple[int, Dict[str, str], bytes]:
        """Perform a single non-redirecting sync GET request with strict max_response_bytes enforcement."""
        self._enforce_rate_limit_sync(url)
        with client.stream("GET", url) as response:
            status = int(response.status_code)
            headers = {k.lower(): v for k, v in response.headers.items()}

            content_length_str = headers.get("content-length")
            if content_length_str and content_length_str.isdigit():
                if int(content_length_str) > self.max_response_bytes:
                    raise ResponseTooLargeError(
                        f"Content-Length ({content_length_str} bytes) exceeds limit ({self.max_response_bytes} bytes)."
                    )

            chunks: List[bytes] = []
            total_bytes = 0
            for chunk in response.iter_bytes():
                total_bytes += len(chunk)
                if total_bytes > self.max_response_bytes:
                    raise ResponseTooLargeError(
                        f"Response stream exceeded maximum allowed size ({self.max_response_bytes} bytes)."
                    )
                chunks.append(chunk)

            return status, headers, b"".join(chunks)

    async def _get_streaming_bytes_async(
        self, client: httpx.AsyncClient, url: str
    ) -> Tuple[int, Dict[str, str], bytes]:
        """Perform a single non-redirecting async GET request with strict max_response_bytes enforcement."""
        await self._enforce_rate_limit_async(url)
        async with client.stream("GET", url) as response:
            status = int(response.status_code)
            headers = {k.lower(): v for k, v in response.headers.items()}

            content_length_str = headers.get("content-length")
            if content_length_str and content_length_str.isdigit():
                if int(content_length_str) > self.max_response_bytes:
                    raise ResponseTooLargeError(
                        f"Content-Length ({content_length_str} bytes) exceeds limit ({self.max_response_bytes} bytes)."
                    )

            chunks: List[bytes] = []
            total_bytes = 0
            async for chunk in response.aiter_bytes():
                total_bytes += len(chunk)
                if total_bytes > self.max_response_bytes:
                    raise ResponseTooLargeError(
                        f"Response stream exceeded maximum allowed size ({self.max_response_bytes} bytes)."
                    )
                chunks.append(chunk)

            return status, headers, b"".join(chunks)

    def _fetch_with_validated_redirects_sync(
        self, client: httpx.Client, start_url: str
    ) -> Tuple[str, int, Dict[str, str], bytes, List[Tuple[str, int]]]:
        """Follow HTTP redirects manually up to self.max_redirects, validating every hop via SSRFGuard."""
        current_url = self.ssrf_guard.validate_url(start_url, resolve_dns=True)
        redirect_chain: List[Tuple[str, int]] = []
        visited_in_chain = {current_url}

        for hop in range(self.max_redirects + 1):
            status, headers, body = self._get_streaming_bytes_sync(client, current_url)
            if status in {301, 302, 303, 307, 308}:
                redirect_chain.append((current_url, status))
                location = headers.get("location", "")
                next_url = self.ssrf_guard.validate_redirect_hop(
                    current_url=current_url,
                    location_header=location,
                    hop_index=hop + 1,
                    resolve_dns=True,
                )
                if next_url in visited_in_chain:
                    raise SSRFViolationError(
                        f"Redirect loop detected at '{next_url}' after {hop + 1} hops."
                    )
                visited_in_chain.add(next_url)
                current_url = next_url
                continue

            return current_url, status, headers, body, redirect_chain

        raise SSRFViolationError(
            f"Redirect chain exceeded maximum allowed hops ({self.max_redirects})."
        )

    async def _fetch_with_validated_redirects_async(
        self, client: httpx.AsyncClient, start_url: str
    ) -> Tuple[str, int, Dict[str, str], bytes, List[Tuple[str, int]]]:
        """Follow HTTP redirects manually up to self.max_redirects (async), validating every hop via SSRFGuard."""
        current_url = self.ssrf_guard.validate_url(start_url, resolve_dns=True)
        redirect_chain: List[Tuple[str, int]] = []
        visited_in_chain = {current_url}

        for hop in range(self.max_redirects + 1):
            status, headers, body = await self._get_streaming_bytes_async(client, current_url)
            if status in {301, 302, 303, 307, 308}:
                redirect_chain.append((current_url, status))
                location = headers.get("location", "")
                next_url = self.ssrf_guard.validate_redirect_hop(
                    current_url=current_url,
                    location_header=location,
                    hop_index=hop + 1,
                    resolve_dns=True,
                )
                if next_url in visited_in_chain:
                    raise SSRFViolationError(
                        f"Redirect loop detected at '{next_url}' after {hop + 1} hops."
                    )
                visited_in_chain.add(next_url)
                current_url = next_url
                continue

            return current_url, status, headers, body, redirect_chain

        raise SSRFViolationError(
            f"Redirect chain exceeded maximum allowed hops ({self.max_redirects})."
        )

    def fetch_robots_policy_sync(
        self, client: httpx.Client, target_url: str
    ) -> ParsedRobotsPolicy:
        """Fetch and cache the domain's raw robots.txt, then evaluate policy for target_url (synchronous)."""
        robots_url = self.robots_checker.build_robots_url(target_url)
        if robots_url in self._robots_raw_cache:
            raw_txt, status = self._robots_raw_cache[robots_url]
            return self.robots_checker.parse_robots_txt(
                target_url=target_url,
                raw_robots_txt=raw_txt,
                status_code=status,
            )

        try:
            self.ssrf_guard.validate_url(robots_url, resolve_dns=True)
            _, status, _, body, _ = self._fetch_with_validated_redirects_sync(client, robots_url)
            raw_txt = body.decode("utf-8", errors="replace") if status < 400 else None
        except SSRFViolationError:
            raise
        except Exception:
            raw_txt = None
            status = 404

        self._robots_raw_cache[robots_url] = (raw_txt, status)
        return self.robots_checker.parse_robots_txt(
            target_url=target_url,
            raw_robots_txt=raw_txt,
            status_code=status,
        )

    async def fetch_robots_policy(
        self, client: httpx.AsyncClient, target_url: str
    ) -> ParsedRobotsPolicy:
        """Fetch and cache the domain's raw robots.txt, then evaluate policy for target_url (asynchronous)."""
        robots_url = self.robots_checker.build_robots_url(target_url)
        if robots_url in self._robots_raw_cache:
            raw_txt, status = self._robots_raw_cache[robots_url]
            return self.robots_checker.parse_robots_txt(
                target_url=target_url,
                raw_robots_txt=raw_txt,
                status_code=status,
            )

        try:
            self.ssrf_guard.validate_url(robots_url, resolve_dns=True)
            _, status, _, body, _ = await self._fetch_with_validated_redirects_async(
                client, robots_url
            )
            raw_txt = body.decode("utf-8", errors="replace") if status < 400 else None
        except SSRFViolationError:
            raise
        except Exception:
            raw_txt = None
            status = 404

        self._robots_raw_cache[robots_url] = (raw_txt, status)
        return self.robots_checker.parse_robots_txt(
            target_url=target_url,
            raw_robots_txt=raw_txt,
            status_code=status,
        )

    @staticmethod
    def _default_playwright_render_sync(url: str) -> Optional[str]:
        """Attempt headless Chromium rendering via Playwright sync API if installed."""
        try:
            from playwright.sync_api import sync_playwright  # type: ignore
        except ImportError:
            return None

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                try:
                    page = browser.new_page()
                    page.goto(url, wait_until="networkidle", timeout=15000)
                    return page.content()
                finally:
                    browser.close()
        except Exception:
            return None

    @staticmethod
    async def _default_playwright_render_async(url: str) -> Optional[str]:
        """Attempt headless Chromium rendering via Playwright async API if installed."""
        try:
            from playwright.async_api import async_playwright  # type: ignore
        except ImportError:
            return None

        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                try:
                    page = await browser.new_page()
                    await page.goto(url, wait_until="networkidle", timeout=15000)
                    return await page.content()
                finally:
                    await browser.close()
        except Exception:
            return None

    def fetch_page_sync(
        self,
        url: str,
        job_id: Optional[UUID] = None,
        is_target: bool = True,
        owner_id: str = "local_user",
        bypass_cache: bool = False,
    ) -> FetchArtifacts:
        """
        Synchronous page fetch pipeline: SSRF validation -> Layer 1 Cache -> robots.txt ->
        HTTP stream with redirect validation -> HTMLCleaner -> SPA fallback.
        """
        validated_url = self.ssrf_guard.validate_url(url, resolve_dns=True)
        norm_url = normalize_url(validated_url)

        if self.url_cache is not None and not bypass_cache:
            cached_dict = self.url_cache.get(norm_url)
            if cached_dict is not None:
                cached_page = PageData.model_validate(cached_dict)
                cached_page = cached_page.model_copy(
                    update={
                        "cached": True,
                        "job_id": job_id,
                        "is_target": is_target,
                        "owner_id": owner_id,
                    }
                )
                return FetchArtifacts(page_data=cached_page)

        client_kwargs: Dict[str, object] = {
            "timeout": httpx.Timeout(self.timeout_sec),
            "follow_redirects": False,
            "headers": {
                "User-Agent": self.user_agent,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9,ur;q=0.8",
            },
        }
        if isinstance(self.transport, httpx.BaseTransport):
            client_kwargs["transport"] = self.transport

        with httpx.Client(**client_kwargs) as client:  # type: ignore[arg-type]
            robots_policy = self.fetch_robots_policy_sync(client, validated_url)
            if self.respect_robots_txt and not robots_policy.target_allowed:
                raise CrawlBlockedByRobotsError(
                    f"Crawling '{validated_url}' is disallowed by {robots_policy.robots_url}."
                )

            last_exc: Optional[Exception] = None
            final_url = validated_url
            status_code = 500
            headers: Dict[str, str] = {}
            raw_bytes = b""
            redirect_chain: List[Tuple[str, int]] = []
            elapsed_ms = 0

            for attempt in range(self.max_retries + 1):
                t0 = time.perf_counter()
                try:
                    (
                        final_url,
                        status_code,
                        headers,
                        raw_bytes,
                        redirect_chain,
                    ) = self._fetch_with_validated_redirects_sync(client, validated_url)
                    elapsed_ms = int((time.perf_counter() - t0) * 1000)
                    if status_code >= 500 and attempt < self.max_retries:
                        time.sleep(0.1 * (2**attempt))
                        continue
                    last_exc = None
                    break
                except (SSRFViolationError, ResponseTooLargeError, CrawlBlockedByRobotsError):
                    raise
                except Exception as exc:
                    last_exc = exc
                    if attempt < self.max_retries:
                        time.sleep(0.1 * (2**attempt))
                    else:
                        raise

            if last_exc is not None:
                raise last_exc

        raw_html = raw_bytes.decode("utf-8", errors="replace")
        content_type = headers.get("content-type", "text/html; charset=utf-8")

        page_data = self.html_cleaner.parse_page(
            url=validated_url,
            final_url=final_url,
            raw_html=raw_html,
            status_code=status_code,
            content_type=content_type,
            response_time_ms=elapsed_ms,
            headers=headers,
            job_id=job_id,
            is_target=is_target,
            cached=False,
            owner_id=owner_id,
        )

        used_playwright = False
        if (
            self.enable_playwright_fallback
            and status_code == 200
            and page_data.word_count < self.spa_min_word_threshold
        ):
            rendered_html: Optional[str] = None
            if self.js_renderer is not None:
                res = self.js_renderer(final_url)
                if isinstance(res, str) or res is None:
                    rendered_html = res
            else:
                rendered_html = self._default_playwright_render_sync(final_url)

            if rendered_html and rendered_html.strip():
                rendered_page = self.html_cleaner.parse_page(
                    url=validated_url,
                    final_url=final_url,
                    raw_html=rendered_html,
                    status_code=status_code,
                    content_type=content_type,
                    response_time_ms=elapsed_ms,
                    headers=headers,
                    job_id=job_id,
                    page_id=page_data.page_id,
                    is_target=is_target,
                    cached=False,
                    owner_id=owner_id,
                )
                if rendered_page.word_count > page_data.word_count:
                    page_data = rendered_page
                    used_playwright = True

        if self.url_cache is not None and status_code == 200:
            self.url_cache.set(norm_url, page_data.model_dump(mode="json"))

        return FetchArtifacts(
            page_data=page_data,
            redirect_chain=redirect_chain,
            used_playwright_fallback=used_playwright,
            robots_policy=robots_policy,
        )

    async def fetch_page(
        self,
        url: str,
        job_id: Optional[UUID] = None,
        is_target: bool = True,
        owner_id: str = "local_user",
        bypass_cache: bool = False,
    ) -> FetchArtifacts:
        """
        Asynchronous page fetch pipeline for FastAPI & AuditOrchestrator.
        """
        validated_url = self.ssrf_guard.validate_url(url, resolve_dns=True)
        norm_url = normalize_url(validated_url)

        if self.url_cache is not None and not bypass_cache:
            cached_dict = self.url_cache.get(norm_url)
            if cached_dict is not None:
                cached_page = PageData.model_validate(cached_dict)
                cached_page = cached_page.model_copy(
                    update={
                        "cached": True,
                        "job_id": job_id,
                        "is_target": is_target,
                        "owner_id": owner_id,
                    }
                )
                return FetchArtifacts(page_data=cached_page)

        client_kwargs: Dict[str, object] = {
            "timeout": httpx.Timeout(self.timeout_sec),
            "follow_redirects": False,
            "headers": {
                "User-Agent": self.user_agent,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9,ur;q=0.8",
            },
        }
        if isinstance(self.transport, httpx.AsyncBaseTransport):
            client_kwargs["transport"] = self.transport

        async with httpx.AsyncClient(**client_kwargs) as client:  # type: ignore[arg-type]
            robots_policy = await self.fetch_robots_policy(client, validated_url)
            if self.respect_robots_txt and not robots_policy.target_allowed:
                raise CrawlBlockedByRobotsError(
                    f"Crawling '{validated_url}' is disallowed by {robots_policy.robots_url}."
                )

            last_exc: Optional[Exception] = None
            final_url = validated_url
            status_code = 500
            headers: Dict[str, str] = {}
            raw_bytes = b""
            redirect_chain: List[Tuple[str, int]] = []
            elapsed_ms = 0

            for attempt in range(self.max_retries + 1):
                t0 = time.perf_counter()
                try:
                    (
                        final_url,
                        status_code,
                        headers,
                        raw_bytes,
                        redirect_chain,
                    ) = await self._fetch_with_validated_redirects_async(client, validated_url)
                    elapsed_ms = int((time.perf_counter() - t0) * 1000)
                    if status_code >= 500 and attempt < self.max_retries:
                        await asyncio.sleep(0.2 * (2**attempt))
                        continue
                    last_exc = None
                    break
                except (SSRFViolationError, ResponseTooLargeError, CrawlBlockedByRobotsError):
                    raise
                except Exception as exc:
                    last_exc = exc
                    if attempt < self.max_retries:
                        await asyncio.sleep(0.2 * (2**attempt))
                    else:
                        raise

            if last_exc is not None:
                raise last_exc

        raw_html = raw_bytes.decode("utf-8", errors="replace")
        content_type = headers.get("content-type", "text/html; charset=utf-8")

        page_data = self.html_cleaner.parse_page(
            url=validated_url,
            final_url=final_url,
            raw_html=raw_html,
            status_code=status_code,
            content_type=content_type,
            response_time_ms=elapsed_ms,
            headers=headers,
            job_id=job_id,
            is_target=is_target,
            cached=False,
            owner_id=owner_id,
        )

        used_playwright = False
        if (
            self.enable_playwright_fallback
            and status_code == 200
            and page_data.word_count < self.spa_min_word_threshold
        ):
            rendered_html = None
            if self.js_renderer is not None:
                maybe_coro = self.js_renderer(final_url)
                if asyncio.iscoroutine(maybe_coro):
                    rendered_html = await maybe_coro
                elif isinstance(maybe_coro, str):
                    rendered_html = maybe_coro
            else:
                rendered_html = await self._default_playwright_render_async(final_url)

            if rendered_html and rendered_html.strip():
                rendered_page = self.html_cleaner.parse_page(
                    url=validated_url,
                    final_url=final_url,
                    raw_html=rendered_html,
                    status_code=status_code,
                    content_type=content_type,
                    response_time_ms=elapsed_ms,
                    headers=headers,
                    job_id=job_id,
                    page_id=page_data.page_id,
                    is_target=is_target,
                    cached=False,
                    owner_id=owner_id,
                )
                if rendered_page.word_count > page_data.word_count:
                    page_data = rendered_page
                    used_playwright = True

        if self.url_cache is not None and status_code == 200:
            self.url_cache.set(norm_url, page_data.model_dump(mode="json"))

        return FetchArtifacts(
            page_data=page_data,
            redirect_chain=redirect_chain,
            used_playwright_fallback=used_playwright,
            robots_policy=robots_policy,
        )
