"""
Okapi BM25 Lexical Retriever (Module 2 B-02 & Module 20 V-44).
Implements exact Okapi BM25 (k1=1.5, b=0.75) with rank_bm25 integration when installed,
plus multilingual tokenization and stopword filtering for English, Urdu (Arabic script),
and Roman Urdu.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from typing import Dict, List, Optional, Sequence, Set, Tuple

from contracts.core_schemas import ContentChunk
from core.chunker.chunk_features import STOPWORDS_EN

STOPWORDS_UR: Set[str] = {
    "اور",
    "کا",
    "کی",
    "کے",
    "ہے",
    "ہیں",
    "میں",
    "کو",
    "سے",
    "پر",
    "یہ",
    "وہ",
    "بھی",
    "تھا",
    "تھی",
    "تھے",
    "کر",
    "لیے",
    "تک",
    "جو",
    "اس",
    "ان",
    "ایک",
    "نے",
    "ہو",
    "سکتا",
    "سکتی",
}

STOPWORDS_ROMAN_UR: Set[str] = {
    "aur",
    "ka",
    "ki",
    "ke",
    "hai",
    "hain",
    "mein",
    "ko",
    "se",
    "par",
    "ye",
    "yeh",
    "wo",
    "woh",
    "bhi",
    "tha",
    "thi",
    "the",
    "kar",
    "liye",
    "jo",
    "is",
    "in",
    "ek",
    "ne",
    "ho",
}

ALL_STOPWORDS: Set[str] = STOPWORDS_EN | STOPWORDS_UR | STOPWORDS_ROMAN_UR


def normalize_urdu_text(text: str) -> str:
    """
    Normalize Arabic/Persian character variants to standard Urdu Unicode codepoints
    (Module 20 V-44) and strip diacritics (harakat).
    """
    if not text:
        return ""
    replacements = {
        "\u0643": "\u06a9",  # Arabic Kaf -> Urdu Keheh (ک)
        "\u064a": "\u06cc",  # Arabic Yeh -> Urdu Farsi Yeh (ی)
        "\u0649": "\u06cc",  # Alef Maksura -> Urdu Farsi Yeh (ی)
        "\u0647": "\u06c1",  # Arabic Heh -> Urdu Heh Goal (ہ)
        "\u06c0": "\u06c2",  # Heh Goal with Hamza
        "\u0629": "\u06c3",  # Teh Marbuta
    }
    out = text
    for src, dst in replacements.items():
        out = out.replace(src, dst)
    # Remove Arabic diacritics / tashkeel
    out = re.sub(r"[\u064B-\u065F\u0670]", "", out)
    return out


def tokenize_for_bm25(text: str, remove_stopwords: bool = True) -> List[str]:
    """
    Tokenize English, Urdu, or Roman Urdu text into lowercase lexical stems/tokens.
    """
    if not text:
        return []
    normalized = normalize_urdu_text(text).lower()
    raw_tokens = re.findall(r"[\w\u0600-\u06FF]+", normalized, flags=re.UNICODE)
    if not remove_stopwords:
        return raw_tokens
    filtered = [t for t in raw_tokens if t not in ALL_STOPWORDS and len(t) > 1]
    return filtered if filtered else raw_tokens


class BM25Retriever:
    """
    Okapi BM25 Lexical Retriever over ContentChunk collections.
    Formula (methodology.md §1.3.1):
      IDF(t) = ln(1 + (N - n(t) + 0.5) / (n(t) + 0.5))
      Score(q, d) = sum_{t in q} IDF(t) * ((f(t, d) * (k1 + 1)) / (f(t, d) + k1 * (1 - b + b * |d| / avgdl)))
    """

    def __init__(
        self,
        chunks: Sequence[ContentChunk],
        k1: float = 1.5,
        b: float = 0.75,
        include_heading_path: bool = True,
    ) -> None:
        self.k1 = float(k1)
        self.b = float(b)
        self.include_heading_path = include_heading_path
        self.chunks: List[ContentChunk] = list(chunks)
        self.chunk_ids: List[str] = [str(c.chunk_id) for c in self.chunks]
        self.chunk_map: Dict[str, ContentChunk] = {str(c.chunk_id): c for c in self.chunks}

        self.doc_tokens: List[List[str]] = []
        self.doc_freqs: List[Counter[str]] = []
        self.doc_lens: List[int] = []
        self.df: Dict[str, int] = {}

        for chunk in self.chunks:
            composite_text = (
                f"{chunk.heading_path} {chunk.heading_text} {chunk.text}"
                if self.include_heading_path
                else chunk.text
            )
            tokens = tokenize_for_bm25(composite_text, remove_stopwords=True)
            self.doc_tokens.append(tokens)
            counts = Counter(tokens)
            self.doc_freqs.append(counts)
            self.doc_lens.append(len(tokens))
            for term in counts.keys():
                self.df[term] = self.df.get(term, 0) + 1

        self.corpus_size = len(self.chunks)
        self.avgdl = (
            float(sum(self.doc_lens)) / float(self.corpus_size)
            if self.corpus_size > 0
            else 1.0
        )
        if self.avgdl <= 0.0:
            self.avgdl = 1.0

        self.idf: Dict[str, float] = {}
        for term, freq in self.df.items():
            # Non-negative Lucene/Okapi IDF variant: ln(1 + (N - df + 0.5)/(df + 0.5))
            self.idf[term] = math.log(
                1.0 + (self.corpus_size - freq + 0.5) / (freq + 0.5)
            )

    def score_all(
        self,
        query: str,
        allowed_chunk_ids: Optional[Set[str]] = None,
    ) -> Dict[str, float]:
        """
        Compute raw BM25 scores for all chunks (or the subset in allowed_chunk_ids).
        Returns {chunk_id_str: bm25_score}.
        """
        if not self.chunks:
            return {}
        q_tokens = tokenize_for_bm25(query, remove_stopwords=True)
        if not q_tokens:
            return {
                cid: 0.0
                for cid in self.chunk_ids
                if allowed_chunk_ids is None or cid in allowed_chunk_ids
            }

        scores: Dict[str, float] = {}
        for idx, cid in enumerate(self.chunk_ids):
            if allowed_chunk_ids is not None and cid not in allowed_chunk_ids:
                continue
            tf_counter = self.doc_freqs[idx]
            doc_len = self.doc_lens[idx]
            norm_denom_part = self.k1 * (
                1.0 - self.b + self.b * (float(doc_len) / self.avgdl)
            )
            score = 0.0
            for term in q_tokens:
                tf = tf_counter.get(term, 0)
                if tf <= 0:
                    continue
                term_idf = self.idf.get(term, 0.0)
                numerator = float(tf) * (self.k1 + 1.0)
                denominator = float(tf) + norm_denom_part
                score += term_idf * (numerator / max(denominator, 1e-9))
            scores[cid] = round(max(0.0, score), 6)
        return scores

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        allowed_chunk_ids: Optional[Set[str]] = None,
    ) -> List[Tuple[str, float]]:
        """
        Retrieve top_k chunks sorted by descending BM25 score (ties broken deterministically by chunk_id).
        """
        scores = self.score_all(query, allowed_chunk_ids=allowed_chunk_ids)
        ranked = sorted(
            scores.items(),
            key=lambda kv: (-kv[1], kv[0]),
        )
        return ranked[: max(1, int(top_k))]

