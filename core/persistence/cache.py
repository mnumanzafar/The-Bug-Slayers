"""
4-Layer Caching Architecture (architecture.md §5 & §9.1):
  - Layer 1: URL Crawl Cache (7-day TTL, disk JSON)
  - Layer 2: Embedding SHA-256 Content-Hash Cache (Persistent on disk)
  - Layer 3: LLM Response Cache (30-day TTL, keyed by SHA256(model + temp + system + user))
  - Layer 4: Retrieval Result Cache (In-memory thread-safe LRU per audit session)
"""
from __future__ import annotations

import hashlib
import json
import threading
import time
from collections import OrderedDict
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from core.config import get_settings


def sha256_hex(payload: str) -> str:
    """Compute lowercase SHA-256 hex digest of UTF-8 text."""
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class URLCrawlCache:
    """
    Layer 1: URL Crawl Cache (default 7-day TTL).
    Key: canonical URL -> SHA-256 file in {cache_dir}/pages/{hash}.json.
    """

    def __init__(self, cache_dir: Optional[str] = None, ttl_seconds: Optional[int] = None) -> None:
        settings = get_settings()
        base = Path(cache_dir or settings.cache_dir) / "pages"
        base.mkdir(parents=True, exist_ok=True)
        self.base_dir = base
        self.ttl_seconds = (
            ttl_seconds if ttl_seconds is not None else settings.url_cache_ttl_seconds
        )
        self.hits: int = 0
        self.misses: int = 0

    def _entry_path(self, canonical_url: str) -> Path:
        digest = sha256_hex(canonical_url.strip())
        return self.base_dir / f"{digest}.json"

    def get(self, canonical_url: str, now_ts: Optional[float] = None) -> Optional[Dict[str, Any]]:
        path = self._entry_path(canonical_url)
        if not path.exists():
            self.misses += 1
            return None
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            created_at = float(payload.get("cached_at", 0.0))
            current = now_ts if now_ts is not None else time.time()
            if current - created_at > self.ttl_seconds:
                path.unlink(missing_ok=True)
                self.misses += 1
                return None
            self.hits += 1
            return payload.get("data")
        except (OSError, ValueError, json.JSONDecodeError):
            self.misses += 1
            return None

    def set(
        self, canonical_url: str, page_payload: Dict[str, Any], now_ts: Optional[float] = None
    ) -> str:
        path = self._entry_path(canonical_url)
        envelope = {
            "canonical_url": canonical_url.strip(),
            "cached_at": now_ts if now_ts is not None else time.time(),
            "data": page_payload,
        }
        path.write_text(json.dumps(envelope, ensure_ascii=False), encoding="utf-8")
        return path.stem

    def invalidate(self, canonical_url: str) -> bool:
        path = self._entry_path(canonical_url)
        if path.exists():
            path.unlink(missing_ok=True)
            return True
        return False


class EmbeddingContentCache:
    """
    Layer 2: Persistent Content-Hash Embedding Cache (no expiry).
    Key: SHA256(model_name + "::" + chunk_text).
    Re-auditing a page with 90% unchanged chunks only embeds the 10% modified chunks.
    """

    def __init__(self, cache_dir: Optional[str] = None) -> None:
        settings = get_settings()
        base = Path(cache_dir or settings.cache_dir) / "embeddings"
        base.mkdir(parents=True, exist_ok=True)
        self.base_dir = base
        self.hits: int = 0
        self.misses: int = 0

    @staticmethod
    def make_key(text: str, model_name: str = "BAAI/bge-small-en-v1.5") -> str:
        return sha256_hex(f"{model_name.strip()}::{text}")

    def _entry_path(self, key: str) -> Path:
        return self.base_dir / f"{key}.json"

    def get(
        self, text: str, model_name: str = "BAAI/bge-small-en-v1.5"
    ) -> Optional[List[float]]:
        key = self.make_key(text=text, model_name=model_name)
        path = self._entry_path(key)
        if not path.exists():
            self.misses += 1
            return None
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            vec = payload.get("vector")
            if isinstance(vec, list) and vec:
                self.hits += 1
                return [float(x) for x in vec]
        except (OSError, ValueError, json.JSONDecodeError):
            pass
        self.misses += 1
        return None

    def set(
        self,
        text: str,
        vector: Sequence[float],
        model_name: str = "BAAI/bge-small-en-v1.5",
    ) -> str:
        key = self.make_key(text=text, model_name=model_name)
        path = self._entry_path(key)
        payload = {
            "key": key,
            "model_name": model_name,
            "content_hash": sha256_hex(text),
            "cached_at": time.time(),
            "vector": [float(x) for x in vector],
        }
        path.write_text(json.dumps(payload), encoding="utf-8")
        return key


