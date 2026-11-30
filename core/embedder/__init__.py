"""
Module 0 (Part B): Embedding Engine Package (BGE-small-en-v1.5, Multilingual, ONNX INT8, Layer 2 Cache, JEV).
"""
from __future__ import annotations

from core.embedder.bge_embedder import BGEEmbedder, DeterministicSemanticEmbedder

__all__ = [
    "BGEEmbedder",
    "DeterministicSemanticEmbedder",
]

