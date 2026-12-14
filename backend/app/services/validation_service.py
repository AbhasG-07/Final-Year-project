"""Validation and post-processing of raw VLM classifications.

This layer is intentionally conservative. It does not trust the model to
respect the taxonomy or the evidence requirements: values are normalised,
missing evidence is enforced, measured metadata overrides visual guesses, and
anything uncertain is explicitly flagged for human review.
"""

from __future__ import annotations

from typing import Any, TypeVar

from ..config import Settings
from ..models.schemas import (
    AnalysisMetadata,
    ClassificationResult,
    ClassificationStatus,
    ConfidenceBand,
    FabricStructure,
    FabricWeightClass,
    ImageAsset,
    ImageKind,
    ImageSetAssessment,
    ISO_STITCH_CODES,
    KnitStructure,
    ModelProvenance,
    PropertyAssessment,
    StitchAssessment,
    StitchConstruction,
    SurfaceFinish,
    VisualEvidence,
    WeaveStructure,
    weight_class_from_gsm,
)
from .prompts import PROMPT_VERSION

EnumT = TypeVar("EnumT")

STRUCTURE_ALIASES = {
    "woven": FabricStructure.WOVEN,
    "weave": FabricStructure.WOVEN,
    "wovens": FabricStructure.WOVEN,
    "knitted": FabricStructure.KNITTED,
    "knit": FabricStructure.KNITTED,
    "knits": FabricStructure.KNITTED,
    "jersey": FabricStructure.KNITTED,
    "unknown": FabricStructure.UNKNOWN,
    "uncertain": FabricStructure.UNKNOWN,
    "not_sure": FabricStructure.UNKNOWN,
}

WEAVE_ALIASES = {
    "plain": WeaveStructure.PLAIN,
    "plain_weave": WeaveStructure.PLAIN,
    "tabby": WeaveStructure.PLAIN,
    "twill": WeaveStructure.TWILL,
    "twill_weave": WeaveStructure.TWILL,
    "satin": WeaveStructure.SATIN,
    "sateen": WeaveStructure.SATIN,
    "dobby": WeaveStructure.DOBBY,
    "jacquard": WeaveStructure.JACQUARD,
    "other": WeaveStructure.OTHER,
    "not_applicable": WeaveStructure.NOT_APPLICABLE,
    "n/a": WeaveStructure.NOT_APPLICABLE,
    "na": WeaveStructure.NOT_APPLICABLE,
    "not_applicable_knit": WeaveStructure.NOT_APPLICABLE,
    "unknown": WeaveStructure.UNKNOWN,
    "unclear": WeaveStructure.UNKNOWN,
    "uncertain": WeaveStructure.UNKNOWN,
}

KNIT_ALIASES = {
    "jersey": KnitStructure.JERSEY,
    "single_jersey": KnitStructure.JERSEY,
    "stockinette": KnitStructure.JERSEY,
    "rib": KnitStructure.RIB,
    "ribbed": KnitStructure.RIB,
    "1x1_rib": KnitStructure.RIB,
    "interlock": KnitStructure.INTERLOCK,
    "purl": KnitStructure.PURL,
    "other": KnitStructure.OTHER,
    "not_applicable": KnitStructure.NOT_APPLICABLE,
    "n/a": KnitStructure.NOT_APPLICABLE,
    "na": KnitStructure.NOT_APPLICABLE,
    "unknown": KnitStructure.UNKNOWN,
    "unclear": KnitStructure.UNKNOWN,
}

WEIGHT_ALIASES = {
    "lightweight": FabricWeightClass.LIGHTWEIGHT,
    "light": FabricWeightClass.LIGHTWEIGHT,
    "light_weight": FabricWeightClass.LIGHTWEIGHT,
    "medium": FabricWeightClass.MEDIUM_WEIGHT,
    "medium_weight": FabricWeightClass.MEDIUM_WEIGHT,
    "mediumweight": FabricWeightClass.MEDIUM_WEIGHT,
    "medium-weight": FabricWeightClass.MEDIUM_WEIGHT,
    "heavyweight": FabricWeightClass.HEAVYWEIGHT,
    "heavy": FabricWeightClass.HEAVYWEIGHT,
    "heavy_weight": FabricWeightClass.HEAVYWEIGHT,
    "unknown": FabricWeightClass.UNKNOWN,
    "uncertain": FabricWeightClass.UNKNOWN,
}

