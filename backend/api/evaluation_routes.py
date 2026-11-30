"""
Evaluation & Module 23 Validation Suite Endpoints (`architecture.md` §5.2 & §9.5):
  - `POST /api/evaluation/run`    -> Run v1 Experiment 1–7 (`ExperimentConfig` -> `ExperimentResult`)
  - `GET /api/evaluation/{id}`    -> Retrieve `ExperimentResult` by `experiment_id`
  - `POST /api/validation/run`    -> Run Module 23 Validation & Calibration Suite
  - `GET /api/validation/report`  -> Retrieve latest `ValidationReportSchema`
"""
from __future__ import annotations

from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from backend.compat import APIRouter, HTTPException
from backend.dependencies import get_evaluation_service, get_job_manager
from contracts.core_schemas import ExperimentConfig, ExperimentResult
from contracts.v2_schemas import ValidationReportSchema

router = APIRouter(tags=["Evaluation & Validation"])


class ValidationRunRequest(BaseModel):
    """Input payload for `POST /api/validation/run`."""

    model_config = ConfigDict(extra="forbid")

    min_defect_fixtures: int = Field(default=320, ge=300, le=1000)
    n_corpus_sites: int = Field(default=350, ge=300, le=500)


@router.post("/evaluation/run")
def run_evaluation_experiment(payload: ExperimentConfig) -> ExperimentResult:
    """Execute one of the 7 standardized evaluation experiments (`B-13`)."""
    svc = get_evaluation_service()
    jm = get_job_manager()
    result = svc.run_experiment(payload)
    jm.store_evaluation_result(result.experiment_id, result)
    return result


@router.get("/evaluation/{id}")
def get_evaluation_experiment(id: str) -> ExperimentResult:
    """Retrieve a stored `ExperimentResult` by `experiment_id`."""
    try:
        exp_id = UUID(str(id))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Invalid experiment_id UUID: {id}") from exc

    jm = get_job_manager()
    res = jm.get_evaluation_result(exp_id)
    if res is None:
        raise HTTPException(status_code=404, detail=f"Experiment {id} not found")
    return res


@router.post("/validation/run")
def run_validation_suite_endpoint(
    payload: Optional[ValidationRunRequest] = None,
) -> ValidationReportSchema:
    """Run the complete Module 23 Validation, Calibration & Benchmarking Suite (`V-80`–`V-86`)."""
    req = payload or ValidationRunRequest()
    svc = get_evaluation_service()
    jm = get_job_manager()
    report = svc.run_validation_suite(
        min_defect_fixtures=req.min_defect_fixtures,
        n_corpus_sites=req.n_corpus_sites,
    )
    jm.store_validation_report(report)
    return report


@router.get("/validation/report")
def get_validation_report_endpoint() -> ValidationReportSchema:
    """Retrieve the latest `ValidationReportSchema` (generates on-demand if not yet run)."""
    jm = get_job_manager()
    cached = jm.get_validation_report()
    if cached is not None:
        return cached
    svc = get_evaluation_service()
    report = svc.run_validation_suite(min_defect_fixtures=320, n_corpus_sites=350)
    jm.store_validation_report(report)
    return report

