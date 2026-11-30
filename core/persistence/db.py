"""
SQLite WAL persistence engine, session management, and Principal-scoped repository.
Enforces PRAGMA journal_mode=WAL and PRAGMA busy_timeout=30000 on every connection (architecture.md §5).
"""
from __future__ import annotations

import json
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Generator, List, Optional

from sqlalchemy import create_engine, event, inspect, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from contracts.common import AuditStage, Principal
from contracts.core_schemas import (
    AuditConfig,
    ContentChunk,
    CoverageCell,
    OrchestratorNodeEvent,
    PageData,
    SubQuestion,
    UnifiedReport,
)
from core.config import AppSettings, get_settings
from core.persistence.models import (
    ALL_EXPECTED_TABLES,
    AuditJobModel,
    AuditResultModel,
    Base,
    ChunkModel,
    CompetitorModel,
    ExportedTicketModel,
    PageModel,
    QuestionModel,
)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class DatabaseManager:
    """Manages SQLite WAL engine lifecycle, schema initialization, and scoped sessions."""

    def __init__(
        self,
        db_path: Optional[str] = None,
        wal_mode: Optional[bool] = None,
        busy_timeout_ms: Optional[int] = None,
    ) -> None:
        settings: AppSettings = get_settings()
        self.db_path: str = db_path if db_path is not None else settings.sqlite_db_path
        self.wal_mode: bool = wal_mode if wal_mode is not None else settings.sqlite_wal_mode
        self.busy_timeout_ms: int = (
            busy_timeout_ms if busy_timeout_ms is not None else settings.sqlite_busy_timeout_ms
        )

        if self.db_path != ":memory:":
            resolved = Path(self.db_path)
            resolved.parent.mkdir(parents=True, exist_ok=True)
            sqlite_url = f"sqlite:///{resolved.as_posix()}"
        else:
            sqlite_url = "sqlite:///:memory:"

        self.engine: Engine = create_engine(
            sqlite_url,
            connect_args={"check_same_thread": False, "timeout": self.busy_timeout_ms / 1000.0},
            future=True,
        )

        wal_enabled = self.wal_mode
        timeout_ms = self.busy_timeout_ms

        @event.listens_for(self.engine, "connect")
        def _configure_sqlite_pragmas(dbapi_connection: Any, _connection_record: Any) -> None:
            cursor = dbapi_connection.cursor()
            if wal_enabled:
                cursor.execute("PRAGMA journal_mode=WAL;")
            cursor.execute(f"PRAGMA busy_timeout={int(timeout_ms)};")
            cursor.execute("PRAGMA synchronous=NORMAL;")
            cursor.execute("PRAGMA foreign_keys=ON;")
            cursor.close()

        self._session_factory = sessionmaker(
            bind=self.engine,
            autocommit=False,
            autoflush=False,
            expire_on_commit=False,
            class_=Session,
        )

    def init_db(self) -> None:
        """Create all 25 v1 + v2 tables idempotently."""
        Base.metadata.create_all(bind=self.engine)

    @contextmanager
    def session_scope(self) -> Generator[Session, None, None]:
        """Provide a transactional scope around a series of database operations."""
        session: Session = self._session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def get_journal_mode(self) -> str:
        """Query the active SQLite journal_mode (expected 'wal' for file-backed DBs)."""
        with self.engine.connect() as conn:
            result = conn.execute(text("PRAGMA journal_mode;")).scalar()
            return str(result or "").lower()

    def get_busy_timeout(self) -> int:
        """Query the active SQLite busy_timeout in milliseconds (expected 30000)."""
        with self.engine.connect() as conn:
            result = conn.execute(text("PRAGMA busy_timeout;")).scalar()
            return int(result or 0)

    def list_table_names(self) -> List[str]:
        """Return sorted list of all tables present in the database."""
        inspector = inspect(self.engine)
        return sorted(inspector.get_table_names())

    def verify_readiness(self) -> Dict[str, Any]:
        """Verify database readiness for /api/ready health endpoint."""
        existing = set(self.list_table_names())
        missing = [t for t in ALL_EXPECTED_TABLES if t not in existing]
        journal_mode = self.get_journal_mode()
        busy_timeout = self.get_busy_timeout()
        return {
            "ready": len(missing) == 0 and busy_timeout >= 30000,
            "journal_mode": journal_mode,
            "busy_timeout_ms": busy_timeout,
            "table_count": len(existing),
            "missing_tables": missing,
        }

    def close(self) -> None:
        """Dispose underlying SQLAlchemy engine connections."""
        self.engine.dispose()


