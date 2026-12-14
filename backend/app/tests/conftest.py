"""Shared test fixtures."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.config import Settings
from app.main import create_app
from app.models.schemas import (
    AnalysisMetadata,
    AnalysisRecord,
    AnalysisStatus,
    ClassificationResult,
    ClassificationStatus,
    ConfidenceBand,
    FabricStructure,
    FabricWeightClass,
    ImageAsset,
    ImageKind,
    ImageSetAssessment,
    KnitStructure,
    ModelProvenance,
    PipelineStages,
    PropertyAssessment,
    StitchAssessment,
    StitchConstruction,
    SurfaceFinish,
    WeaveStructure,
)
from app.rules.base import RuleInputs
from app.services.providers.base import VisionProvider, VisionResponse


def image_bytes(color: tuple[int, int, int] = (180, 170, 200), size: tuple[int, int] = (320, 240)) -> bytes:
    import io

    image = Image.new("RGB", size, color)
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=85)
    return buffer.getvalue()


def assessment(
    prop: str,
    value: str,
    *,
    confidence: ConfidenceBand = ConfidenceBand.MEDIUM,
    status: ClassificationStatus = ClassificationStatus.OBSERVED,
    review: bool = False,
    evidence: str = "Visible yarn interlacing.",
    image_id: str = "img_1",
) -> PropertyAssessment:
    from app.models.schemas import VisualEvidence

    return PropertyAssessment(
        property=prop,
        value=value,
        status=status,
        confidence_band=confidence,
        evidence=[VisualEvidence(observation=evidence, image_ids=[image_id], image_kinds=[ImageKind.MACRO_FABRIC])],
        rationale="Test rationale.",
        missing_information=[],
        human_review_required=review,
    )


def classification_result(
    *,
    analysis_id: str = "ana_test",
    structure: FabricStructure = FabricStructure.WOVEN,
    weave: WeaveStructure = WeaveStructure.TWILL,
    knit: KnitStructure = KnitStructure.NOT_APPLICABLE,
    weight: FabricWeightClass = FabricWeightClass.MEDIUM_WEIGHT,
    stitches: list[StitchConstruction] | None = None,
    finishes: list[SurfaceFinish] | None = None,
    measured_gsm: float | None = None,
) -> ClassificationResult:
    stitch_values = stitches if stitches is not None else [StitchConstruction.LOCKSTITCH]
    finish_values = finishes if finishes is not None else [SurfaceFinish.MERCERISED_SHEEN]
    return ClassificationResult(
        schema_version="1.0.0",
        analysis_id=analysis_id,
        provenance=ModelProvenance(
            provider="stub",
            model_id="stub-vision-1",
            prompt_version="1.0.0",
            schema_version="1.0.0",
            evaluated_at=datetime.now(timezone.utc),
        ),
        structure=assessment("fabric structure", structure.value),
        weave=assessment("weave structure", weave.value),
        knit=assessment("knit structure", knit.value),
        weight=assessment(
            "fabric weight",
            weight.value,
            status=ClassificationStatus.MEASURED if measured_gsm else ClassificationStatus.INFERRED,
            confidence=ConfidenceBand.HIGH if measured_gsm else ConfidenceBand.MEDIUM,
        ),
        surface_finishes=[assessment("surface finish", f.value) for f in finish_values],
        stitches=[
            StitchAssessment(
                property="stitch construction",
                value=s.value,
                status=ClassificationStatus.OBSERVED,
                confidence_band=ConfidenceBand.HIGH,
                evidence=[
                    {
                        "observation": "Two-thread interlacing visible.",
                        "image_ids": ["img_3"],
                        "image_kinds": [ImageKind.SEAM_DETAIL],
                    }
                ],
                rationale="Visible stitch formation.",
                human_review_required=False,
                stitch_class=s,
                iso_reference="ISO 4915:301",
                locations=["side seam"],
            )
            for s in stitch_values
        ],
        construction_observations=["Clean seam allowance."],
        image_quality=ImageSetAssessment(
            quality="good",
            quality_notes=[],
            macro_coverage=True,
            seam_coverage=True,
            full_garment_coverage=True,
            adequate_for_weave=True,
            adequate_for_stitch=True,
        ),
        overall_limitations=["Fibre composition not assessed."],
        review_flags=[],
        measured_gsm=measured_gsm,
        model_summary="A woven twill sample.",
    )


def analysis_record(
    *,
    analysis_id: str = "ana_test",
    classification: ClassificationResult | None = None,
    metadata: AnalysisMetadata | None = None,
) -> AnalysisRecord:
    now = datetime.now(timezone.utc)
    images = [
        ImageAsset(
            id="img_1",
            kind=ImageKind.FULL_GARMENT,
            filename="full.jpg",
            content_type="image/jpeg",
            size_bytes=100,
            width=800,
            height=1000,
            sha256="a" * 64,
            position=0,
        ),
        ImageAsset(
            id="img_2",
            kind=ImageKind.MACRO_FABRIC,
            filename="macro.jpg",
            content_type="image/jpeg",
            size_bytes=100,
            width=1200,
            height=900,
            sha256="b" * 64,
            position=1,
        ),
        ImageAsset(
            id="img_3",
            kind=ImageKind.SEAM_DETAIL,
            filename="seam.jpg",
            content_type="image/jpeg",
            size_bytes=100,
            width=1000,
            height=800,
            sha256="c" * 64,
            position=2,
        ),
    ]
    return AnalysisRecord(
        id=analysis_id,
        created_at=now,
        updated_at=now,
        status=AnalysisStatus.COMPLETE,
        title="Shirt — test",
        metadata=metadata or AnalysisMetadata(garment_category="shirt", fabric_gsm=210),
        images=images,
        stages=PipelineStages(),
        classification=classification
        or classification_result(analysis_id=analysis_id, measured_gsm=210),
        rules=None,
        report=None,
        is_fixture=False,
        model_id="stub-vision-1",
        provider="stub",
    )


def rule_inputs(**overrides: Any) -> RuleInputs:
    base: dict[str, Any] = {
        "analysis_id": "ana_test",
        "structure": "woven",
        "weave": "twill",
        "knit": "not_applicable",
        "weight_class": "medium_weight",
        "measured_gsm": 210.0,
        "surface_finishes": ["mercerised_sheen"],
        "stitches": ["lockstitch"],
        "garment_category": "shirt",
        "intended_use": "formal shirting",
        "fabric_width_cm": 150.0,
        "production_volume_m": 5_000.0,
        "declared_material": "100% cotton",
        "declared_fibers": ["cotton"],
        "cellulosic_declared": True,
        "has_macro": True,
        "has_seam": True,
        "has_full_garment": True,
    }
    base.update(overrides)
    return RuleInputs(**base)


class StubVisionProvider(VisionProvider):
    name = "stub"
    model_id = "stub-vision-1"
    is_fixture = False

    def __init__(self, payload: dict[str, Any] | None = None) -> None:
        self.payload = payload or {
            "structure": {
                "value": "woven",
                "confidence": "high",
                "status": "observed",
                "evidence": [{"observation": "Warp/weft interlacing at right angles.", "image_indices": [2]}],
                "rationale": "Visible interlacing.",
                "missing_information": [],
                "human_review_required": False,
            },
            "weave": {
                "value": "twill",
                "confidence": "medium",
                "status": "observed",
                "evidence": [{"observation": "Diagonal floats.", "image_indices": [2]}],
                "rationale": "Stepped floats.",
                "missing_information": [],
                "human_review_required": True,
            },
            "knit": {
                "value": "not_applicable",
                "confidence": "high",
                "status": "inferred",
                "evidence": [],
                "rationale": "Woven.",
                "missing_information": [],
                "human_review_required": False,
            },
            "weight": {
                "value": "medium_weight",
                "confidence": "medium",
                "status": "inferred",
                "evidence": [{"observation": "Moderate opacity.", "image_indices": [2]}],
                "rationale": "Visual bulk.",
                "missing_information": [],
                "human_review_required": True,
            },
            "surface_finishes": [
                {
                    "value": "mercerised_sheen",
                    "confidence": "low",
                    "status": "inferred",
                    "evidence": [{"observation": "Soft lustre.", "image_indices": [2]}],
                    "rationale": "Sheen.",
                    "missing_information": [],
                    "human_review_required": True,
                }
            ],
            "stitches": [
                {
                    "value": "lockstitch",
                    "locations": ["side seam"],
                    "iso_reference": "ISO 4915:301",
                    "confidence": "high",
                    "status": "observed",
                    "evidence": [{"observation": "Two-thread interlacing.", "image_indices": [3]}],
                    "rationale": "Straight stitching.",
                    "missing_information": [],
                    "human_review_required": False,
                }
            ],
            "construction_observations": ["Clean edge neatening."],
            "image_quality": {
                "quality": "good",
                "notes": [],
                "adequate_for_weave": True,
                "adequate_for_stitch": True,
            },
            "overall_limitations": ["Fibre not assessed."],
            "model_summary": "Woven twill sample with lockstitch seams.",
        }

    async def complete_json(self, request) -> VisionResponse:
        return VisionResponse(
            text=json.dumps(self.payload),
            provider=self.name,
            model_id=self.model_id,
            latency_ms=12,
            usage={"input_tokens": 10, "output_tokens": 20},
        )

    async def complete_text(self, *, system_prompt, user_prompt, session_id, max_output_tokens=700) -> VisionResponse:
        return VisionResponse(
            text=(
                "The sample was visually classified as a woven fabric with a twill weave. "
                "The weight class is a visual inference. The rule engine proposes a machine family "
                "and requires expert review. Fibre composition was not assessed."
            ),
            provider=self.name,
            model_id=self.model_id,
            latency_ms=5,
        )


@pytest.fixture
def test_settings(tmp_path: Path) -> Settings:
    return Settings(
        data_dir=tmp_path / "data",
        samples_dir=Path(__file__).resolve().parents[2] / "data" / "samples",
        provider="fixture",
        model="stub-vision-1",
        allow_fixture_mode=True,
        report_llm_enabled=False,
        max_images_per_analysis=6,
    )


@pytest.fixture
def client(test_settings: Settings) -> TestClient:
    app = create_app(test_settings, provider_factory=lambda _settings: StubVisionProvider())
    with TestClient(app) as test_client:
        yield test_client