class LLMResponseCache:
    """
    Layer 3: LLM Response Cache (default 30-day TTL).
    Key: SHA256(model_name + "::" + temperature + "::" + system_prompt + "::" + user_prompt).
    """

    def __init__(self, cache_dir: Optional[str] = None, ttl_seconds: Optional[int] = None) -> None:
        settings = get_settings()
        base = Path(cache_dir or settings.cache_dir) / "llm"
        base.mkdir(parents=True, exist_ok=True)
        self.base_dir = base
        self.ttl_seconds = (
            ttl_seconds if ttl_seconds is not None else settings.llm_cache_ttl_seconds
        )
        self.hits: int = 0
        self.misses: int = 0

    @staticmethod
    def make_key(
        model_name: str,
        user_prompt: str,
        system_prompt: str = "",
        temperature: float = 0.0,
    ) -> str:
        raw = f"{model_name.strip()}::{temperature:.4f}::{system_prompt.strip()}::{user_prompt.strip()}"
        return sha256_hex(raw)

    def _entry_path(self, key: str) -> Path:
        return self.base_dir / f"{key}.json"

    def get(
        self,
        model_name: str,
        user_prompt: str,
        system_prompt: str = "",
        temperature: float = 0.0,
        now_ts: Optional[float] = None,
    ) -> Optional[Any]:
        key = self.make_key(
            model_name=model_name,
            user_prompt=user_prompt,
            system_prompt=system_prompt,
            temperature=temperature,
        )
        path = self._entry_path(key)
        if not path.exists():
            self.misses += 1
            return None
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            cached_at = float(payload.get("cached_at", 0.0))
            current = now_ts if now_ts is not None else time.time()
            if current - cached_at > self.ttl_seconds:
                path.unlink(missing_ok=True)
                self.misses += 1
                return None
            self.hits += 1
            return payload.get("response")
        except (OSError, ValueError, json.JSONDecodeError):
            self.misses += 1
            return None

    def set(
        self,
        model_name: str,
        user_prompt: str,
        response: Any,
        system_prompt: str = "",
        temperature: float = 0.0,
        now_ts: Optional[float] = None,
    ) -> str:
        key = self.make_key(
            model_name=model_name,
            user_prompt=user_prompt,
            system_prompt=system_prompt,
            temperature=temperature,
        )
        path = self._entry_path(key)
        envelope = {
            "key": key,
            "model_name": model_name,
            "temperature": temperature,
            "cached_at": now_ts if now_ts is not None else time.time(),
            "response": response,
        }
        path.write_text(json.dumps(envelope, ensure_ascii=False), encoding="utf-8")
        return key


class RetrievalResultLRUCache:
    """
    Layer 4: In-Memory Thread-Safe LRU Retrieval Result Cache (per audit session).
    Key: SHA256(job_id + "::" + method + "::" + top_k + "::" + query_text).
    """

    def __init__(self, maxsize: Optional[int] = None) -> None:
        settings = get_settings()
        self.maxsize: int = maxsize if maxsize is not None else settings.retrieval_lru_maxsize
        self._store: "OrderedDict[str, Any]" = OrderedDict()
        self._lock = threading.Lock()
        self.hits: int = 0
        self.misses: int = 0

    @staticmethod
    def make_key(job_id: str, method: str, top_k: int, query_text: str) -> str:
        return sha256_hex(f"{job_id}::{method}::{top_k}::{query_text.strip()}")

    def get(self, job_id: str, method: str, top_k: int, query_text: str) -> Optional[Any]:
        key = self.make_key(job_id=job_id, method=method, top_k=top_k, query_text=query_text)
        with self._lock:
            if key not in self._store:
                self.misses += 1
                return None
            self._store.move_to_end(key)
            self.hits += 1
            return self._store[key]

    def set(self, job_id: str, method: str, top_k: int, query_text: str, results: Any) -> str:
        key = self.make_key(job_id=job_id, method=method, top_k=top_k, query_text=query_text)
        with self._lock:
            if key in self._store:
                self._store.move_to_end(key)
            self._store[key] = results
            while len(self._store) > self.maxsize:
                self._store.popitem(last=False)
        return key

    def clear_job(self, job_id: str) -> None:
        """Clear all cached retrieval results when a job finishes."""
        with self._lock:
            self._store.clear()


class MultiLayerCacheManager:
    """Unified facade over all 4 caching layers with telemetry metrics."""

    def __init__(
        self,
        cache_dir: Optional[str] = None,
        url_ttl_seconds: Optional[int] = None,
        llm_ttl_seconds: Optional[int] = None,
        retrieval_lru_maxsize: Optional[int] = None,
    ) -> None:
        self.url_cache = URLCrawlCache(cache_dir=cache_dir, ttl_seconds=url_ttl_seconds)
        self.embedding_cache = EmbeddingContentCache(cache_dir=cache_dir)
        self.llm_cache = LLMResponseCache(cache_dir=cache_dir, ttl_seconds=llm_ttl_seconds)
        self.retrieval_cache = RetrievalResultLRUCache(maxsize=retrieval_lru_maxsize)

    def stats(self) -> Dict[str, Dict[str, int]]:
        """Return hit/miss counts across all 4 cache layers."""
        return {
            "layer1_url_crawl": {"hits": self.url_cache.hits, "misses": self.url_cache.misses},
            "layer2_embedding": {
                "hits": self.embedding_cache.hits,
                "misses": self.embedding_cache.misses,
            },
            "layer3_llm_response": {"hits": self.llm_cache.hits, "misses": self.llm_cache.misses},
            "layer4_retrieval_lru": {
                "hits": self.retrieval_cache.hits,
                "misses": self.retrieval_cache.misses,
            },
        }

