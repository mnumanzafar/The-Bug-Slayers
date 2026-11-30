"""
Phase 2 Unit Tests: Config Loader, SQLite WAL (busy_timeout=30000, 25 tables),
Principal-Scoped Repository, Vector Store, and 4-Layer Cache Architecture.
"""
from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import pytest

from contracts.common import AuditStage, CoverageLevel, Principal, QueryIntent
from contracts.core_schemas import (
    ChunkFeatures28,
    ContentChunk,
    CoverageCell,
    OrchestratorNodeEvent,
    PageData,
    SubQuestion,
    UnifiedReport,
)
from core.config import AppSettings
from core.persistence import (
    ALL_EXPECTED_TABLES,
    EXPECTED_V1_TABLES,
    EXPECTED_V2_TABLES,
    AuditPersistenceRepository,
    AuditVectorStore,
    DatabaseManager,
    MultiLayerCacheManager,
)


def test_app_settings_from_dotenv_example() -> None:
    """Verify AppSettings loads .env.example cleanly with expected WAL and JEV defaults."""
    dotenv_example = Path(".env.example")
    settings = AppSettings.from_env(dotenv_path=dotenv_example)
    assert settings.sqlite_wal_mode is True
    assert settings.sqlite_busy_timeout_ms == 30000
    assert settings.jev_mrl_dims == [64, 128, 256, 384]
    assert settings.ssrf_protection_enabled is True
    assert settings.crawl_max_site_pages == 100

    with pytest.raises(ValueError):
        AppSettings(jev_mrl_dims=[])


def test_sqlite_wal_pragmas_and_all_25_tables(tmp_path: Path) -> None:
    """Verify SQLite file-backed DB enables WAL mode, 30000ms busy_timeout, and creates all 25 tables."""
    db_file = tmp_path / "test_audit_wal.db"
    db_manager = DatabaseManager(
        db_path=str(db_file),
        wal_mode=True,
        busy_timeout_ms=30000,
    )
    try:
        db_manager.init_db()

        assert db_manager.get_journal_mode() == "wal"
        assert db_manager.get_busy_timeout() == 30000

        tables = set(db_manager.list_table_names())
        assert len(EXPECTED_V1_TABLES) == 5
        assert len(EXPECTED_V2_TABLES) == 20
        assert len(ALL_EXPECTED_TABLES) == 25

        for table_name in ALL_EXPECTED_TABLES:
            assert table_name in tables, f"Missing expected table: {table_name}"

        readiness = db_manager.verify_readiness()
        assert readiness["ready"] is True
        assert readiness["missing_tables"] == []
        assert readiness["table_count"] >= 25
    finally:
        db_manager.close()