FINISH_ALIASES = {
    "brushed_napped": SurfaceFinish.BRUSHED_NAPPED,
    "brushed": SurfaceFinish.BRUSHED_NAPPED,
    "napped": SurfaceFinish.BRUSHED_NAPPED,
    "flannel": SurfaceFinish.BRUSHED_NAPPED,
    "calendered": SurfaceFinish.CALENDERED,
    "calendering": SurfaceFinish.CALENDERED,
    "mercerised_sheen": SurfaceFinish.MERCERISED_SHEEN,
    "mercerized_sheen": SurfaceFinish.MERCERISED_SHEEN,
    "mercerised": SurfaceFinish.MERCERISED_SHEEN,
    "mercerized": SurfaceFinish.MERCERISED_SHEEN,
    "printed": SurfaceFinish.PRINTED,
    "print": SurfaceFinish.PRINTED,
    "embossed": SurfaceFinish.EMBOSSED,
    "raw_unfinished": SurfaceFinish.RAW_UNFINISHED,
    "raw": SurfaceFinish.RAW_UNFINISHED,
    "unfinished": SurfaceFinish.RAW_UNFINISHED,
    "other": SurfaceFinish.OTHER,
    "unknown": SurfaceFinish.UNKNOWN,
}

STITCH_ALIASES = {
    "lockstitch": StitchConstruction.LOCKSTITCH,
    "lock_stitch": StitchConstruction.LOCKSTITCH,
    "lock stitch": StitchConstruction.LOCKSTITCH,
    "301": StitchConstruction.LOCKSTITCH,
    "overlock": StitchConstruction.OVERLOCK,
    "overlocked": StitchConstruction.OVERLOCK,
    "overedge": StitchConstruction.OVERLOCK,
    "serged": StitchConstruction.OVERLOCK,
    "504": StitchConstruction.OVERLOCK,
    "514": StitchConstruction.OVERLOCK,
    "coverstitch": StitchConstruction.COVERSTITCH,
    "cover_stitch": StitchConstruction.COVERSTITCH,
    "cover stitch": StitchConstruction.COVERSTITCH,
    "602": StitchConstruction.COVERSTITCH,
    "605": StitchConstruction.COVERSTITCH,
    "chainstitch": StitchConstruction.CHAINSTITCH,
    "chain_stitch": StitchConstruction.CHAINSTITCH,
    "chain stitch": StitchConstruction.CHAINSTITCH,
    "401": StitchConstruction.CHAINSTITCH,
    "flatseam": StitchConstruction.FLATSEAM,
    "flat_seam": StitchConstruction.FLATSEAM,
    "flatlock": StitchConstruction.FLATSEAM,
    "flat_lock": StitchConstruction.FLATSEAM,
    "607": StitchConstruction.FLATSEAM,
    "other": StitchConstruction.OTHER,
    "unknown": StitchConstruction.UNKNOWN,
}

STATUS_ALIASES = {
    "observed": ClassificationStatus.OBSERVED,
    "visible": ClassificationStatus.OBSERVED,
    "measured": ClassificationStatus.MEASURED,
    "inferred": ClassificationStatus.INFERRED,
    "estimated": ClassificationStatus.INFERRED,
    "unknown": ClassificationStatus.UNKNOWN,
    "uncertain": ClassificationStatus.UNKNOWN,
}


def _clean_key(value: object) -> str:
    if not isinstance(value, str):
        return ""
    return value.strip().lower().replace("-", "_")


