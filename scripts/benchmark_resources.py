"""
Foundation Task F-02 — RAM & Latency Benchmark Script (`scripts/benchmark_resources.py`).

Measures actual wall-clock latency (ms / seconds) and peak memory allocation
delta (MB via `tracemalloc`) for each core model and pipeline stage:
1. Heading-Aware Chunker & 28-Feature Extractor (M0)
2. BGE Embedder (`BGE-small-en-v1.5` / deterministic semantic fallback) (M0)
3. Technical SEO 20-Point Deterministic Auditor (M1)
4. Hybrid Retrieval (BM25 + Dense + RRF + JEV) & Stochastic Simulator (M2)
5. LightGBM / Calibrated ML Scorer & SHAP / Conformal Intervals (Engine 5)
6. Optimization Lab Live Playground Re-Score (M17.1 warm single-chunk path)

Verifies performance budgets from `architecture.md` §9.6:
- Core 3-page audit pipeline: `< 45.0 s`
- Playground warm single-chunk re-score: `≤ 1.5 s`
"""
from __future__ import annotations

import json
import sys
import time
import tracemalloc
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Dict, List
from uuid import uuid4

# Ensure project root is on sys.path when invoked as `python scripts/benchmark_resources.py`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from contracts.core_schemas import PageData
from core.chunker.heading_aware_chunker import HeadingAwareChunker
from core.embedder.bge_embedder import BGEEmbedder
from core.ml_scorer.chunk_scorer import MLChunkScorer
from core.optimization_lab.playground import ContentPlayground
from core.retrieval.bm25_retriever import BM25Retriever
from core.retrieval.dense_retriever import DenseRetriever
from core.retrieval.hybrid_retriever import HybridRetriever
from core.technical_seo.auditor import TechnicalSEOAuditor


@dataclass(frozen=True)
class StageBenchmarkMetric:
    """Measured latency and memory footprint for a single pipeline stage (F-02)."""

    stage_name: str
    latency_ms: float
    peak_memory_kb: float
    peak_memory_mb: float
    target_budget_ms: float
    within_budget: bool


@dataclass(frozen=True)
class ResourceBenchmarkReport:
    """Complete F-02 benchmark report across all core stages."""

    stages: List[StageBenchmarkMetric]
    total_3page_audit_seconds: float
    playground_warm_rescore_seconds: float
    core_3page_budget_passed: bool
    playground_budget_passed: bool


def _measure_stage(
    stage_name: str,
    target_budget_ms: float,
    fn: Callable[[], object],
) -> StageBenchmarkMetric:
    """Run `fn()` under `tracemalloc` and `perf_counter` and return `StageBenchmarkMetric`."""
    tracemalloc.start()
    t0 = time.perf_counter()
    try:
        fn()
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        _, peak_bytes = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    peak_kb = round(peak_bytes / 1024.0, 2)
    peak_mb = round(peak_bytes / (1024.0 * 1024.0), 4)
    elapsed_rounded = round(elapsed_ms, 2)
    return StageBenchmarkMetric(
        stage_name=stage_name,
        latency_ms=elapsed_rounded,
        peak_memory_kb=peak_kb,
        peak_memory_mb=peak_mb,
        target_budget_ms=target_budget_ms,
        within_budget=elapsed_rounded <= target_budget_ms,
    )


