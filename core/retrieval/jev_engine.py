# core/retrieval/jev_engine.py
"""
Joint Embedding Vector (JEV) Engine — v2.1

Supports:
  1. Hierarchical Contextual Fusion (Title + Heading Path + Chunk Text + Anchor Qs)
  2. Dense + Learned Sparse + Multi-Vector (ColBERT MaxSim) joint scoring
  3. Cross-Modal Visual-Text JEV (M18 images → M4 RAG)
  4. Sub-Span Evidence Highlighting
  5. Graceful Degradation (BGE-M3 full mode → bge-small-en-v1.5 lite mode)

See methodology.md §1.3D for the mathematical foundations.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import math
import numpy as np


@dataclass
class JEVRepresentation:
    """Holds the Joint Embedding Vector representations for a single Chunk or Query."""
    item_id: str
    dense_vec: np.ndarray                      # Shape: (D,) L2-normalized
    sparse_weights: Dict[str, float]           # Token -> learned/TF-IDF weight
    token_vecs: np.ndarray                     # Shape: (N_tokens, D) L2-normalized for MaxSim
    context_drift_score: float = 0.0           # Feature 28: heading–body coherence
    modality: str = "text"                     # "text" | "visual_ocr"


@dataclass
class JEVScoreResult:
    """Traceable JEV score breakdown for Module 2, Module 3, and Module 4."""
    chunk_id: str
    jev_total_score: float
    dense_score: float
    sparse_score: float
    colbert_maxsim_score: float
    context_drift: float
    best_matching_span: str = ""
    evidence_label: str = "Simulated"          # Matches v2.1 evidence-type convention


class JointEmbeddingEngine:
    """
    Engine 3/4 Extension: Joint Embedding Vector (JEV) Encoder & Tri-Modal Scorer.

    Supports:
      - Hierarchical Context Fusion (Title + Heading Path + Chunk Text + Anchor Qs)
      - Dense + Learned Sparse + Multi-Vector (ColBERT MaxSim) joint scoring
      - Graceful Degradation (BGE-M3 full mode -> bge-small-en-v1.5 lite mode)

    Default weights (configurable, validated in Module 23 §6 ablation grid):
      - Hierarchical fusion: α=0.20 (heading), β=0.65 (body), γ=0.15 (anchor)
      - Tri-Modal scoring: w_dense=0.40, w_sparse=0.20, w_colbert=0.40
    """

    def __init__(
        self,
        embedding_model,
        alpha_heading: float = 0.20,
        beta_body: float = 0.65,
        gamma_anchor: float = 0.15,
        w_dense: float = 0.40,
        w_sparse: float = 0.20,
        w_colbert: float = 0.40,
    ):
        self.model = embedding_model
        self.alpha = alpha_heading
        self.beta = beta_body
        self.gamma = gamma_anchor
        self.w_dense = w_dense
        self.w_sparse = w_sparse
        self.w_colbert = w_colbert

    @staticmethod
    def _l2_normalize(vec: np.ndarray) -> np.ndarray:
        norm = np.linalg.norm(vec, axis=-1, keepdims=True)
        return np.where(norm > 1e-12, vec / norm, vec)

    def encode_chunk_jev(
        self,
        chunk_id: str,
        chunk_text: str,
        heading_path: str = "",
        anchor_questions: Optional[List[str]] = None,
        modality: str = "text",
    ) -> JEVRepresentation:
        """
        Builds a Joint Embedding Vector representation for a content chunk,
        fusing its document hierarchy, body text, and sub-sentence token vectors.

        Implements methodology.md §1.3D Pillar 1 (Hierarchical Contextual Fusion):
          v_JEV(C_i) = L2Norm(α·e(Title⊕HeadingPath) + β·e(ChunkText) + γ·e(Q_anchor))
        """
        # 1. Encode body text
        e_body = self._l2_normalize(np.asarray(self.model.encode(chunk_text), dtype=np.float32))

        # 2. Encode heading ancestry (Title > H1 > H2 > H3)
        if heading_path.strip():
            e_heading = self._l2_normalize(np.asarray(self.model.encode(heading_path), dtype=np.float32))
        else:
            e_heading = e_body

        # 3. Encode hypothetical anchor questions (if available)
        if anchor_questions:
            q_joined = " ; ".join(anchor_questions)
            e_anchor = self._l2_normalize(np.asarray(self.model.encode(q_joined), dtype=np.float32))
            fused_dense = (self.alpha * e_heading) + (self.beta * e_body) + (self.gamma * e_anchor)
        else:
            # Re-normalize weights when no anchor questions are provided
            w_h = self.alpha / (self.alpha + self.beta)
            w_b = self.beta / (self.alpha + self.beta)
            fused_dense = (w_h * e_heading) + (w_b * e_body)

        fused_dense = self._l2_normalize(fused_dense)

        # Feature 28: Context Drift (how well does the heading align with the body?)
        context_drift = float(np.dot(e_body, fused_dense))

        # 4. Multi-vector sentence/clause representations for Late-Interaction MaxSim
        sentences = [s.strip() for s in chunk_text.replace("?", ".").replace("!", ".").split(".") if len(s.strip()) > 10]
        if not sentences:
            sentences = [chunk_text]
        token_vecs = self._l2_normalize(np.asarray(self.model.encode(sentences), dtype=np.float32))
        if token_vecs.ndim == 1:
            token_vecs = token_vecs.reshape(1, -1)

        # 5. Learned Sparse / Lexical saliency weights
        sparse_weights = self._compute_lexical_weights(chunk_text, heading_path)

        return JEVRepresentation(
            item_id=chunk_id,
            dense_vec=fused_dense,
            sparse_weights=sparse_weights,
            token_vecs=token_vecs,
            context_drift_score=context_drift,
            modality=modality,
        )

    def encode_query_jev(self, query_id: str, query_text: str) -> JEVRepresentation:
        """Encodes a query into the same joint space."""
        e_q = self._l2_normalize(np.asarray(self.model.encode(query_text), dtype=np.float32))
        clauses = [c.strip() for c in query_text.split(",") if c.strip()] or [query_text]
        q_vecs = self._l2_normalize(np.asarray(self.model.encode(clauses), dtype=np.float32))
        if q_vecs.ndim == 1:
            q_vecs = q_vecs.reshape(1, -1)

        return JEVRepresentation(
            item_id=query_id,
            dense_vec=e_q,
            sparse_weights=self._compute_lexical_weights(query_text, ""),
            token_vecs=q_vecs,
            context_drift_score=1.0,
        )

    @staticmethod
    def _compute_lexical_weights(text: str, heading_path: str) -> Dict[str, float]:
        """
        Computes normalized lexical salience weights (boosted for heading tokens).
        This is used as the "learned sparse" signal in Pillar 2 when a native
        learned-sparse model (BGE-M3 return_sparse=True) is not available.
        """
        tokens = [t.lower().strip(".,?:;!()[]{}\"'") for t in text.split() if len(t) > 2]
        heading_tokens = {t.lower().strip(".,?:;!()[]{}\"'") for t in heading_path.split() if len(t) > 2}
        if not tokens:
            return {}
        counts: Dict[str, float] = {}
        for t in tokens:
            boost = 1.5 if t in heading_tokens else 1.0
            counts[t] = counts.get(t, 0.0) + boost
        norm = math.sqrt(sum(v * v for v in counts.values())) or 1.0
        return {k: v / norm for k, v in counts.items()}

    def score_pair(
        self,
        query_jev: JEVRepresentation,
        chunk_jev: JEVRepresentation,
        chunk_sentences: Optional[List[str]] = None,
    ) -> JEVScoreResult:
        """
        Computes the Tri-Modal JEV Score (methodology.md §1.3D Pillar 2):
          S_JEV = w_dense * S_dense + w_sparse * S_sparse + w_colbert * S_MaxSim

        Also extracts the best-matching sub-span for Module 4 RAG Evidence
        highlighting (Pillar 4).
        """
        # 1. Dense Cosine Similarity
        s_dense = float(np.clip(np.dot(query_jev.dense_vec, chunk_jev.dense_vec), 0.0, 1.0))

        # 2. Sparse Lexical Inner Product
        shared_terms = set(query_jev.sparse_weights.keys()) & set(chunk_jev.sparse_weights.keys())
        s_sparse = float(
            np.clip(
                sum(query_jev.sparse_weights[t] * chunk_jev.sparse_weights[t] for t in shared_terms),
                0.0,
                1.0,
            )
        )

        # 3. Multi-Vector Late Interaction (ColBERT MaxSim)
        # Similarity matrix: (N_query_vecs, N_chunk_vecs)
        sim_matrix = np.matmul(query_jev.token_vecs, chunk_jev.token_vecs.T)
        max_per_query_token = np.max(sim_matrix, axis=1)
        s_colbert = float(np.clip(np.mean(max_per_query_token), 0.0, 1.0))

        # Identify best matching sentence/sub-span for Module 4 RAG Evidence highlighting
        best_span = ""
        if chunk_sentences and sim_matrix.shape[1] == len(chunk_sentences):
            best_sent_idx = int(np.argmax(np.max(sim_matrix, axis=0)))
            best_span = chunk_sentences[best_sent_idx]

        total_score = (
            (self.w_dense * s_dense)
            + (self.w_sparse * s_sparse)
            + (self.w_colbert * s_colbert)
        )

        return JEVScoreResult(
            chunk_id=chunk_jev.item_id,
            jev_total_score=round(total_score, 4),
            dense_score=round(s_dense, 4),
            sparse_score=round(s_sparse, 4),
            colbert_maxsim_score=round(s_colbert, 4),
            context_drift=round(chunk_jev.context_drift_score, 4),
            best_matching_span=best_span,
        )
