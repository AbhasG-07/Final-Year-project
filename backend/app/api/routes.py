"""HTTP API routes."""

from __future__ import annotations

import io
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Any
from urllib.parse import urlparse

from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
import qrcode
from pydantic import ValidationError

from ..config import Settings
from ..models.schemas import (
    AnalysisCreateResponse,
    AnalysisMetadata,
    AnalysisRecord,
    AnalysisStatus,
    AnalysisSummary,
    ErrorResponse,
    ImageKind,
    ProviderStatus,
)
from ..rules import rule_registry
from ..rules.base import ENGINE_VERSION, RuleEngineResult
from ..services.image_service import ImageValidationError, delete_analysis_files, save_image
from ..services.pipeline import is_running, run_pipeline
from ..services.sample_service import SampleError, get_sample, list_samples
from ..services.providers import build_provider
from ..services.providers.base import ProviderError
from ..services.report_service import ReportDocument, export_json, render_pdf
from ..services.store import Store

logger = logging.getLogger("fabricspec.api")
router = APIRouter(prefix="/api")


def _settings(request: Request) -> Settings:
    return request.app.state.settings


def _store(request: Request) -> Store:
    return request.app.state.store


def _provider_factory(request: Request):
    return request.app.state.provider_factory


def _ensure_provider(request: Request) -> None:
    factory = _provider_factory(request)
    try:
        factory(_settings(request))
    except ProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/health")
async def health(request: Request) -> dict[str, Any]:
    store = _store(request)
    return {
        "status": "ok",
        "app": _settings(request).app_name,
        "version": _settings(request).app_version,
        "database": str(store.db_path),
        "provider": _settings(request).provider,
        "provider_configured": _settings(request).provider_configured,
        "engine_version": ENGINE_VERSION,
        "time": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/config")
async def config(request: Request) -> dict[str, Any]:
    settings = _settings(request)
    return {
        **settings.public_config(),
        "taxonomy": {
            "structure": ["woven", "knitted", "unknown"],
            "weave": ["plain", "twill", "satin", "dobby", "jacquard", "other", "not_applicable", "unknown"],
            "knit": ["jersey", "rib", "interlock", "purl", "other", "not_applicable", "unknown"],
            "weight": ["lightweight", "medium_weight", "heavyweight", "unknown"],
            "surface_finish": [
                "brushed_napped",
                "calendered",
                "mercerised_sheen",
                "printed",
                "embossed",
                "raw_unfinished",
                "other",
                "unknown",
            ],
            "stitch": ["lockstitch", "overlock", "coverstitch", "chainstitch", "flatseam", "other", "unknown"],
        },
        "imageKinds": [
            {"value": kind.value, "label": label}
            for kind, label in (
                (ImageKind.FULL_GARMENT, "Full-garment overview"),
                (ImageKind.MACRO_FABRIC, "Macro fabric close-up"),
                (ImageKind.SEAM_DETAIL, "Seam / construction detail"),
            )
        ],
        "ruleCount": len(rule_registry.all_rule_ids()),
        "engineVersion": ENGINE_VERSION,
        "fibreIdentification": "deferred",
        "fineTuning": False,
    }


@router.get("/provider/status", response_model=ProviderStatus)
async def provider_status(request: Request) -> ProviderStatus:
    settings = _settings(request)
    if settings.fixture_mode_active:
        return ProviderStatus(
            provider=settings.provider,
            model=settings.model,
            configured=True,
            fixture_mode=True,
            message="Fixture mode is active. Results are labelled demonstrations and no model is called.",
        )
    if not settings.provider_configured:
        return ProviderStatus(
            provider=settings.provider,
            model=settings.model,
            configured=False,
            fixture_mode=False,
            message=(
                "No API key is configured. Set FABRICSPEC_OPENCODE_API_KEY in the backend environment. "
                "The application will not fabricate predictions without a provider."
            ),
        )
    return ProviderStatus(
        provider=settings.provider,
        model=settings.model,
        configured=True,
        fixture_mode=False,
        message=f"{settings.provider} is configured with model {settings.model}.",
    )


@router.get("/stats")
async def stats(request: Request) -> dict[str, Any]:
    return _store(request).stats()


@router.get("/rules")
async def rules_catalog() -> dict[str, Any]:
    return {
        "engine_version": ENGINE_VERSION,
        "rule_ids": rule_registry.all_rule_ids(),
        "note": "Only rules that fire are returned with an analysis. This is the declared rule catalogue.",
    }


def _parse_attributions(raw: str) -> dict[str, list[dict[str, str | None]]]:
    if not raw.strip():
        return {}
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail=f"attributions is not valid JSON: {exc}") from exc
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="attributions must be a JSON object keyed by image kind.")
    cleaned: dict[str, list[dict[str, str | None]]] = {}
    for kind, items in payload.items():
        if not isinstance(items, list):
            continue
        cleaned[kind] = [
            {
                "source_url": (item.get("sourceUrl") or item.get("source_url") or None)
                if isinstance(item, dict)
                else None,
                "attribution": (item.get("attribution") or None) if isinstance(item, dict) else None,
            }
            for item in items
        ]
    return cleaned


