from __future__ import annotations

from app.config import Settings
from app.models.schemas import AnalysisMetadata, FabricStructure, FabricWeightClass, ImageKind
from app.services.validation_service import finalise_classification
from app.tests.conftest import analysis_record

SETTINGS = Settings(provider="fixture", allow_fixture_mode=True, report_llm_enabled=False)


def run(payload, *, record=None, metadata=None):
    record = record or analysis_record()
    return finalise_classification(
        payload,
        analysis_id=record.id,
        images=record.images,
        metadata=metadata or record.metadata,
        settings=SETTINGS,
        provider_name="stub",
        model_id="stub-vision-1",
        is_fixture=False,
        latency_ms=10,
        retries=0,
        usage={},
    )


def base_payload() -> dict:
    return {
        "structure": {
            "value": "woven",
            "confidence": "high",
            "status": "observed",
            "evidence": [{"observation": "Interlacing.", "image_indices": [2]}],
            "rationale": "Visible.",
            "missing_information": [],
            "human_review_required": False,
        },
        "weave": {
            "value": "plain",
            "confidence": "high",
            "status": "observed",
            "evidence": [{"observation": "Checkerboard.", "image_indices": [2]}],
            "rationale": "1/1.",
            "missing_information": [],
            "human_review_required": False,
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
            "confidence": "high",
            "status": "inferred",
            "evidence": [{"observation": "Opaque.", "image_indices": [2]}],
            "rationale": "Visual.",
            "missing_information": [],
            "human_review_required": False,
        },
        "surface_finishes": [],
        "stitches": [],
        "construction_observations": [],
        "image_quality": {"quality": "good", "notes": [], "adequate_for_weave": True, "adequate_for_stitch": True},
        "overall_limitations": [],
        "model_summary": "A woven sample.",
    }


def test_no_macro_image_forces_weave_unknown():
    record = analysis_record()
    record.images = [image for image in record.images if image.kind is not ImageKind.MACRO_FABRIC]
    result = run(base_payload(), record=record)
    assert result.weave.value == "unknown"
    assert result.weave.human_review_required
    assert any("No macro" in flag for flag in result.review_flags)


def test_no_seam_image_returns_no_stitches():
    record = analysis_record()
    record.images = [image for image in record.images if image.kind is not ImageKind.SEAM_DETAIL]
    payload = base_payload()
    payload["stitches"] = [
        {
            "value": "lockstitch",
            "locations": ["side seam"],
            "iso_reference": "ISO 4915:301",
            "confidence": "high",
            "status": "observed",
            "evidence": [{"observation": "Stitch.", "image_indices": [1]}],
            "rationale": "",
            "missing_information": [],
            "human_review_required": False,
        }
    ]
    result = run(payload, record=record)
    assert result.stitches == []
    assert any("No seam-detail" in flag for flag in result.review_flags)


def test_measured_gsm_is_authoritative():
    record = analysis_record()
    metadata = AnalysisMetadata(garment_category="shirt", fabric_gsm=120)
    result = run(base_payload(), record=record, metadata=metadata)
    assert result.weight.value == FabricWeightClass.LIGHTWEIGHT.value
    assert result.weight.status.value == "measured"
    assert result.weight.confidence_band.value == "high"
    assert result.weight.human_review_required is False
    assert result.measured_gsm == 120


def test_visual_weight_cannot_claim_high_confidence():
    from app.models.schemas import AnalysisMetadata

    result = run(base_payload(), metadata=AnalysisMetadata(garment_category="shirt"))
    assert result.weight.status.value == "inferred"
    assert result.weight.confidence_band.value in ("low", "medium")
    assert result.weight.human_review_required


def test_knitted_structure_clears_weave_label():
    payload = base_payload()
    payload["structure"]["value"] = "knitted"
    payload["knit"]["value"] = "jersey"
    result = run(payload)
    assert result.structure.value == FabricStructure.KNITTED.value
    assert result.weave.value == "not_applicable"
    assert any("cleared" in flag.lower() for flag in result.review_flags)


def test_woven_structure_clears_knit_label():
    payload = base_payload()
    payload["knit"]["value"] = "jersey"
    result = run(payload)
    assert result.knit.value == "not_applicable"


def test_unknown_is_not_forced_into_a_prediction():
    payload = base_payload()
    payload["structure"].update({"value": "unknown", "confidence": "high"})
    payload["weave"].update({"value": "unknown", "confidence": "high"})
    result = run(payload)
    assert result.structure.value == "unknown"
    assert result.structure.confidence_band.value == "low"
    assert result.structure.human_review_required


def test_invalid_alias_maps_to_unknown():
    payload = base_payload()
    payload["weave"]["value"] = "herringbone"
    result = run(payload)
    assert result.weave.value == "unknown"


def test_numeric_confidence_is_banded():
    payload = base_payload()
    payload["weave"]["confidence"] = 0.91
    result = run(payload)
    assert result.weave.confidence_band.value == "high"


def test_evidence_indices_map_to_image_ids():
    result = run(base_payload())
    assert result.weave.evidence[0].image_ids == ["img_2"]
    assert result.weave.evidence[0].image_kinds[0] is ImageKind.MACRO_FABRIC
