"""
M21.1 Scheduler — Recurring re-audit scheduling (V-63).

APScheduler integration for weekly (configurable) re-audits with metric
time-series storage. Falls back to a cron-config holder when APScheduler
is not installed.

v2_modules_spec.md §21.1, methodology.md §13.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Callable, Dict, List, Optional
from uuid import UUID, uuid4

from contracts.v2_schemas import MetricPointSchema, MonitorConfigSchema

logger = logging.getLogger(__name__)

# ── APScheduler availability ────────────────────────────────────────────────
try:
    from apscheduler.schedulers.background import BackgroundScheduler  # type: ignore[import-untyped]
    from apscheduler.triggers.cron import CronTrigger  # type: ignore[import-untyped]

    HAS_APSCHEDULER = True
except ImportError:
    HAS_APSCHEDULER = False


def _parse_cron_fields(cron_expr: str) -> Dict[str, str]:
    """Parse a 5-field cron expression into APScheduler CronTrigger kwargs."""
    parts = cron_expr.strip().split()
    if len(parts) != 5:
        raise ValueError(f"Expected 5-field cron expression, got {len(parts)}: {cron_expr!r}")
    return {
        "minute": parts[0],
        "hour": parts[1],
        "day": parts[2],
        "month": parts[3],
        "day_of_week": parts[4],
    }


class AuditScheduler:
    """
    Manages scheduled re-audits.

    When APScheduler is installed, jobs run in a background thread.
    Without APScheduler, the scheduler stores configs for external
    schedulers (n8n, cron, Celery Beat) to consume.
    """

    def __init__(self) -> None:
        self._monitors: Dict[UUID, MonitorConfigSchema] = {}
        self._scheduler: Optional[object] = None
        self._callbacks: Dict[UUID, Callable[[], None]] = {}

        if HAS_APSCHEDULER:
            self._scheduler = BackgroundScheduler(daemon=True)

    # ── Monitor CRUD ────────────────────────────────────────────────────

    def register_monitor(
        self,
        target_url: str,
        topic: str,
        cron_schedule: str = "0 9 * * 1",
        callback: Optional[Callable[[], None]] = None,
    ) -> MonitorConfigSchema:
        """Register a new recurring audit monitor."""
        config = MonitorConfigSchema(
            target_url=target_url,
            topic=topic,
            cron_schedule=cron_schedule,
        )
        self._monitors[config.monitor_id] = config

        if callback:
            self._callbacks[config.monitor_id] = callback

        logger.info(
            "Registered monitor %s for %s [cron=%s, scheduler=%s]",
            config.monitor_id,
            target_url,
            cron_schedule,
            "apscheduler" if HAS_APSCHEDULER else "config_only",
        )
        return config

    def get_monitor(self, monitor_id: UUID) -> Optional[MonitorConfigSchema]:
        """Retrieve a monitor config by ID."""
        return self._monitors.get(monitor_id)

    def list_monitors(self) -> List[MonitorConfigSchema]:
        """List all registered monitors."""
        return list(self._monitors.values())

    def remove_monitor(self, monitor_id: UUID) -> bool:
        """Remove a monitor by ID."""
        if monitor_id in self._monitors:
            del self._monitors[monitor_id]
            self._callbacks.pop(monitor_id, None)
            logger.info("Removed monitor %s", monitor_id)
            return True
        return False

    # ── Time-series ─────────────────────────────────────────────────────

    def record_metric(
        self,
        monitor_id: UUID,
        metric_name: str,
        value: float,
    ) -> Optional[MetricPointSchema]:
        """Append a metric observation to a monitor's time-series."""
        config = self._monitors.get(monitor_id)
        if not config:
            return None

        point = MetricPointSchema(
            timestamp=datetime.now(timezone.utc),
            metric_name=metric_name,
            value=value,
        )
        config.series.append(point)
        return point

    def get_series(
        self,
        monitor_id: UUID,
        metric_name: Optional[str] = None,
    ) -> List[MetricPointSchema]:
        """Retrieve time-series for a monitor, optionally filtered by metric."""
        config = self._monitors.get(monitor_id)
        if not config:
            return []
        if metric_name:
            return [p for p in config.series if p.metric_name == metric_name]
        return list(config.series)

    # ── Scheduler lifecycle ─────────────────────────────────────────────

    def start(self) -> bool:
        """Start the background scheduler (APScheduler only)."""
        if not HAS_APSCHEDULER or self._scheduler is None:
            logger.warning("APScheduler not available; monitors stored as config only.")
            return False

        sched = self._scheduler  # type: ignore[assignment]
        for mid, config in self._monitors.items():
            cb = self._callbacks.get(mid)
            if cb:
                fields = _parse_cron_fields(config.cron_schedule)
                sched.add_job(cb, CronTrigger(**fields), id=str(mid))  # type: ignore[union-attr]

        sched.start()  # type: ignore[union-attr]
        logger.info("APScheduler started with %d jobs", len(self._monitors))
        return True

    def stop(self) -> None:
        """Shutdown the scheduler gracefully."""
        if HAS_APSCHEDULER and self._scheduler is not None:
            self._scheduler.shutdown(wait=False)  # type: ignore[union-attr]
            logger.info("APScheduler stopped.")

    @property
    def backend(self) -> str:
        """Return the active scheduler backend name."""
        return "apscheduler" if HAS_APSCHEDULER else "config_only"