def test_repository_crud_and_principal_isolation(tmp_path: Path) -> None:
    """Verify full repository lifecycle, Principal owner_id isolation, V-03 promotion, and V-66 ticket dedup."""
    db_file = tmp_path / "repo_test.db"
    db_manager = DatabaseManager(db_path=str(db_file))
    db_manager.init_db()
    repo = AuditPersistenceRepository(db_manager)

    try:
        tenant_a = Principal(owner_id="tenant_alpha")
        tenant_b = Principal(owner_id="tenant_beta")

        job_uuid = uuid4()
        job_id = str(job_uuid)
        created = repo.create_job(
            job_id=job_id,
            target_url="https://example.com/guide",
            topic="Enterprise GEO Optimization",
            principal=tenant_a,
        )
        assert created.job_id == job_id
        assert created.owner_id == "tenant_alpha"

        # Tenant B must not see Tenant A's job (F-07 multi-tenant isolation)
        assert repo.get_job(job_id, principal=tenant_b) is None
        assert repo.get_job(job_id, principal=tenant_a) is not None

        # Update stage with orchestrator node trace
        event = OrchestratorNodeEvent(
            job_id=job_uuid,
            node_name="crawl_node",
            stage=AuditStage.CRAWLING,
            status="completed",
            duration_ms=142,
        )
        updated = repo.update_job_stage(
            job_id=job_id,
            stage=AuditStage.CRAWLING,
            progress_pct=25.0,
            node_event=event,
            principal=tenant_a,
        )
        assert updated is not None
        assert updated.current_stage == AuditStage.CRAWLING.value
        assert updated.progress_pct == 25.0
        assert "crawl_node" in updated.node_events_json

        # Save crawled page
        page_uuid = uuid4()
        page = PageData(
            page_id=page_uuid,
            job_id=job_uuid,
            url="https://example.com/guide",
            final_url="https://example.com/guide",
            status_code=200,
            title="Enterprise GEO Optimization Guide",
            meta_description="Complete guide to Generative Engine Optimization.",
            h1_tags=["Enterprise GEO Optimization Guide"],
            clean_text="Generative Engine Optimization improves citation visibility in AI search.",
            word_count=9,
            content_hash="abc123hash",
        )
        saved_page = repo.save_page(job_id=job_id, page=page, is_target=True, principal=tenant_a)
        assert saved_page.title == "Enterprise GEO Optimization Guide"

        # Save chunk with 28 features
        chunk_uuid = uuid4()
        features = ChunkFeatures28(
            word_count=45,
            sentence_count=3,
            char_count=290,
            heading_depth=2,
            position_ratio=0.1,
            direct_answer_score=0.88,
            hybrid_rrf_score=0.81,
            jev_colbert_maxsim=0.84,
            jev_context_drift=0.12,
        )
        chunk = ContentChunk(
            chunk_id=chunk_uuid,
            page_id=page_uuid,
            text="Generative Engine Optimization (GEO) structures facts and citations for RAG retrieval.",
            heading_text="Definition",
            heading_depth=2,
            heading_path="H1: Guide > H2: Definition",
            word_count=11,
            sentence_count=1,
            char_count=86,
            content_hash="chunkhash001",
            chroma_id=str(chunk_uuid),
            source_url="https://example.com/guide",
            features=features,
        )
        assert repo.save_chunks(job_id=job_id, chunks=[chunk], principal=tenant_a) == 1

        # Save decomposed question + coverage cell
        sq_uuid = uuid4()
        sq = SubQuestion(
            sub_question_id=sq_uuid,
            job_id=job_uuid,
            text="What is Generative Engine Optimization?",
            intent=QueryIntent.INFORMATIONAL,
            importance_weight=0.9,
        )
        cell = CoverageCell(
            sub_question_id=sq_uuid,
            sub_question_text=sq.text,
            page_id=page_uuid,
            page_url="https://example.com/guide",
            is_target=True,
            coverage_score=0.85,
            mean_top3_similarity=0.72,
            coverage_level=CoverageLevel.STRONG,
            best_matching_chunk_id=chunk_uuid,
            best_matching_similarity=0.85,
        )
        assert (
            repo.save_questions(
                job_id=job_id,
                sub_questions=[sq],
                coverage_cells=[cell],
                principal=tenant_a,
            )
            == 1
        )

        # Save and reload UnifiedReport
        report = UnifiedReport(
            job_id=job_uuid,
            owner_id=tenant_a.owner_id,
            target_url="https://example.com/guide",
            topic="Enterprise GEO Optimization",
            technical_seo_score=88.0,
            geo_retrieval_score=79.5,
            content_coverage_score=84.0,
            unified_score=82.4,
            unified_score_v2=81.0,
        )
        repo.save_unified_report(
            report=report, aeo_score=82.0, eeat_score=76.0, principal=tenant_a
        )
        loaded_report = repo.get_unified_report(job_id=job_id, principal=tenant_a)
        assert loaded_report is not None
        assert loaded_report.unified_score == pytest.approx(82.4)
        assert repo.get_unified_report(job_id=job_id, principal=tenant_b) is None

        # Promote competitor candidate (V-03)
        comp = repo.promote_competitor(
            job_id=job_id,
            url="https://competitor.org/geo-guide",
            domain="competitor.org",
            comp_score=0.82,
            principal=tenant_a,
        )
        assert comp.promoted_to_reference is True

        # Deduplicated ticket export (V-66)
        t1, created_first = repo.record_exported_ticket(
            ticket_id="tkt-1",
            job_id=job_id,
            provider="github",
            title="Add FAQPage JSON-LD schema",
            body_markdown="Evidence: Missing FAQPage schema on /guide",
            dedup_hash="dedup-faq-001",
            principal=tenant_a,
        )
        t2, created_second = repo.record_exported_ticket(
            ticket_id="tkt-2",
            job_id=job_id,
            provider="github",
            title="Add FAQPage JSON-LD schema",
            body_markdown="Duplicate export attempt",
            dedup_hash="dedup-faq-001",
            principal=tenant_a,
        )
        assert created_first is True
        assert created_second is False
        assert t1.ticket_id == t2.ticket_id
    finally:
        db_manager.close()


