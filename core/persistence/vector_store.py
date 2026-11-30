"""
Vector store abstraction for per-audit chunk and sub-question embeddings (architecture.md §5).
Manages collections 'audit_{job_id}_chunks' and 'audit_{job_id}_questions' via ChromaDB
with deterministic NumPy cosine-similarity persistence fallback when ChromaDB is unavailable.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from core.config import get_settings

try:
    import chromadb  # type: ignore

    _CHROMADB_AVAILABLE = True
except ImportError:
    chromadb = None  # type: ignore
    _CHROMADB_AVAILABLE = False


def _sanitize_collection_name(raw_name: str) -> str:
    """Ensure collection name conforms to ChromaDB 3-63 char alphanumeric/underscore rules."""
    cleaned = re.sub(r"[^a-zA-Z0-9_-]", "_", raw_name)
    if len(cleaned) < 3:
        cleaned = f"col_{cleaned}"
    return cleaned[:63]


@dataclass
class VectorSearchHit:
    """Single vector similarity search match."""

    item_id: str
    text: str
    score: float
    metadata: Dict[str, Any] = field(default_factory=dict)


class AuditVectorStore:
    """
    Manages vector collections for audit jobs:
      - audit_{job_id}_chunks
      - audit_{job_id}_questions
    """

    def __init__(
        self,
        persist_dir: Optional[str] = None,
        prefer_chromadb: bool = True,
    ) -> None:
        settings = get_settings()
        self.persist_dir = Path(persist_dir or settings.chroma_persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.using_chromadb = bool(prefer_chromadb and _CHROMADB_AVAILABLE)
        self._chroma_client: Any = None
        self._memory_collections: Dict[str, Dict[str, Dict[str, Any]]] = {}

        if self.using_chromadb and chromadb is not None:
            try:
                self._chroma_client = chromadb.PersistentClient(path=str(self.persist_dir))
            except Exception:
                self.using_chromadb = False
                self._chroma_client = None

    @staticmethod
    def chunk_collection_name(job_id: str) -> str:
        return _sanitize_collection_name(f"audit_{job_id}_chunks")

    @staticmethod
    def question_collection_name(job_id: str) -> str:
        return _sanitize_collection_name(f"audit_{job_id}_questions")

    def _fallback_path(self, collection_name: str) -> Path:
        return self.persist_dir / f"{collection_name}.vectors.json"

    def _load_fallback_collection(self, collection_name: str) -> Dict[str, Dict[str, Any]]:
        if collection_name in self._memory_collections:
            return self._memory_collections[collection_name]
        disk_path = self._fallback_path(collection_name)
        if disk_path.exists():
            try:
                loaded = json.loads(disk_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    self._memory_collections[collection_name] = loaded
                    return loaded
            except (OSError, json.JSONDecodeError):
                pass
        self._memory_collections[collection_name] = {}
        return self._memory_collections[collection_name]

    def _save_fallback_collection(self, collection_name: str) -> None:
        store = self._memory_collections.get(collection_name, {})
        disk_path = self._fallback_path(collection_name)
        disk_path.write_text(json.dumps(store), encoding="utf-8")

    def upsert_records(
        self,
        collection_name: str,
        ids: Sequence[str],
        embeddings: Sequence[Sequence[float]],
        documents: Sequence[str],
        metadatas: Optional[Sequence[Dict[str, Any]]] = None,
    ) -> int:
        """Upsert vectors, documents, and metadata into the named collection."""
        if not ids:
            return 0
        if len(ids) != len(embeddings) or len(ids) != len(documents):
            raise ValueError("ids, embeddings, and documents must have identical lengths.")

        col_name = _sanitize_collection_name(collection_name)
        metas = list(metadatas) if metadatas is not None else [{} for _ in ids]

        if self.using_chromadb and self._chroma_client is not None:
            col = self._chroma_client.get_or_create_collection(
                name=col_name,
                metadata={"hnsw:space": "cosine"},
            )
            sanitized_metas: List[Dict[str, Any]] = []
            for m in metas:
                clean_m: Dict[str, Any] = {}
                for k, v in m.items():
                    if isinstance(v, (str, int, float, bool)):
                        clean_m[k] = v
                    elif v is not None:
                        clean_m[k] = json.dumps(v)
                sanitized_metas.append(clean_m)

            col.upsert(
                ids=list(ids),
                embeddings=[list(map(float, vec)) for vec in embeddings],
                documents=list(documents),
                metadatas=sanitized_metas,
            )
            return len(ids)

        store = self._load_fallback_collection(col_name)
        for item_id, vec, doc, meta in zip(ids, embeddings, documents, metas):
            arr = np.asarray(vec, dtype=np.float32)
            norm = float(np.linalg.norm(arr))
            normalized = (arr / norm).tolist() if norm > 1e-12 else arr.tolist()
            store[item_id] = {
                "id": item_id,
                "embedding": normalized,
                "document": doc,
                "metadata": dict(meta),
            }
        self._save_fallback_collection(col_name)
        return len(ids)

    def upsert_chunks(
        self,
        job_id: str,
        chunk_ids: Sequence[str],
        embeddings: Sequence[Sequence[float]],
        texts: Sequence[str],
        metadatas: Optional[Sequence[Dict[str, Any]]] = None,
    ) -> int:
        """Upsert chunk embeddings into audit_{job_id}_chunks."""
        return self.upsert_records(
            collection_name=self.chunk_collection_name(job_id),
            ids=chunk_ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
        )

    def upsert_questions(
        self,
        job_id: str,
        question_ids: Sequence[str],
        embeddings: Sequence[Sequence[float]],
        questions: Sequence[str],
        metadatas: Optional[Sequence[Dict[str, Any]]] = None,
    ) -> int:
        """Upsert decomposed sub-question embeddings into audit_{job_id}_questions."""
        return self.upsert_records(
            collection_name=self.question_collection_name(job_id),
            ids=question_ids,
            embeddings=embeddings,
            documents=questions,
            metadatas=metadatas,
        )

    def query_collection(
        self,
        collection_name: str,
        query_embedding: Sequence[float],
        top_k: int = 5,
        where_filter: Optional[Dict[str, Any]] = None,
    ) -> List[VectorSearchHit]:
        """Query top_k nearest neighbors by cosine similarity in [0, 1]."""
        col_name = _sanitize_collection_name(collection_name)
        if top_k <= 0:
            return []

        if self.using_chromadb and self._chroma_client is not None:
            try:
                col = self._chroma_client.get_collection(name=col_name)
            except Exception:
                return []
            total = col.count()
            if total == 0:
                return []
            kwargs: Dict[str, Any] = {
                "query_embeddings": [list(map(float, query_embedding))],
                "n_results": min(top_k, total),
            }
            if where_filter:
                kwargs["where"] = where_filter
            res = col.query(**kwargs)
            ids_list = (res.get("ids") or [[]])[0]
            docs_list = (res.get("documents") or [[]])[0]
            dists_list = (res.get("distances") or [[]])[0]
            metas_list = (res.get("metadatas") or [[]])[0]
            hits: List[VectorSearchHit] = []
            for item_id, doc, dist, meta in zip(ids_list, docs_list, dists_list, metas_list):
                cosine_sim = float(np.clip(1.0 - float(dist), 0.0, 1.0))
                hits.append(
                    VectorSearchHit(
                        item_id=str(item_id),
                        text=str(doc or ""),
                        score=cosine_sim,
                        metadata=dict(meta or {}),
                    )
                )
            hits.sort(key=lambda h: h.score, reverse=True)
            return hits

        store = self._load_fallback_collection(col_name)
        if not store:
            return []

        q_arr = np.asarray(query_embedding, dtype=np.float32)
        q_norm = float(np.linalg.norm(q_arr))
        if q_norm > 1e-12:
            q_arr = q_arr / q_norm

        candidates: List[VectorSearchHit] = []
        for item_id, record in store.items():
            meta = record.get("metadata") or {}
            if where_filter:
                if any(meta.get(fk) != fv for fk, fv in where_filter.items()):
                    continue
            vec = np.asarray(record["embedding"], dtype=np.float32)
            if vec.shape != q_arr.shape:
                continue
            raw_cos = float(np.dot(q_arr, vec))
            sim = float(np.clip(raw_cos, 0.0, 1.0))
            candidates.append(
                VectorSearchHit(
                    item_id=item_id,
                    text=str(record.get("document", "")),
                    score=sim,
                    metadata=dict(meta),
                )
            )

        candidates.sort(key=lambda h: h.score, reverse=True)
        return candidates[:top_k]

    def query_chunks(
        self,
        job_id: str,
        query_embedding: Sequence[float],
        top_k: int = 5,
        where_filter: Optional[Dict[str, Any]] = None,
    ) -> List[VectorSearchHit]:
        """Query top_k chunks from audit_{job_id}_chunks."""
        return self.query_collection(
            collection_name=self.chunk_collection_name(job_id),
            query_embedding=query_embedding,
            top_k=top_k,
            where_filter=where_filter,
        )

    def get_collection_count(self, collection_name: str) -> int:
        """Return total number of vectors stored in collection_name."""
        col_name = _sanitize_collection_name(collection_name)
        if self.using_chromadb and self._chroma_client is not None:
            try:
                col = self._chroma_client.get_collection(name=col_name)
                return int(col.count())
            except Exception:
                return 0
        store = self._load_fallback_collection(col_name)
        return len(store)

    def delete_audit_collections(self, job_id: str) -> None:
        """Delete both chunk and question collections for a completed or purged audit job."""
        for col_name in (
            self.chunk_collection_name(job_id),
            self.question_collection_name(job_id),
        ):
            if self.using_chromadb and self._chroma_client is not None:
                try:
                    self._chroma_client.delete_collection(name=col_name)
                except Exception:
                    pass
            self._memory_collections.pop(col_name, None)
            disk_path = self._fallback_path(col_name)
            if disk_path.exists():
                try:
                    disk_path.unlink()
                except OSError:
                    pass