@router.post("/analyses", response_model=AnalysisCreateResponse, status_code=201)
async def create_analysis(
    request: Request,
    background_tasks: BackgroundTasks,
    metadata: Annotated[str, Form()] = "{}",
    attributions: Annotated[str, Form()] = "{}",
    auto_run: Annotated[bool, Form()] = True,
    full_garment: Annotated[list[UploadFile], File()] = [],
    macro_fabric: Annotated[list[UploadFile], File()] = [],
    seam_detail: Annotated[list[UploadFile], File()] = [],
) -> AnalysisCreateResponse:
    settings = _settings(request)
    store = _store(request)
    _ensure_provider(request)

    try:
        meta = AnalysisMetadata.model_validate_json(metadata)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=json.loads(exc.json())) from exc

    groups: list[tuple[ImageKind, list[UploadFile]]] = [
        (ImageKind.FULL_GARMENT, full_garment),
        (ImageKind.MACRO_FABRIC, macro_fabric),
        (ImageKind.SEAM_DETAIL, seam_detail),
    ]
    total = sum(len(files) for _, files in groups)
    if total == 0:
        raise HTTPException(
            status_code=400,
            detail="Upload at least one image: a full-garment overview, macro close-up, or seam detail.",
        )
    if total > settings.max_images_per_analysis:
        raise HTTPException(
            status_code=400,
            detail=f"At most {settings.max_images_per_analysis} images are allowed per analysis.",
        )

    parsed_attributions = _parse_attributions(attributions)
    analysis_id = f"ana_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}_{__import__('uuid').uuid4().hex[:6]}"
    label = (meta.garment_category or "Garment sample").strip().title()
    title = f"{label} — {datetime.now(timezone.utc).strftime('%d %b %Y, %H:%M UTC')}"

    store.create(analysis_id=analysis_id, title=title, metadata=meta, is_fixture=settings.provider == "fixture")
    saved: list[tuple[Any, Path, Path]] = []
    position = 0
    try:
        for kind, files in groups:
            kind_attr = parsed_attributions.get(kind.value, [])
            for index, upload in enumerate(files):
                content_type = (upload.content_type or "").lower()
                data = await upload.read()
                attribution = kind_attr[index] if index < len(kind_attr) else {}
                asset, stored, thumb = save_image(
                    analysis_id=analysis_id,
                    kind=kind,
                    filename=upload.filename or "upload",
                    content_type=content_type,
                    data=data,
                    position=position,
                    settings=settings,
                    source_url=attribution.get("source_url"),
                    attribution=attribution.get("attribution"),
                )
                saved.append((asset, stored, thumb))
                position += 1
        store.add_images(analysis_id, saved)
    except ImageValidationError as exc:
        delete_analysis_files(analysis_id, settings)
        store.delete(analysis_id)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception:
        delete_analysis_files(analysis_id, settings)
        store.delete(analysis_id)
        raise

    record = store.get(analysis_id)
    assert record is not None
    if auto_run:
        if is_running(analysis_id):
            raise HTTPException(status_code=409, detail="This analysis is already running.")
        background_tasks.add_task(
            run_pipeline,
            analysis_id,
            store=store,
            settings=settings,
            provider_factory=_provider_factory(request),
        )
    return AnalysisCreateResponse(
        id=record.id,
        status=record.status,
        title=record.title,
        images=record.images,
    )


