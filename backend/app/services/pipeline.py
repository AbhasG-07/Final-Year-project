"""End-to-end pipeline orchestration with persisted stage progress."""

from __future__ import annotations

import logging
from pathlib import Path

from ..config import Settings
from ..models.schemas import AnalysisStatus, StageStatus
from .classification_service import ClassificationError, classify
from .providers import build_provider
from .report_service import generate_report
from .store import Store
from ..rules import rule_registry

logger = logging.getLogger("fabricspec.pipeline")

_running: set[str] = set()


class PipelineBusyError(RuntimeError):
    pass


async def run_pipeline(
    analysis_id: str,
    *,
    store: Store,
    settings: Settings,
    provider_factory=None,
) -> None:
    if analysis_id in _running:
        raise PipelineBusyError("This analysis is already running.")
    _running.add(analysis_id)
    provider = None
    try:
        record = store.get(analysis_id)
        if record is None:
            raise KeyError(analysis_id)
        provider = (provider_factory or build_provider)(settings)
        store.update(
            analysis_id,
            status=AnalysisStatus.RUNNING,
            clear_error=True,
            model_id=provider.model_id,
            provider=provider.name,
        )

        # ---------------------------------------------------------- Stage 1
        if record.stages.classification.status is not StageStatus.COMPLETE:
            store.set_stage(analysis_id, "classification", StageStatus.RUNNING)
            try:
                paths = store.image_paths(analysis_id)
                image_bytes = {
                    asset.id: Path(stored).read_bytes()
                    for asset, stored, _thumb in paths
                }
                result = await classify(
                    analysis=record,
                    metadata=record.metadata,
                    image_bytes=image_bytes,
                    provider=provider,
                    settings=settings,
                )
                store.update(
                    analysis_id,
                    classification=result,
                    model_id=provider.model_id,
                    provider=provider.name,
                )
                store.set_stage(
                    analysis_id,
                    "classification",
                    StageStatus.COMPLETE,
                    message=f"{provider.model_id} returned a validated classification.",
                )
            except ClassificationError as exc:
                store.set_stage(analysis_id, "classification", StageStatus.FAILED, error=str(exc))
                store.update(
                    analysis_id,
                    status=AnalysisStatus.FAILED,
                    error=str(exc),
                    failed_stage="classification",
                )
                return
            except Exception as exc:  # noqa: BLE001
                logger.exception("Unexpected classification failure")
                store.set_stage(analysis_id, "classification", StageStatus.FAILED, error=str(exc))
                store.update(
                    analysis_id,
                    status=AnalysisStatus.FAILED,
                    error=f"Unexpected classification error: {exc}",
                    failed_stage="classification",
                )
                return

        record = store.get(analysis_id)
        assert record is not None

        # ---------------------------------------------------------- Stage 2
        if record.stages.rules.status is not StageStatus.COMPLETE:
            store.set_stage(analysis_id, "rules", StageStatus.RUNNING)
            try:
                rules = rule_registry.evaluate(record)
                store.update(analysis_id, rules=rules.model_dump(mode="json"))
                store.set_stage(
                    analysis_id,
                    "rules",
                    StageStatus.COMPLETE,
                    message=f"{len(rules.flattened_rules())} traceable recommendations generated.",
                )
            except Exception as exc:  # noqa: BLE001
                logger.exception("Rule engine failure")
                store.set_stage(analysis_id, "rules", StageStatus.FAILED, error=str(exc))
                store.update(
                    analysis_id,
                    status=AnalysisStatus.FAILED,
                    error=f"Rule engine error: {exc}",
                    failed_stage="rules",
                )
                return

        record = store.get(analysis_id)
        assert record is not None and record.rules is not None

        # ---------------------------------------------------------- Stage 3
        if record.stages.report.status is not StageStatus.COMPLETE:
            store.set_stage(analysis_id, "report", StageStatus.RUNNING)
            try:
                from ..rules.base import RuleEngineResult

                rules = RuleEngineResult.model_validate(record.rules)
                report = await generate_report(
                    record=record,
                    rules=rules,
                    settings=settings,
                    provider=provider,
                )
                store.update(analysis_id, report=report.model_dump(mode="json"))
                store.set_stage(
                    analysis_id,
                    "report",
                    StageStatus.COMPLETE,
                    message=f"Report {report.report_version} generated ({report.narrative_source}).",
                )
            except Exception as exc:  # noqa: BLE001
                logger.exception("Report generation failure")
                store.set_stage(analysis_id, "report", StageStatus.FAILED, error=str(exc))
                store.update(
                    analysis_id,
                    status=AnalysisStatus.FAILED,
                    error=f"Report generation error: {exc}",
                    failed_stage="report",
                )
                return

        store.update(analysis_id, status=AnalysisStatus.COMPLETE, clear_error=True)
    except PipelineBusyError:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.exception("Pipeline crashed")
        store.update(
            analysis_id,
            status=AnalysisStatus.FAILED,
            error=f"Pipeline error: {exc}",
            failed_stage="pipeline",
        )
    finally:
        _running.discard(analysis_id)
        if provider is not None and hasattr(provider, "aclose"):
            try:
                await provider.aclose()  # type: ignore[attr-defined]
            except Exception:  # noqa: BLE001
                pass


def is_running(analysis_id: str) -> bool:
    return analysis_id in _running