def test_vector_store_upsert_query_and_delete(tmp_path: Path) -> None:
    """Verify AuditVectorStore manages audit_{job_id}_chunks and audit_{job_id}_questions."""
    store = AuditVectorStore(persist_dir=str(tmp_path / "chroma_test"), prefer_chromadb=False)
    job_id = "job-vec-101"

    count = store.upsert_chunks(
        job_id=job_id,
        chunk_ids=["c1", "c2", "c3"],
        embeddings=[
            [1.0, 0.0, 0.0, 0.0],
            [0.8, 0.6, 0.0, 0.0],
            [0.0, 0.0, 1.0, 0.0],
        ],
        texts=[
            "Primary chunk about technical SEO robots.txt rules",
            "Secondary chunk about AI crawler directives",
            "Unrelated chunk about office locations",
        ],
        metadatas=[
            {"source": "target", "section": "robots"},
            {"source": "target", "section": "crawlers"},
            {"source": "competitor", "section": "contact"},
        ],
    )
    assert count == 3
    assert store.get_collection_count(store.chunk_collection_name(job_id)) == 3

    hits = store.query_chunks(
        job_id=job_id,
        query_embedding=[1.0, 0.0, 0.0, 0.0],
        top_k=2,
        where_filter={"source": "target"},
    )
    assert len(hits) == 2
    assert hits[0].item_id == "c1"
    assert hits[0].score == pytest.approx(1.0, abs=1e-5)
    assert hits[1].item_id == "c2"
    assert hits[1].score == pytest.approx(0.8, abs=1e-5)

    q_count = store.upsert_questions(
        job_id=job_id,
        question_ids=["q1"],
        embeddings=[[1.0, 0.0, 0.0, 0.0]],
        questions=["How do AI crawlers read robots.txt?"],
    )
    assert q_count == 1

    store.delete_audit_collections(job_id)
    assert store.get_collection_count(store.chunk_collection_name(job_id)) == 0


def test_four_layer_cache_architecture(tmp_path: Path) -> None:
    """Verify Layer 1 (URL TTL), Layer 2 (SHA256 Embedding), Layer 3 (LLM TTL), and Layer 4 (LRU)."""
    cache_dir = tmp_path / "cache_test"
    manager = MultiLayerCacheManager(
        cache_dir=str(cache_dir),
        url_ttl_seconds=600,
        llm_ttl_seconds=1200,
        retrieval_lru_maxsize=2,
    )

    # Layer 1: URL Crawl Cache (TTL test)
    url = "https://example.com/seo"
    assert manager.url_cache.get(url, now_ts=1000.0) is None
    manager.url_cache.set(url, {"title": "SEO Guide", "status": 200}, now_ts=1000.0)
    assert manager.url_cache.get(url, now_ts=1200.0) == {"title": "SEO Guide", "status": 200}
    # Expired after 600s TTL
    assert manager.url_cache.get(url, now_ts=1700.0) is None

    # Layer 2: Embedding SHA-256 Content-Hash Cache
    chunk_text = "BLUF: Direct answers in the first 50 words increase AI citation rates."
    assert manager.embedding_cache.get(chunk_text) is None
    manager.embedding_cache.set(chunk_text, [0.25, 0.5, 0.75])
    assert manager.embedding_cache.get(chunk_text) == pytest.approx([0.25, 0.5, 0.75])

    # Layer 3: LLM Response Cache (keyed by model + temp + system + user)
    assert (
        manager.llm_cache.get(
            model_name="llama3.2:3b",
            user_prompt="Decompose topic: Technical SEO",
            system_prompt="You are an SEO auditor.",
            temperature=0.0,
            now_ts=2000.0,
        )
        is None
    )
    manager.llm_cache.set(
        model_name="llama3.2:3b",
        user_prompt="Decompose topic: Technical SEO",
        response=["Q1: What is robots.txt?", "Q2: What is llms.txt?"],
        system_prompt="You are an SEO auditor.",
        temperature=0.0,
        now_ts=2000.0,
    )
    cached_llm = manager.llm_cache.get(
        model_name="llama3.2:3b",
        user_prompt="Decompose topic: Technical SEO",
        system_prompt="You are an SEO auditor.",
        temperature=0.0,
        now_ts=2500.0,
    )
    assert cached_llm == ["Q1: What is robots.txt?", "Q2: What is llms.txt?"]
    # Expired after 1200s TTL
    assert (
        manager.llm_cache.get(
            model_name="llama3.2:3b",
            user_prompt="Decompose topic: Technical SEO",
            system_prompt="You are an SEO auditor.",
            temperature=0.0,
            now_ts=3300.0,
        )
        is None
    )

    # Layer 4: Retrieval Result LRU Cache (maxsize=2)
    manager.retrieval_cache.set("job1", "hybrid", 5, "query_a", ["c1", "c2"])
    manager.retrieval_cache.set("job1", "hybrid", 5, "query_b", ["c3", "c4"])
    # Touch query_a so query_b becomes the least-recently-used item
    assert manager.retrieval_cache.get("job1", "hybrid", 5, "query_a") == ["c1", "c2"]
    manager.retrieval_cache.set("job1", "hybrid", 5, "query_c", ["c5", "c6"])
    # query_b should have been evicted
    assert manager.retrieval_cache.get("job1", "hybrid", 5, "query_b") is None
    assert manager.retrieval_cache.get("job1", "hybrid", 5, "query_c") == ["c5", "c6"]

    stats = manager.stats()
    assert stats["layer1_url_crawl"]["hits"] == 1
    assert stats["layer2_embedding"]["hits"] == 1
    assert stats["layer3_llm_response"]["hits"] == 1
    assert stats["layer4_retrieval_lru"]["hits"] == 2