@router.get("/analyses", response_model=list[AnalysisSummary])
async def list_analyses(
    request: Request,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[AnalysisSummary]:
    return _store(request).list(limit=limit, offset=offset)


@router.get("/analyses/{analysis_id}", response_model=AnalysisRecord)
async def get_analysis(request: Request, analysis_id: str) -> AnalysisRecord:
    record = _store(request).get(analysis_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    return record


@router.get("/analyses/{analysis_id}/status")
async def get_status(request: Request, analysis_id: str) -> dict[str, Any]:
    record = _store(request).get(analysis_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    complete = sum(1 for stage in record.stages.model_dump().values() if stage["status"] == "complete")
    progress = {0: 0, 1: 20, 2: 55, 3: 85}.get(complete, 0)
    if record.status is AnalysisStatus.COMPLETE:
        progress = 100
    return {
        "id": record.id,
        "status": record.status.value,
        "stages": record.stages.model_dump(mode="json"),
        "progress": progress,
        "error": record.error,
        "failed_stage": record.failed_stage,
        "is_fixture": record.is_fixture,
        "model_id": record.model_id,
        "review_flags": (record.classification.review_flags if record.classification else []),
    }


@router.post("/analyses/{analysis_id}/run", status_code=202)
async def run_analysis(
    request: Request,
    analysis_id: str,
    background_tasks: BackgroundTasks,
) -> dict[str, str]:
    store = _store(request)
    record = store.get(analysis_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    if is_running(analysis_id) or record.status is AnalysisStatus.RUNNING:
        raise HTTPException(status_code=409, detail="This analysis is already running.")
    _ensure_provider(request)
    if record.status is AnalysisStatus.COMPLETE:
        raise HTTPException(status_code=409, detail="This analysis is already complete. Use retry to re-run it.")
    if record.classification is None:
        store.reset_stages(analysis_id)
    background_tasks.add_task(
        run_pipeline,
        analysis_id,
        store=store,
        settings=_settings(request),
        provider_factory=_provider_factory(request),
    )
    return {"status": "queued", "id": analysis_id}


@router.post("/analyses/{analysis_id}/retry", status_code=202)
async def retry_analysis(
    request: Request,
    analysis_id: str,
    background_tasks: BackgroundTasks,
) -> dict[str, str]:
    store = _store(request)
    record = store.get(analysis_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    if is_running(analysis_id):
        raise HTTPException(status_code=409, detail="This analysis is already running.")
    _ensure_provider(request)
    store.reset_stages(analysis_id)
    background_tasks.add_task(
        run_pipeline,
        analysis_id,
        store=store,
        settings=_settings(request),
        provider_factory=_provider_factory(request),
    )
    return {"status": "queued", "id": analysis_id}


@router.delete("/analyses/{analysis_id}", status_code=204)
async def delete_analysis(request: Request, analysis_id: str) -> Response:
    store = _store(request)
    record = store.get(analysis_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    if is_running(analysis_id):
        raise HTTPException(status_code=409, detail="Cannot delete an analysis while it is running.")
    delete_analysis_files(analysis_id, _settings(request))
    store.delete(analysis_id)
    return Response(status_code=204)


@router.get("/analyses/{analysis_id}/images/{image_id}")
async def get_image(request: Request, analysis_id: str, image_id: str, thumbnail: bool = False) -> FileResponse:
    store = _store(request)
    record = store.get(analysis_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    for asset, stored, thumb in store.image_paths(analysis_id):
        if asset.id == image_id:
            path = Path(thumb if thumbnail else stored)
            if not path.exists():
                raise HTTPException(status_code=404, detail="Image file missing.")
            return FileResponse(
                path,
                media_type="image/jpeg",
                headers={"Cache-Control": "private, max-age=3600"},
            )
    raise HTTPException(status_code=404, detail="Image not found.")


def _rules_for(record: AnalysisRecord) -> RuleEngineResult:
    if not record.rules:
        raise HTTPException(status_code=409, detail="Rule engine output is not available yet.")
    return RuleEngineResult.model_validate(record.rules)


def _report_for(record: AnalysisRecord) -> ReportDocument:
    if not record.report:
        raise HTTPException(status_code=409, detail="Report is not available yet.")
    return ReportDocument.model_validate(record.report)


@router.get("/analyses/{analysis_id}/report")
async def get_report(request: Request, analysis_id: str) -> dict[str, Any]:
    record = _store(request).get(analysis_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    report = _report_for(record)
    return {
        "report": report.model_dump(mode="json"),
        "classification": record.classification.model_dump(mode="json") if record.classification else None,
        "rules": record.rules,
    }


@router.get("/analyses/{analysis_id}/report.pdf")
async def download_pdf(request: Request, analysis_id: str) -> Response:
    store = _store(request)
    record = store.get(analysis_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    report = _report_for(record)
    rules = _rules_for(record)
    try:
        payload = render_pdf(report, record, rules, _settings(request))
    except Exception as exc:  # noqa: BLE001
        logger.exception("PDF rendering failed")
        raise HTTPException(status_code=500, detail=f"PDF rendering failed: {exc}") from exc
    filename = f"fabricspec-{analysis_id}.pdf"
    return Response(
        content=payload,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/analyses/{analysis_id}/report.json")
async def download_json(request: Request, analysis_id: str) -> JSONResponse:
    store = _store(request)
    record = store.get(analysis_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    report = _report_for(record)
    rules = _rules_for(record)
    payload = export_json(report, record, rules)
    filename = f"fabricspec-{analysis_id}.json"
    return JSONResponse(
        content=payload,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

@router.get("/samples")
async def samples(request: Request) -> list[dict[str, Any]]:
    return list_samples(_settings(request))


@router.post("/samples/{sample_id}/analyse", response_model=AnalysisCreateResponse, status_code=201)
async def analyse_sample(
    request: Request,
    sample_id: str,
    background_tasks: BackgroundTasks,
) -> AnalysisCreateResponse:
    settings = _settings(request)
    store = _store(request)
    _ensure_provider(request)
    try:
        sample = get_sample(settings, sample_id)
    except SampleError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    try:
        meta = AnalysisMetadata.model_validate(sample.get("metadata") or {})
    except ValidationError as exc:
        raise HTTPException(status_code=500, detail="Sample metadata is invalid.") from exc

    analysis_id = f"ana_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}_{__import__('uuid').uuid4().hex[:6]}"
    title = str(sample.get("name") or "Demonstration sample")
    store.create(
        analysis_id=analysis_id,
        title=title,
        metadata=meta,
        is_fixture=settings.provider == "fixture",
    )
    saved: list[tuple[Any, Path, Path]] = []
    try:
        for position, image in enumerate(sample["images"]):
            filename = str(image["file"])
            content_type = "image/png" if filename.lower().endswith(".png") else "image/webp" if filename.lower().endswith(".webp") else "image/jpeg"
            asset, stored, thumb = save_image(
                analysis_id=analysis_id,
                kind=ImageKind(str(image["kind"])),
                filename=filename,
                content_type=content_type,
                data=Path(image["path"]).read_bytes(),
                position=position,
                settings=settings,
                source_url=image.get("source_url"),
                attribution=image.get("attribution"),
            )
            saved.append((asset, stored, thumb))
        store.add_images(analysis_id, saved)
    except Exception as exc:
        delete_analysis_files(analysis_id, settings)
        store.delete(analysis_id)
        raise HTTPException(status_code=500, detail=f"Could not load the sample: {exc}") from exc

    record = store.get(analysis_id)
    assert record is not None
    background_tasks.add_task(
        run_pipeline,
        analysis_id,
        store=store,
        settings=settings,
        provider_factory=_provider_factory(request),
    )
    return AnalysisCreateResponse(id=record.id, status=record.status, title=record.title, images=record.images)

@router.get("/qr")
async def qr_code(url: str) -> Response:
    """Generate a QR code for a public deployment or LAN URL.

    This does not fetch the URL; it only renders the string. Use it on a slide
    so judges can open the deployed app on a phone.
    """
    cleaned = url.strip()
    parsed = urlparse(cleaned)
    if parsed.scheme not in ("http", "https") or not parsed.netloc or len(cleaned) > 500:
        raise HTTPException(status_code=400, detail="Provide an absolute http(s) URL up to 500 characters.")
    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=2)
    qr.add_data(cleaned)
    qr.make(fit=True)
    image = qr.make_image(fill_color="#26241F", back_color="#FFFDF9")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return Response(
        content=buffer.getvalue(),
        media_type="image/png",
        headers={"Cache-Control": "public, max-age=300"},
    )