class AuditPersistenceRepository:
    """
    Principal-scoped repository for audit jobs, pages, chunks, questions, results, and v2 records.
    Enforces owner_id isolation (architecture.md §9.7 / F-07).
    """

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db = db_manager

    def create_job(
        self,
        job_id: str,
        target_url: str,
        topic: str,
        config: Optional[AuditConfig] = None,
        principal: Optional[Principal] = None,
    ) -> AuditJobModel:
        owner = principal.owner_id if principal else "local"
        cfg_json = config.model_dump_json() if config else AuditConfig().model_dump_json()
        with self.db.session_scope() as session:
            job = AuditJobModel(
                job_id=str(job_id),
                owner_id=owner,
                target_url=target_url,
                topic=topic,
                status=AuditStage.QUEUED.value,
                current_stage=AuditStage.QUEUED.value,
                progress_pct=0.0,
                config_json=cfg_json,
                node_events_json="[]",
            )
            session.add(job)
            return job

    def get_job(
        self, job_id: str, principal: Optional[Principal] = None
    ) -> Optional[AuditJobModel]:
        owner = principal.owner_id if principal else "local"
        with self.db.session_scope() as session:
            stmt = select(AuditJobModel).where(
                AuditJobModel.job_id == str(job_id),
                AuditJobModel.owner_id == owner,
            )
            return session.execute(stmt).scalar_one_or_none()

    def list_jobs(
        self, principal: Optional[Principal] = None, limit: int = 50
    ) -> List[AuditJobModel]:
        owner = principal.owner_id if principal else "local"
        with self.db.session_scope() as session:
            stmt = (
                select(AuditJobModel)
                .where(AuditJobModel.owner_id == owner)
                .order_by(AuditJobModel.created_at.desc())
                .limit(limit)
            )
            return list(session.execute(stmt).scalars().all())

    def update_job_stage(
        self,
        job_id: str,
        stage: AuditStage,
        progress_pct: float,
        node_event: Optional[OrchestratorNodeEvent] = None,
        error_message: Optional[str] = None,
        principal: Optional[Principal] = None,
    ) -> Optional[AuditJobModel]:
        owner = principal.owner_id if principal else "local"
        with self.db.session_scope() as session:
            stmt = select(AuditJobModel).where(
                AuditJobModel.job_id == str(job_id),
                AuditJobModel.owner_id == owner,
            )
            job = session.execute(stmt).scalar_one_or_none()
            if job is None:
                return None

            job.current_stage = stage.value
            job.status = stage.value
            job.progress_pct = float(max(0.0, min(100.0, progress_pct)))
            job.updated_at = _utc_now()
            if error_message is not None:
                job.error_message = error_message
            if stage in {AuditStage.COMPLETED, AuditStage.FAILED, AuditStage.CANCELLED}:
                job.completed_at = _utc_now()

            if node_event is not None:
                try:
                    events_raw = json.loads(job.node_events_json or "[]")
                except json.JSONDecodeError:
                    events_raw = []
                events_raw.append(node_event.model_dump(mode="json"))
                job.node_events_json = json.dumps(events_raw)

            return job

    def save_page(
        self,
        job_id: str,
        page: PageData,
        is_target: bool = True,
        principal: Optional[Principal] = None,
    ) -> PageModel:
        owner = principal.owner_id if principal else "local"
        with self.db.session_scope() as session:
            h1_text = page.h1_tags[0] if page.h1_tags else ""
            row = PageModel(
                job_id=str(job_id),
                owner_id=owner,
                url=page.url,
                final_url=page.final_url or page.url,
                canonical_url=page.canonical_url,
                is_target=is_target,
                status_code=page.status_code,
                title=page.title,
                meta_description=page.meta_description,
                h1_text=h1_text,
                raw_html=page.html_raw,
                clean_text=page.clean_text,
                word_count=page.word_count,
                language="en",
                content_hash=page.content_hash,
                schema_org_json=json.dumps(page.schema_org),
                metadata_json=page.model_dump_json(exclude={"html_raw", "clean_text"}),
            )
            session.add(row)
            return row

    def save_chunks(
        self,
        job_id: str,
        chunks: List[ContentChunk],
        is_target: bool = True,
        principal: Optional[Principal] = None,
    ) -> int:
        owner = principal.owner_id if principal else "local"
        with self.db.session_scope() as session:
            for idx, chunk in enumerate(chunks):
                row = ChunkModel(
                    chunk_id=str(chunk.chunk_id),
                    job_id=str(job_id),
                    owner_id=owner,
                    source_url=chunk.source_url,
                    is_target=is_target,
                    chunk_index=idx,
                    heading_path_json=json.dumps([chunk.heading_path] if chunk.heading_path else []),
                    text=chunk.text,
                    content_hash=chunk.content_hash,
                    features_28_json=chunk.features.model_dump_json(),
                    bluf_score=chunk.features.direct_answer_score,
                    ml_retrievability_score=None,
                    heuristic_retrievability_score=chunk.features.hybrid_rrf_score,
                    shap_values_json="{}",
                )
                session.merge(row)
            return len(chunks)

    def save_questions(
        self,
        job_id: str,
        sub_questions: List[SubQuestion],
        coverage_cells: Optional[List[CoverageCell]] = None,
        principal: Optional[Principal] = None,
    ) -> int:
        owner = principal.owner_id if principal else "local"
        cell_by_qid: Dict[str, CoverageCell] = {}
        if coverage_cells:
            for cell in coverage_cells:
                if cell.is_target:
                    cell_by_qid[str(cell.sub_question_id)] = cell

        with self.db.session_scope() as session:
            for q in sub_questions:
                qid_str = str(q.sub_question_id)
                cell = cell_by_qid.get(qid_str)
                row = QuestionModel(
                    question_id=f"{job_id}:{qid_str}",
                    job_id=str(job_id),
                    owner_id=owner,
                    question_text=q.text,
                    intent=q.intent.value,
                    importance_weight=q.importance_weight,
                    target_max_sim=cell.best_matching_similarity if cell else 0.0,
                    target_top3_mean_sim=cell.mean_top3_similarity if cell else 0.0,
                    best_competitor_sim=0.0,
                    coverage_level=cell.coverage_level.value if cell else "NONE",
                    gap_type=cell.gap_type.value if (cell and cell.gap_type) else None,
                    matched_chunk_id=str(cell.best_matching_chunk_id)
                    if (cell and cell.best_matching_chunk_id)
                    else None,
                    competitor_scores_json="{}",
                )
                session.merge(row)
            return len(sub_questions)

    def save_unified_report(
        self,
        report: UnifiedReport,
        aeo_score: float = 0.0,
        eeat_score: float = 0.0,
        principal: Optional[Principal] = None,
    ) -> AuditResultModel:
        owner = principal.owner_id if principal else "local"
        job_id_str = str(report.job_id)
        with self.db.session_scope() as session:
            stmt = select(AuditResultModel).where(
                AuditResultModel.job_id == job_id_str,
                AuditResultModel.owner_id == owner,
            )
            existing = session.execute(stmt).scalar_one_or_none()
            if existing is not None:
                existing.technical_seo_score = report.technical_seo_score
                existing.aeo_score = aeo_score
                existing.geo_score = report.geo_retrieval_score
                existing.coverage_score = report.content_coverage_score
                existing.eeat_score = eeat_score
                existing.unified_score_v1 = report.unified_score
                existing.unified_score_v2 = report.unified_score_v2
                existing.report_json = report.model_dump_json()
                return existing

            row = AuditResultModel(
                job_id=job_id_str,
                owner_id=owner,
                target_url=report.target_url,
                topic=report.topic,
                technical_seo_score=report.technical_seo_score,
                aeo_score=aeo_score,
                geo_score=report.geo_retrieval_score,
                coverage_score=report.content_coverage_score,
                eeat_score=eeat_score,
                unified_score_v1=report.unified_score,
                unified_score_v2=report.unified_score_v2,
                report_json=report.model_dump_json(),
            )
            session.add(row)
            return row

    def get_unified_report(
        self, job_id: str, principal: Optional[Principal] = None
    ) -> Optional[UnifiedReport]:
        owner = principal.owner_id if principal else "local"
        with self.db.session_scope() as session:
            stmt = select(AuditResultModel).where(
                AuditResultModel.job_id == str(job_id),
                AuditResultModel.owner_id == owner,
            )
            row = session.execute(stmt).scalar_one_or_none()
            if row is None:
                return None
            return UnifiedReport.model_validate_json(row.report_json)

    def promote_competitor(
        self,
        job_id: str,
        url: str,
        domain: str,
        comp_score: float = 0.75,
        principal: Optional[Principal] = None,
    ) -> CompetitorModel:
        """Promote a discovered competitor candidate to reference page (V-03)."""
        owner = principal.owner_id if principal else "local"
        with self.db.session_scope() as session:
            stmt = select(CompetitorModel).where(
                CompetitorModel.job_id == str(job_id),
                CompetitorModel.url == url,
                CompetitorModel.owner_id == owner,
            )
            existing = session.execute(stmt).scalar_one_or_none()
            if existing is not None:
                existing.promoted_to_reference = True
                return existing

            created = CompetitorModel(
                job_id=str(job_id),
                owner_id=owner,
                domain=domain,
                url=url,
                comp_score=comp_score,
                promoted_to_reference=True,
            )
            session.add(created)
            return created

    def record_exported_ticket(
        self,
        ticket_id: str,
        job_id: str,
        provider: str,
        title: str,
        body_markdown: str,
        dedup_hash: str,
        priority: str = "HIGH",
        external_key: str = "",
        principal: Optional[Principal] = None,
    ) -> tuple[ExportedTicketModel, bool]:
        """
        Idempotently record an exported ticket (V-66).
        Returns (model, created_bool) where created_bool is False if dedup_hash already exists.
        """
        owner = principal.owner_id if principal else "local"
        with self.db.session_scope() as session:
            stmt = select(ExportedTicketModel).where(
                ExportedTicketModel.owner_id == owner,
                ExportedTicketModel.dedup_hash == dedup_hash,
            )
            existing = session.execute(stmt).scalar_one_or_none()
            if existing is not None:
                return existing, False

            ticket = ExportedTicketModel(
                ticket_id=ticket_id,
                job_id=str(job_id),
                owner_id=owner,
                provider=provider,
                external_key=external_key,
                title=title,
                body_markdown=body_markdown,
                priority=priority,
                dedup_hash=dedup_hash,
            )
            session.add(ticket)
            return ticket, True
