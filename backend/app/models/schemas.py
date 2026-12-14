"""Versioned domain schemas for FabricSpec.

The schemas deliberately separate what was *observed* from what was
*measured* and what was *inferred*. Confidence is expressed as an ordinal
band, never as a calibrated probability.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ImageKind(str, Enum):
    FULL_GARMENT = "full_garment"
    MACRO_FABRIC = "macro_fabric"
    SEAM_DETAIL = "seam_detail"


IMAGE_KIND_LABELS: dict[ImageKind, str] = {
    ImageKind.FULL_GARMENT: "Full-garment overview",
    ImageKind.MACRO_FABRIC: "Macro fabric close-up",
    ImageKind.SEAM_DETAIL: "Seam / construction detail",
}


class FabricStructure(str, Enum):
    WOVEN = "woven"
    KNITTED = "knitted"
    UNKNOWN = "unknown"


class WeaveStructure(str, Enum):
    PLAIN = "plain"
    TWILL = "twill"
    SATIN = "satin"
    DOBBY = "dobby"
    JACQUARD = "jacquard"
    OTHER = "other"
    NOT_APPLICABLE = "not_applicable"
    UNKNOWN = "unknown"


class KnitStructure(str, Enum):
    JERSEY = "jersey"
    RIB = "rib"
    INTERLOCK = "interlock"
    PURL = "purl"
    OTHER = "other"
    NOT_APPLICABLE = "not_applicable"
    UNKNOWN = "unknown"


class FabricWeightClass(str, Enum):
    LIGHTWEIGHT = "lightweight"
    MEDIUM_WEIGHT = "medium_weight"
    HEAVYWEIGHT = "heavyweight"
    UNKNOWN = "unknown"


class SurfaceFinish(str, Enum):
    BRUSHED_NAPPED = "brushed_napped"
    CALENDERED = "calendered"
    MERCERISED_SHEEN = "mercerised_sheen"
    PRINTED = "printed"
    EMBOSSED = "embossed"
    RAW_UNFINISHED = "raw_unfinished"
    OTHER = "other"
    UNKNOWN = "unknown"


class StitchConstruction(str, Enum):
    LOCKSTITCH = "lockstitch"
    OVERLOCK = "overlock"
    COVERSTITCH = "coverstitch"
    CHAINSTITCH = "chainstitch"
    FLATSEAM = "flatseam"
    OTHER = "other"
    UNKNOWN = "unknown"


ISO_STITCH_CODES: dict[StitchConstruction, str] = {
    StitchConstruction.LOCKSTITCH: "ISO 4915:301",
    StitchConstruction.CHAINSTITCH: "ISO 4915:401",
    StitchConstruction.OVERLOCK: "ISO 4915:504 / 514",
    StitchConstruction.COVERSTITCH: "ISO 4915:602 / 605",
    StitchConstruction.FLATSEAM: "ISO 4915:607 (covering chain)",
    StitchConstruction.OTHER: "Other / confirm from sample",
    StitchConstruction.UNKNOWN: "Unknown",
}

WEIGHT_BANDS: list[tuple[FabricWeightClass, float | None, float | None]] = [
    (FabricWeightClass.LIGHTWEIGHT, None, 150.0),
    (FabricWeightClass.MEDIUM_WEIGHT, 150.0, 300.0),
    (FabricWeightClass.HEAVYWEIGHT, 300.0, None),
]


def weight_class_from_gsm(gsm: float) -> FabricWeightClass:
    if gsm < 150:
        return FabricWeightClass.LIGHTWEIGHT
    if gsm <= 300:
        return FabricWeightClass.MEDIUM_WEIGHT
    return FabricWeightClass.HEAVYWEIGHT


class ClassificationStatus(str, Enum):
    OBSERVED = "observed"
    MEASURED = "measured"
    INFERRED = "inferred"
    UNKNOWN = "unknown"


class ConfidenceBand(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ImageAsset(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    kind: ImageKind
    filename: str
    content_type: str
    size_bytes: int
    width: int
    height: int
    sha256: str
    source_url: str | None = None
    attribution: str | None = None
    position: int = 0

    @property
    def label(self) -> str:
        return IMAGE_KIND_LABELS[self.kind]


class AnalysisMetadata(BaseModel):
    garment_category: str | None = None
    intended_use: str | None = None
    garment_weight_g: float | None = Field(default=None, ge=0, le=100_000)
    fabric_gsm: float | None = Field(default=None, ge=1, le=5_000)
    fabric_width_cm: float | None = Field(default=None, ge=1, le=1_000)
    production_volume_m: float | None = Field(default=None, ge=0, le=100_000_000)
    care_label_text: str | None = None
    declared_material: str | None = None
    notes: str | None = None

    @field_validator(
        "garment_category",
        "intended_use",
        "care_label_text",
        "declared_material",
        "notes",
        mode="before",
    )
    @classmethod
    def _clean_text(cls, value: object) -> object:
        if isinstance(value, str):
            cleaned = value.strip()
            return cleaned or None
        return value

    def missing_fields(self) -> list[str]:
        labels = {
            "garment_category": "Garment category",
            "intended_use": "Intended use",
            "garment_weight_g": "Measured garment weight",
            "fabric_gsm": "Measured fabric GSM",
            "fabric_width_cm": "Fabric width",
            "production_volume_m": "Production volume",
            "care_label_text": "Care-label text",
            "declared_material": "Declared material",
        }
        return [label for field, label in labels.items() if getattr(self, field) in (None, "")]


class VisualEvidence(BaseModel):
    observation: str
    image_ids: list[str] = Field(default_factory=list)
    image_kinds: list[ImageKind] = Field(default_factory=list)


class PropertyAssessment(BaseModel):
    property: str
    value: str
    status: ClassificationStatus
    confidence_band: ConfidenceBand = ConfidenceBand.LOW
    evidence: list[VisualEvidence] = Field(default_factory=list)
    rationale: str = ""
    missing_information: list[str] = Field(default_factory=list)
    human_review_required: bool = False

    @field_validator("confidence_band", mode="before")
    @classmethod
    def _band_alias(cls, value: object) -> object:
        if isinstance(value, str):
            aliases = {
                "moderate": "medium",
                "uncertain": "low",
                "very low": "low",
                "very high": "high",
                "none": "low",
                "unknown": "low",
            }
            return aliases.get(value.strip().lower(), value.strip().lower())
        return value


class StitchAssessment(PropertyAssessment):
    stitch_class: StitchConstruction = StitchConstruction.UNKNOWN
    iso_reference: str = "Unknown"
    locations: list[str] = Field(default_factory=list)


class ImageSetAssessment(BaseModel):
    quality: Literal["good", "limited", "poor", "unknown"] = "unknown"
    quality_notes: list[str] = Field(default_factory=list)
    macro_coverage: bool = False
    seam_coverage: bool = False
    full_garment_coverage: bool = False
    adequate_for_weave: bool = False
    adequate_for_stitch: bool = False


class ModelProvenance(BaseModel):
    provider: str
    model_id: str
    prompt_version: str
    schema_version: str
    evaluated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    latency_ms: int | None = None
    retries: int = 0
    usage: dict[str, object] = Field(default_factory=dict)
    is_fixture: bool = False
    notes: list[str] = Field(default_factory=list)


class ClassificationResult(BaseModel):
    schema_version: str
    analysis_id: str
    provenance: ModelProvenance
    structure: PropertyAssessment
    weave: PropertyAssessment
    knit: PropertyAssessment
    weight: PropertyAssessment
    surface_finishes: list[PropertyAssessment] = Field(default_factory=list)
    stitches: list[StitchAssessment] = Field(default_factory=list)
    construction_observations: list[str] = Field(default_factory=list)
    image_quality: ImageSetAssessment
    overall_limitations: list[str] = Field(default_factory=list)
    review_flags: list[str] = Field(default_factory=list)
    measured_gsm: float | None = None
    model_summary: str = ""

    def as_summary(self) -> dict[str, object]:
        return {
            "structure": self.structure.value,
            "weave": self.weave.value,
            "knit": self.knit.value,
            "weight": self.weight.value,
            "surface_finishes": [f.value for f in self.surface_finishes],
            "stitches": [s.stitch_class.value for s in self.stitches],
            "review_flags": len(self.review_flags),
        }


class AnalysisStatus(str, Enum):
    DRAFT = "draft"
    RUNNING = "running"
    COMPLETE = "complete"
    FAILED = "failed"


class StageStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETE = "complete"
    FAILED = "failed"
    SKIPPED = "skipped"


class StageState(BaseModel):
    key: Literal["classification", "rules", "report"]
    label: str
    status: StageStatus = StageStatus.PENDING
    started_at: datetime | None = None
    completed_at: datetime | None = None
    duration_ms: int | None = None
    error: str | None = None
    message: str | None = None


class PipelineStages(BaseModel):
    classification: StageState = Field(
        default_factory=lambda: StageState(key="classification", label="Visual classification")
    )
    rules: StageState = Field(default_factory=lambda: StageState(key="rules", label="Manufacturing rules"))
    report: StageState = Field(default_factory=lambda: StageState(key="report", label="Specification report"))


class AnalysisRecord(BaseModel):
    id: str
    created_at: datetime
    updated_at: datetime
    status: AnalysisStatus
    title: str
    metadata: AnalysisMetadata
    images: list[ImageAsset]
    stages: PipelineStages
    classification: ClassificationResult | None = None
    rules: dict[str, object] | None = None
    report: dict[str, object] | None = None
    error: str | None = None
    failed_stage: str | None = None
    is_fixture: bool = False
    model_id: str | None = None
    provider: str | None = None

    def counts(self) -> dict[str, int]:
        by_kind = {kind.value: 0 for kind in ImageKind}
        for image in self.images:
            by_kind[image.kind.value] += 1
        return by_kind

    def review_count(self) -> int:
        if not self.classification:
            return 0
        count = len(self.classification.review_flags)
        for prop in (
            self.classification.structure,
            self.classification.weave,
            self.classification.knit,
            self.classification.weight,
        ):
            count += int(prop.human_review_required)
        count += sum(int(item.human_review_required) for item in self.classification.surface_finishes)
        count += sum(int(item.human_review_required) for item in self.classification.stitches)
        return count


class AnalysisSummary(BaseModel):
    id: str
    created_at: datetime
    updated_at: datetime
    status: AnalysisStatus
    title: str
    structure: str | None = None
    weave: str | None = None
    weight: str | None = None
    garment_category: str | None = None
    image_count: int
    review_flags: int = 0
    is_fixture: bool = False
    model_id: str | None = None
    thumbnail_url: str | None = None


class AnalysisCreateResponse(BaseModel):
    id: str
    status: AnalysisStatus
    title: str
    images: list[ImageAsset]


class ProviderStatus(BaseModel):
    provider: str
    model: str
    configured: bool
    fixture_mode: bool
    message: str
    checked_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ErrorResponse(BaseModel):
    detail: str
    code: str = "error"