def _confidence(value: object) -> ConfidenceBand:
    if isinstance(value, (int, float)):
        if value >= 0.8:
            return ConfidenceBand.HIGH
        if value >= 0.55:
            return ConfidenceBand.MEDIUM
        return ConfidenceBand.LOW
    key = _clean_key(value)
    if key in ("high", "strong", "very_high", "very high"):
        return ConfidenceBand.HIGH
    if key in ("medium", "moderate", "medium_high", "moderate_confidence"):
        return ConfidenceBand.MEDIUM
    return ConfidenceBand.LOW


def _status(value: object, default: ClassificationStatus) -> ClassificationStatus:
    return STATUS_ALIASES.get(_clean_key(value), default)


def _evidence(
    block: dict[str, Any],
    id_by_index: dict[int, str],
    image_by_id: dict[str, ImageAsset],
) -> list[VisualEvidence]:
    items: list[VisualEvidence] = []
    for raw in block.get("evidence") or []:
        if not isinstance(raw, dict):
            continue
        observation = str(raw.get("observation") or "").strip()
        if not observation:
            continue
        indices = raw.get("image_indices") or raw.get("images") or []
        if isinstance(indices, int):
            indices = [indices]
        image_ids: list[str] = []
        kinds: list[ImageKind] = []
        for index in indices if isinstance(indices, list) else []:
            try:
                image_id = id_by_index.get(int(index))
            except (TypeError, ValueError):
                image_id = None
            if image_id:
                image_ids.append(image_id)
                kinds.append(image_by_id[image_id].kind)
        items.append(
            VisualEvidence(observation=observation, image_ids=image_ids, image_kinds=kinds)
        )
    return items


def _normalise_value(value: object, aliases: dict[str, EnumT], fallback: EnumT) -> EnumT:
    key = _clean_key(value)
    return aliases.get(key, aliases.get(key.replace(" ", "_"), fallback))


def _assessment(
    raw: object,
    *,
    property_name: str,
    aliases: dict[str, EnumT],
    fallback: EnumT,
    id_by_index: dict[int, str],
    image_by_id: dict[str, ImageAsset],
    macro_available: bool,
    force_unknown_reason: str | None = None,
    default_status: ClassificationStatus = ClassificationStatus.INFERRED,
) -> tuple[PropertyAssessment, EnumT]:
    block = raw if isinstance(raw, dict) else {}
    value = _normalise_value(block.get("value"), aliases, fallback)
    if force_unknown_reason:
        value = aliases["unknown"]
    status = _status(block.get("status"), default_status)
    confidence = _confidence(block.get("confidence"))
    evidence = _evidence(block, id_by_index, image_by_id)
    missing = [str(x) for x in (block.get("missing_information") or []) if str(x).strip()]
    rationale = str(block.get("rationale") or "").strip()
    review = bool(block.get("human_review_required"))

    is_unknown = value in (aliases["unknown"],)
    if is_unknown:
        status = ClassificationStatus.UNKNOWN
        confidence = ConfidenceBand.LOW
        review = True
    elif status is ClassificationStatus.UNKNOWN:
        status = default_status
    if status is ClassificationStatus.MEASURED and property_name != "fabric weight":
        status = ClassificationStatus.INFERRED
    if not macro_available and property_name in ("weave structure", "knit structure"):
        review = True
        confidence = ConfidenceBand.LOW
    if confidence is ConfidenceBand.LOW:
        review = True
    if force_unknown_reason:
        rationale = force_unknown_reason if not rationale else f"{force_unknown_reason} {rationale}"
        missing.append("A sharp macro fabric close-up that resolves individual yarns.")
        review = True
    if not evidence and not is_unknown:
        review = True
        confidence = ConfidenceBand.LOW

    assessment = PropertyAssessment(
        property=property_name,
        value=value.value,
        status=status,
        confidence_band=confidence,
        evidence=evidence,
        rationale=rationale,
        missing_information=list(dict.fromkeys(missing)),
        human_review_required=review,
    )
    return assessment, value


