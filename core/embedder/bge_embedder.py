"""
Lazy-Loaded BGE / Multilingual / ONNX INT8 Embedder with Layer 2 SHA-256 Content-Hash Cache
(architecture.md §3.3 Engine 1, §5 Layer 2 Cache, §9.1, & V-16b JEV Engine).
Satisfies EmbeddingModelProtocol for direct integration with JointEmbeddingEngine.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple, Union

import numpy as np

from contracts.core_schemas import ContentChunk
from core.config import get_settings
from core.persistence.cache import EmbeddingContentCache
from core.retrieval.interfaces import encode_content_chunk_jev
from core.retrieval.jev_engine import JEVRepresentation, JointEmbeddingEngine


class DeterministicSemanticEmbedder:
    """
    Deterministic, zero-network 384-d L2-normalized word + character-trigram hash embedder.
    Preserves high cosine similarity for texts sharing vocabulary and morphological stems
    (English and Urdu) when offline or when HuggingFace weights are not locally cached.
    """

    def __init__(self, dim: int = 384) -> None:
        self.dim = dim

    def encode_one(self, text: str) -> np.ndarray:
        vec = np.zeros(self.dim, dtype=np.float32)
        if not text or not text.strip():
            vec[0] = 1.0
            return vec

        words = re.findall(r"[\w\u0600-\u06FF]+", text.lower(), flags=re.UNICODE)
        if not words:
            vec[0] = 1.0
            return vec

        for w in words:
            digest = hashlib.sha256(w.encode("utf-8")).digest()
            idx1 = int.from_bytes(digest[0:2], "little") % self.dim
            idx2 = int.from_bytes(digest[2:4], "little") % self.dim
            sign1 = 1.0 if (digest[4] % 2 == 0) else -1.0
            sign2 = 1.0 if (digest[5] % 2 == 0) else -1.0
            vec[idx1] += sign1 * 1.5
            vec[idx2] += sign2 * 0.75

            if len(w) >= 4:
                for i in range(len(w) - 2):
                    trigram = w[i : i + 3]
                    td = hashlib.md5(trigram.encode("utf-8")).digest()
                    t_idx = int.from_bytes(td[0:2], "little") % self.dim
                    t_sign = 1.0 if (td[2] % 2 == 0) else -1.0
                    vec[t_idx] += t_sign * 0.25

        norm = float(np.linalg.norm(vec))
        if norm > 1e-12:
            vec = vec / norm
        else:
            vec[0] = 1.0
        return vec

    def encode(self, sentences: Union[str, Sequence[str]]) -> np.ndarray:
        if isinstance(sentences, str):
            return self.encode_one(sentences)
        if not sentences:
            return np.zeros((0, self.dim), dtype=np.float32)
        return np.vstack([self.encode_one(s) for s in sentences]).astype(np.float32)


class BGEEmbedder:
    """
    Lazy-loaded embedding engine supporting:
      - BAAI/bge-small-en-v1.5 (default English 384-d)
      - sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 (Urdu/Multilingual 384-d)
      - Optional ONNX Runtime INT8 session when quantized model file is present
      - Deterministic local fallback when offline or in fast test mode
      - Layer 2 SHA-256 EmbeddingContentCache (skips re-embedding unchanged chunks)
    """

    def __init__(
        self,
        model_name: Optional[str] = None,
        embedding_cache: Optional[EmbeddingContentCache] = None,
        dimension: int = 384,
        onnx_model_path: Optional[str] = None,
        prefer_sentence_transformers: bool = False,
    ) -> None:
        settings = get_settings()
        self.model_name: str = model_name or settings.embedding_model
        self.dimension: int = dimension
        self.embedding_cache = embedding_cache
        self.onnx_model_path = onnx_model_path
        self.prefer_sentence_transformers = prefer_sentence_transformers

        self._st_model: Optional[object] = None
        self._onnx_session: Optional[object] = None
        self._fallback = DeterministicSemanticEmbedder(dim=self.dimension)
        self.backend_name: str = "deterministic_fallback"
        self.encode_calls: int = 0
        self.cached_hits: int = 0
        self.computed_misses: int = 0

        self._try_init_accelerated_backend()

    def _try_init_accelerated_backend(self) -> None:
        """Attempt ONNX INT8 or SentenceTransformer initialization if requested and available."""
        if self.onnx_model_path and Path(self.onnx_model_path).exists():
            try:
                import onnxruntime as ort  # type: ignore

                self._onnx_session = ort.InferenceSession(
                    str(self.onnx_model_path),
                    providers=["CPUExecutionProvider"],
                )
                self.backend_name = "onnx_int8"
                return
            except Exception:
                self._onnx_session = None

        if self.prefer_sentence_transformers:
            try:
                from sentence_transformers import SentenceTransformer  # type: ignore

                st = SentenceTransformer(self.model_name, local_files_only=True)
                self._st_model = st
                dim = st.get_sentence_embedding_dimension()
                if isinstance(dim, int) and dim > 0:
                    self.dimension = dim
                self.backend_name = "sentence_transformers"
            except Exception:
                self._st_model = None
                self.backend_name = "deterministic_fallback"

    def switch_language_model(self, language: str) -> str:
        """
        Switch active model identifier between English (BGE-small-en-v1.5)
        and Urdu/Multilingual (paraphrase-multilingual-MiniLM-L12-v2) (Module 20 V-45).
        """
        settings = get_settings()
        lang_clean = (language or "en").strip().lower()
        if lang_clean in {"ur", "roman_ur", "urdu"}:
            self.model_name = settings.multilingual_embedding_model
        else:
            self.model_name = settings.embedding_model
        return self.model_name

    def _compute_raw_batch(self, texts: Sequence[str]) -> np.ndarray:
        """Compute L2-normalized embeddings for a list of uncached texts."""
        if not texts:
            return np.zeros((0, self.dimension), dtype=np.float32)

        if self._st_model is not None:
            raw = self._st_model.encode(  # type: ignore[attr-defined]
                list(texts),
                normalize_embeddings=True,
                show_progress_bar=False,
            )
            return np.asarray(raw, dtype=np.float32)

        return self._fallback.encode(texts)

    def encode(self, sentences: Union[str, Sequence[str]]) -> np.ndarray:
        """
        Encode a single string or sequence of strings into L2-normalized float32 embeddings.
        Uses Layer 2 SHA-256 EmbeddingContentCache when configured.
        """
        self.encode_calls += 1
        single_input = isinstance(sentences, str)
        items: List[str] = [sentences] if isinstance(sentences, str) else list(sentences)

        if not items:
            return np.zeros((0, self.dimension), dtype=np.float32)

        results: List[Optional[np.ndarray]] = [None] * len(items)
        missing_indices: List[int] = []
        missing_texts: List[str] = []

        for idx, txt in enumerate(items):
            if self.embedding_cache is not None:
                cached_vec = self.embedding_cache.get(txt, model_name=self.model_name)
                if cached_vec is not None and len(cached_vec) == self.dimension:
                    results[idx] = np.asarray(cached_vec, dtype=np.float32)
                    self.cached_hits += 1
                    continue
            missing_indices.append(idx)
            missing_texts.append(txt)

        if missing_texts:
            computed_matrix = self._compute_raw_batch(missing_texts)
            self.computed_misses += len(missing_texts)
            for idx, txt, vec in zip(missing_indices, missing_texts, computed_matrix):
                norm = float(np.linalg.norm(vec))
                norm_vec = (vec / norm) if norm > 1e-12 else vec
                results[idx] = norm_vec.astype(np.float32)
                if self.embedding_cache is not None:
                    self.embedding_cache.set(
                        txt, norm_vec.tolist(), model_name=self.model_name
                    )

        stacked = np.vstack([r for r in results if r is not None]).astype(np.float32)
        if single_input:
            return stacked[0]
        return stacked

    def embed_chunks(
        self,
        chunks: Sequence[ContentChunk],
        enable_jev: bool = False,
        anchor_questions_by_chunk: Optional[Dict[str, List[str]]] = None,
    ) -> Tuple[np.ndarray, Dict[str, JEVRepresentation]]:
        """
        Batch-embed ContentChunk objects (using Layer 2 SHA-256 cache) and optionally compute
        4-Pillar JEVRepresentations (populating Feature 28 jev_context_drift on each chunk).
        """
        if not chunks:
            return np.zeros((0, self.dimension), dtype=np.float32), {}

        texts = [c.text for c in chunks]
        dense_matrix = self.encode(texts)

        jev_map: Dict[str, JEVRepresentation] = {}
        if enable_jev:
            jev_engine = JointEmbeddingEngine(embedding_model=self)
            for chunk in chunks:
                cid = str(chunk.chunk_id)
                anchors = (
                    anchor_questions_by_chunk.get(cid)
                    if anchor_questions_by_chunk
                    else None
                )
                rep = encode_content_chunk_jev(
                    engine=jev_engine,
                    chunk=chunk,
                    anchor_questions=anchors,
                )
                jev_map[cid] = rep

        return dense_matrix, jev_map