def run_resource_benchmarks() -> ResourceBenchmarkReport:
    """
    Execute F-02 RAM and latency measurements across all core pipeline stages
    for a 3-page audit workload and a warm Playground single-chunk edit.
    """
    sample_html_pages = [
        f"""<!DOCTYPE html>
        <html lang="en">
        <head>
          <title>Enterprise AI SEO &amp; GEO Guide Page {i}</title>
          <meta name="description" content="Comprehensive technical guide to AI SEO and GEO retrieval page {i}.">
          <link rel="canonical" href="https://example.com/guide-{i}">
        </head>
        <body>
          <h1>Enterprise AI SEO &amp; GEO Guide Page {i}</h1>
          <h2>What is Generative Engine Optimization?</h2>
          <p>Generative Engine Optimization (GEO) improves how AI answer engines retrieve, rank, and cite your technical documentation using structured passages and direct BLUF answers.</p>
          <h2>How Hybrid Retrieval Works</h2>
          <p>Hybrid retrieval combines BM25 lexical matching with dense semantic embeddings via Reciprocal Rank Fusion (RRF k=60) and ColBERT late interaction.</p>
        </body>
        </html>"""
        for i in range(1, 4)
    ]

    pages = [
        PageData(
            page_id=uuid4(),
            job_id=uuid4(),
            url=f"https://example.com/guide-{i + 1}",
            final_url=f"https://example.com/guide-{i + 1}",
            status_code=200,
            html_raw=html,
            title=f"Enterprise AI SEO & GEO Guide Page {i + 1}",
            meta_description=f"Comprehensive technical guide to AI SEO and GEO retrieval page {i + 1}.",
            h1_tags=[f"Enterprise AI SEO & GEO Guide Page {i + 1}"],
            h2_tags=["What is Generative Engine Optimization?", "How Hybrid Retrieval Works"],
            clean_text=(
                "Generative Engine Optimization (GEO) improves how AI answer engines retrieve, "
                "rank, and cite your technical documentation using structured passages and direct BLUF answers. "
                "Hybrid retrieval combines BM25 lexical matching with dense semantic embeddings via "
                "Reciprocal Rank Fusion (RRF k=60) and ColBERT late interaction."
            ),
            word_count=46,
        )
        for i, html in enumerate(sample_html_pages)
    ]

    chunker = HeadingAwareChunker()
    embedder = BGEEmbedder()
    tech_auditor = TechnicalSEOAuditor()
    ml_scorer = MLChunkScorer()
    playground = ContentPlayground(embedder=embedder)

    all_chunks = []

    # Stage 1: Chunking + Features 1-20 across 3 pages
    def _stage_chunking() -> None:
        nonlocal all_chunks
        all_chunks = []
        for p in pages:
            c_list = chunker.chunk_page(p, topic="AI SEO & GEO")
            all_chunks.extend(c_list)

    m_chunk = _measure_stage(
        "M0_HeadingAwareChunker_3Pages",
        target_budget_ms=5000.0,
        fn=_stage_chunking,
    )

    # Stage 2: Embedding generation across all chunks
    def _stage_embedding() -> None:
        texts = [c.text for c in all_chunks]
        _ = embedder.encode(texts)

    m_embed = _measure_stage(
        "M0_BGEEmbedder_BatchEncode",
        target_budget_ms=10000.0,
        fn=_stage_embedding,
    )

    # Stage 3: Technical SEO 20-Point Auditor across 3 pages
    def _stage_tech_seo() -> None:
        for p in pages:
            tech_auditor.audit_page(p, chunks=all_chunks)

    m_tech = _measure_stage(
        "M1_TechnicalSEOAuditor_3Pages",
        target_budget_ms=5000.0,
        fn=_stage_tech_seo,
    )

    # Stage 4: Hybrid RRF + JEV Retrieval across 3 pages
    def _stage_retrieval() -> None:
        hybrid = HybridRetriever(chunks=all_chunks, embedder=embedder, enable_jev=True)
        for q in (
            "What is Generative Engine Optimization?",
            "How does Reciprocal Rank Fusion RRF work?",
        ):
            hybrid.retrieve_detailed(query=q, top_k=5)

    m_retrieval = _measure_stage(
        "M2_HybridRetrieval_RRF_JEV",
        target_budget_ms=10000.0,
        fn=_stage_retrieval,
    )

    # Stage 5: ML Scorer & SHAP explanation
    def _stage_ml_scorer() -> None:
        ml_scorer.score_chunks(
            audit_id=uuid4(),
            query="What is Generative Engine Optimization?",
            target_chunks=all_chunks[:2],
            reference_chunks=all_chunks[2:],
        )

    m_ml = _measure_stage(
        "Engine5_MLScorer_SHAP_Conformal",
        target_budget_ms=10000.0,
        fn=_stage_ml_scorer,
    )

    # Stage 6: Warm Content Playground Single-Chunk Re-Score (Budget <= 1.5s = 1500ms)
    def _stage_playground() -> None:
        playground.score_edit(
            original_text="Generative Engine Optimization helps websites.",
            edited_text=(
                "Generative Engine Optimization (GEO) is the systematic engineering of web content "
                "so AI answer engines retrieve and cite your pages with high confidence."
            ),
            heading="What is Generative Engine Optimization?",
            topic="Generative Engine Optimization",
            reference_chunks=all_chunks[1:],
        )

    m_playground = _measure_stage(
        "M17_PlaygroundWarmRescore_1Chunk",
        target_budget_ms=1500.0,
        fn=_stage_playground,
    )

    stages = [m_chunk, m_embed, m_tech, m_retrieval, m_ml, m_playground]
    core_3page_ms = sum(s.latency_ms for s in stages[:5])
    core_3page_s = round(core_3page_ms / 1000.0, 4)
    playground_s = round(m_playground.latency_ms / 1000.0, 4)

    return ResourceBenchmarkReport(
        stages=stages,
        total_3page_audit_seconds=core_3page_s,
        playground_warm_rescore_seconds=playground_s,
        core_3page_budget_passed=core_3page_s < 45.0,
        playground_budget_passed=playground_s <= 1.5,
    )


def main() -> int:
    report = run_resource_benchmarks()
    payload: Dict[str, object] = {
        "total_3page_audit_seconds": report.total_3page_audit_seconds,
        "playground_warm_rescore_seconds": report.playground_warm_rescore_seconds,
        "core_3page_budget_passed": report.core_3page_budget_passed,
        "playground_budget_passed": report.playground_budget_passed,
        "stages": [asdict(s) for s in report.stages],
    }
    print(json.dumps(payload, indent=2))
    return 0 if (report.core_3page_budget_passed and report.playground_budget_passed) else 1


if __name__ == "__main__":
    raise SystemExit(main())