def _stitches(
    raw_list: object,
    *,
    id_by_index: dict[int, str],
    image_by_id: dict[str, ImageAsset],
    seam_available: bool,
) -> list[StitchAssessment]:
    if not seam_available:
        return []
    if not isinstance(raw_list, list):
        return []
    results: list[StitchAssessment] = []
    seen: set[StitchConstruction] = set()
    for item in raw_list:
        if not isinstance(item, dict):
            continue
        stitch = _normalise_value(item.get("value"), STITCH_ALIASES, StitchConstruction.UNKNOWN)
        if stitch is StitchConstruction.UNKNOWN or stitch in seen:
            continue
        seen.add(stitch)
        confidence = _confidence(item.get("confidence"))
        review = bool(item.get("human_review_required")) or confidence is ConfidenceBand.LOW
        evidence = _evidence(item, id_by_index, image_by_id)
        if not evidence:
            review = True
            confidence = ConfidenceBand.LOW
        locations = [str(x).strip() for x in (item.get("locations") or []) if str(x).strip()]
        iso_reference = str(item.get("iso_reference") or ISO_STITCH_CODES[stitch]).strip()
        results.append(
            StitchAssessment(
                property="stitch construction",
                value=stitch.value,
                status=_status(item.get("status"), ClassificationStatus.OBSERVED),
                confidence_band=confidence,
                evidence=evidence,
                rationale=str(item.get("rationale") or "").strip(),
                missing_information=[
                    str(x) for x in (item.get("missing_information") or []) if str(x).strip()
                ],
                human_review_required=review,
                stitch_class=stitch,
                iso_reference=iso_reference,
                locations=locations,
            )
        )
    return results


def finalise_classification(
    payload: dict[str, Any],
    *,
    analysis_id: str,
    images: list[ImageAsset],
    metadata: AnalysisMetadata,
    settings: Settings,
    provider_name: str,
    model_id: str,
    is_fixture: bool,
    latency_ms: int | None,
    retries: int,
    usage: dict[str, Any],
) -> ClassificationResult:
    id_by_index = {index: image.id for index, image in enumerate(images, start=1)}
    image_by_id = {image.id: image for image in images}
    macro_available = any(image.kind is ImageKind.MACRO_FABRIC for image in images)
    seam_available = any(image.kind is ImageKind.SEAM_DETAIL for image in images)
    full_available = any(image.kind is ImageKind.FULL_GARMENT for image in images)

    structure, structure_value = _assessment(
        payload.get("structure"),
        property_name="fabric structure",
        aliases=STRUCTURE_ALIASES,
        fallback=FabricStructure.UNKNOWN,
        id_by_index=id_by_index,
        image_by_id=image_by_id,
        macro_available=macro_available,
    )
    force_macro = None if macro_available else "No macro fabric close-up was supplied, so the interlacing cannot be resolved."
    weave, weave_value = _assessment(
        payload.get("weave"),
        property_name="weave structure",
        aliases=WEAVE_ALIASES,
        fallback=WeaveStructure.UNKNOWN,
        id_by_index=id_by_index,
        image_by_id=image_by_id,
        macro_available=macro_available,
        force_unknown_reason=force_macro,
    )
    knit, knit_value = _assessment(
        payload.get("knit"),
        property_name="knit structure",
        aliases=KNIT_ALIASES,
        fallback=KnitStructure.UNKNOWN,
        id_by_index=id_by_index,
        image_by_id=image_by_id,
        macro_available=macro_available,
        force_unknown_reason=force_macro,
    )
    weight, weight_value = _assessment(
        payload.get("weight"),
        property_name="fabric weight",
        aliases=WEIGHT_ALIASES,
        fallback=FabricWeightClass.UNKNOWN,
        id_by_index=id_by_index,
        image_by_id=image_by_id,
        macro_available=macro_available,
        default_status=ClassificationStatus.INFERRED,
    )

    finishes: list[PropertyAssessment] = []
    raw_finishes = payload.get("surface_finishes")
    if isinstance(raw_finishes, list):
        seen_finishes: set[str] = set()
        for item in raw_finishes:
            if not isinstance(item, dict):
                continue
            assessment, finish_value = _assessment(
                item,
                property_name="surface finish",
                aliases=FINISH_ALIASES,
                fallback=SurfaceFinish.UNKNOWN,
                id_by_index=id_by_index,
                image_by_id=image_by_id,
                macro_available=macro_available,
            )
            if finish_value in (SurfaceFinish.UNKNOWN, SurfaceFinish.OTHER) and not assessment.evidence:
                continue
            if assessment.value in seen_finishes:
                continue
            seen_finishes.add(assessment.value)
            finishes.append(assessment)

    stitches = _stitches(
        payload.get("stitches"),
        id_by_index=id_by_index,
        image_by_id=image_by_id,
        seam_available=seam_available,
    )

    quality_raw = payload.get("image_quality") if isinstance(payload.get("image_quality"), dict) else {}
    quality_notes = [str(n).strip() for n in (quality_raw.get("notes") or []) if str(n).strip()]
    quality = str(quality_raw.get("quality") or "unknown").lower()
    if quality not in ("good", "limited", "poor", "unknown"):
        quality = "unknown"
    image_quality = ImageSetAssessment(
        quality=quality,
        quality_notes=quality_notes,
        macro_coverage=macro_available,
        seam_coverage=seam_available,
        full_garment_coverage=full_available,
        adequate_for_weave=bool(quality_raw.get("adequate_for_weave")) and macro_available,
        adequate_for_stitch=bool(quality_raw.get("adequate_for_stitch")) and seam_available,
    )

    review_flags: list[str] = []
    limitations: list[str] = [
        "Fibre composition is not assessed; NIR, microscopy, and polarised imaging are out of scope for this demonstration.",
        "No physical measurement (GSM, EPI, PPI, yarn count, twist) is derived from pixels.",
        "Confidence bands are ordinal indicators, not calibrated probabilities.",
        "The model's classification is a visual inference and requires review by a textile professional.",
    ]

    if not macro_available:
        review_flags.append("No macro fabric close-up: weave and knit structure are intentionally returned as unknown.")
    if not seam_available:
        review_flags.append("No seam-detail image: stitch construction was not assessed.")
    if not full_available:
        limitations.append("No full-garment overview: garment category and drape were not visually confirmed.")

    # Structure / weave consistency.
    if structure_value is FabricStructure.KNITTED:
        if weave_value not in (WeaveStructure.NOT_APPLICABLE, WeaveStructure.UNKNOWN):
            weave.value = WeaveStructure.NOT_APPLICABLE.value
            weave.rationale = (
                (weave.rationale + " ").strip()
                + "The structure was classified as knitted, so a woven weave label is not applicable."
            )
            weave.human_review_required = True
            review_flags.append("Model supplied a woven weave and a knitted structure together; the weave label was cleared.")
        if knit_value is KnitStructure.UNKNOWN:
            review_flags.append("Knit subtype could not be resolved from the photographs.")
    elif structure_value is FabricStructure.WOVEN:
        if knit_value not in (KnitStructure.NOT_APPLICABLE, KnitStructure.UNKNOWN):
            knit.value = KnitStructure.NOT_APPLICABLE.value
            knit.rationale = (
                (knit.rationale + " ").strip()
                + "The structure was classified as woven, so a knit structure label is not applicable."
            )
            knit.human_review_required = True
            review_flags.append("Model supplied a knit structure and a woven structure together; the knit label was cleared.")
        if weave_value is WeaveStructure.UNKNOWN:
            review_flags.append("Weave could not be resolved; additional macro images at higher magnification are required.")
    elif structure_value is FabricStructure.UNKNOWN:
        if weave_value not in (WeaveStructure.UNKNOWN, WeaveStructure.NOT_APPLICABLE):
            structure.value = FabricStructure.WOVEN.value
            structure.status = ClassificationStatus.INFERRED
            structure.human_review_required = True
            structure.rationale = (
                (structure.rationale + " ").strip()
                + "A woven weave was observed, so the fabric structure is inferred to be woven."
            )
            review_flags.append("Fabric structure was inferred from the weave label and needs confirmation.")
        else:
            review_flags.append("Fabric structure is unknown; a sharp macro image is required.")

    # Measured GSM is authoritative.
    measured_gsm = metadata.fabric_gsm
    if measured_gsm is not None:
        measured_weight = weight_class_from_gsm(measured_gsm)
        if weight_value not in (FabricWeightClass.UNKNOWN, measured_weight):
            limitations.append(
                f"Visual weight impression ({weight_value.value}) differed from the measured GSM band "
                f"({measured_weight.value}); the measurement prevails."
            )
        weight = PropertyAssessment(
            property="fabric weight",
            value=measured_weight.value,
            status=ClassificationStatus.MEASURED,
            confidence_band=ConfidenceBand.HIGH,
            evidence=weight.evidence,
            rationale=(
                f"Derived from the user-supplied measured fabric mass of {measured_gsm:g} g/m2. "
                "The measurement, not the visual impression, determines the class."
            ),
            missing_information=["Measurement method and sampling location were not recorded."],
            human_review_required=False,
        )
        weight_value = measured_weight
    else:
        if weight_value is not FabricWeightClass.UNKNOWN:
            weight.status = ClassificationStatus.INFERRED
            if weight.confidence_band is ConfidenceBand.HIGH:
                weight.confidence_band = ConfidenceBand.MEDIUM
            weight.missing_information = list(
                dict.fromkeys(weight.missing_information + ["Measured fabric GSM (g/m2)"])
            )
            weight.human_review_required = True
        limitations.append(
            "Fabric weight is a visual class inferred from bulk and drape; it is not a measured GSM value."
        )

    # Aggregate model flags.
    for name, assessment in (
        ("fabric structure", structure),
        ("weave structure", weave),
        ("knit structure", knit),
        ("fabric weight", weight),
    ):
        if assessment.human_review_required and assessment.value == "unknown":
            if name == "weave structure" and not macro_available:
                continue
            review_flags.append(f"Human review required: {name} is unresolved.")
    for finish in finishes:
        if finish.human_review_required:
            review_flags.append(f"Human review required: surface finish ({finish.value}) is low-confidence.")
    for stitch in stitches:
        if stitch.human_review_required:
            review_flags.append(f"Human review required: stitch ({stitch.value}) needs seam-level confirmation.")
    if not finishes:
        review_flags.append("No surface finish was established from the photographs.")

    model_limitations = [str(x).strip() for x in (payload.get("overall_limitations") or []) if str(x).strip()]
    limitations.extend(model_limitations)

    construction = [
        str(x).strip()
        for x in (payload.get("construction_observations") or [])
        if str(x).strip()
    ]

    model_summary = str(payload.get("model_summary") or "").strip()
    if not model_summary:
        model_summary = (
            f"Visual inspection indicates a {structure.value} fabric"
            + (f" with a {weave.value} weave" if weave.value not in ("unknown", "not_applicable") else "")
            + (f" and {knit.value} knit structure" if knit.value not in ("unknown", "not_applicable") else "")
            + f". Weight class: {weight.value}. "
            + "All labels are visual inferences and require expert confirmation."
        )

    provenance = ModelProvenance(
        provider=provider_name,
        model_id=model_id,
        prompt_version=PROMPT_VERSION,
        schema_version=settings.schema_version,
        latency_ms=latency_ms,
        retries=retries,
        usage=usage,
        is_fixture=is_fixture,
        notes=["Fixture response; no model inference was performed."] if is_fixture else [],
    )

    return ClassificationResult(
        schema_version=settings.schema_version,
        analysis_id=analysis_id,
        provenance=provenance,
        structure=structure,
        weave=weave,
        knit=knit,
        weight=weight,
        surface_finishes=finishes,
        stitches=stitches,
        construction_observations=construction,
        image_quality=image_quality,
        overall_limitations=list(dict.fromkeys(limitations)),
        review_flags=list(dict.fromkeys(review_flags)),
        measured_gsm=measured_gsm,
        model_summary=model_summary,
    )
