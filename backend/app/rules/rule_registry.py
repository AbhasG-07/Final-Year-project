"""Rule registry — deterministic orchestration of the four decision modules."""

from __future__ import annotations

import re
from typing import Iterable

from ..models.schemas import AnalysisMetadata, AnalysisRecord, ClassificationResult
from . import finishing, garment_construction, loom_selection, yarn_preparation
from .base import ENGINE_VERSION, RuleEngineResult, RuleInputs, RuleTrace

FIBRE_TERMS: dict[str, tuple[str, ...]] = {
    "cellulosic": (
        "cotton",
        "linen",
        "flax",
        "viscose",
        "rayon",
        "lyocell",
        "tencel",
        "modal",
        "bamboo",
        "hemp",
        "ramie",
        "jute",
        "acetate",
        "triacetate",
    ),
    "protein": (
        "wool",
        "merino",
        "silk",
        "cashmere",
        "mohair",
        "alpaca",
        "angora",
        "llama",
        "camel",
        "vicuna",
        "yak",
    ),
    "thermoplastic": (
        "polyester",
        "nylon",
        "polyamide",
        "acrylic",
        "polypropylene",
        "polyolefin",
        "elastane",
        "spandex",
        "lycra",
        "pbt",
        "pla",
        "tpu",
    ),
}

ELASTANE_TERMS = ("elastane", "spandex", "lycra")


def _contains(text: str, term: str) -> bool:
    return re.search(rf"(?<![a-z]){re.escape(term)}(?![a-z])", text) is not None


def detect_fibres(*texts: str | None) -> dict[str, object]:
    combined = " ".join(t for t in texts if t).lower()
    found: list[str] = []
    families: set[str] = set()
    for family, terms in FIBRE_TERMS.items():
        for term in terms:
            if _contains(combined, term):
                found.append(term)
                families.add(family)
                break
    for term in ELASTANE_TERMS:
        if _contains(combined, term) and term not in found:
            found.append(term)
    # A declaration naming two or more distinct fibre families is a blend.
    blend = len(families) >= 2 or (
        len(found) >= 2 and any(term in combined for term in ("blend", "/", "+", " and "))
    )
    return {
        "declared_fibers": found,
        "cellulosic": "cellulosic" in families,
        "protein": "protein" in families,
        "thermoplastic": "thermoplastic" in families,
        "elastane": any(_contains(combined, term) for term in ELASTANE_TERMS),
        "blend": blend,
    }


def build_inputs(
    classification: ClassificationResult,
    metadata: AnalysisMetadata,
    analysis_id: str,
) -> RuleInputs:
    fibre = detect_fibres(metadata.declared_material, metadata.care_label_text)
    return RuleInputs(
        analysis_id=analysis_id,
        structure=classification.structure.value,
        weave=classification.weave.value,
        knit=classification.knit.value,
        weight_class=classification.weight.value,
        measured_gsm=classification.measured_gsm,
        surface_finishes=[
            item.value
            for item in classification.surface_finishes
            if item.value not in ("unknown", "other")
        ],
        stitches=[item.stitch_class.value for item in classification.stitches],
        garment_category=metadata.garment_category,
        intended_use=metadata.intended_use,
        fabric_width_cm=metadata.fabric_width_cm,
        production_volume_m=metadata.production_volume_m,
        declared_material=metadata.declared_material,
        care_label_text=metadata.care_label_text,
        declared_fibers=list(fibre["declared_fibers"]),  # type: ignore[arg-type]
        cellulosic_declared=bool(fibre["cellulosic"]),
        protein_declared=bool(fibre["protein"]),
        thermoplastic_declared=bool(fibre["thermoplastic"]),
        elastane_declared=bool(fibre["elastane"]),
        blend_declared=bool(fibre["blend"]),
        construction_observations=list(classification.construction_observations),
        has_macro=classification.image_quality.macro_coverage,
        has_seam=classification.image_quality.seam_coverage,
        has_full_garment=classification.image_quality.full_garment_coverage,
    )


def evaluate(record: AnalysisRecord) -> RuleEngineResult:
    if record.classification is None:
        raise ValueError("Rule engine requires a validated classification.")
    inputs = build_inputs(record.classification, record.metadata, record.id)
    modules = [
        loom_selection.evaluate(inputs),
        yarn_preparation.evaluate(inputs),
        finishing.evaluate(inputs),
        garment_construction.evaluate(inputs),
    ]

    missing: list[str] = []
    assumptions: list[str] = [
        "This is decision support, not a released manufacturing specification.",
        "A fibre declaration from a care label is recorded as declared and is not laboratory-verified.",
        "No exact machine model, chemical recipe, or process parameter is inferred by the engine.",
        "All numeric volume, width, stitch-density, and needle ranges are starting points requiring practical trials.",
    ]
    review_flags: list[str] = []
    rules: list[RuleTrace] = []
    for module in modules:
        missing.extend(module.missing_information)
        assumptions.extend(module.assumptions)
        rules.extend(module.recommendations)
        if module.human_review_required:
            review_flags.append(f"{module.module_name}: human confirmation required.")
        if module.status == "insufficient_input":
            review_flags.append(f"{module.module_name}: insufficient input for a firm recommendation.")

    if record.classification.structure.value == "unknown":
        review_flags.append("Fabric structure is unresolved; no machine class can be released.")
    if record.classification.weave.value == "unknown" and record.classification.structure.value != "knitted":
        review_flags.append("Weave is unresolved; loom shedding selection is provisional.")
    if record.classification.weight.value == "unknown":
        review_flags.append("Fabric weight is unresolved; finishing and sewing parameters are less certain.")
    if record.metadata.fabric_gsm is None:
        missing.append("Measured fabric GSM to replace the visual weight inference.")

    loom = modules[0]
    return RuleEngineResult(
        analysis_id=record.id,
        engine_version=ENGINE_VERSION,
        inputs=inputs,
        modules=modules,
        primary_machine=loom.primary_machine,
        machine_alternatives=loom.machine_alternatives,
        overall_missing_information=list(dict.fromkeys(missing)),
        assumptions=list(dict.fromkeys(assumptions)),
        review_flags=list(dict.fromkeys(review_flags)),
    )


def all_rule_ids() -> list[str]:
    """Static catalogue for the UI's rule-trace legend.

    Only rules that fire are returned with an analysis; this is the complete
    declared set for documentation and audit.
    """
    return [
        # Loom
        "LOOM-000",
        "LOOM-010",
        "LOOM-020",
        "LOOM-030",
        "LOOM-040",
        "LOOM-050",
        "LOOM-060",
        "LOOM-070",
        "LOOM-KNIT-01",
        "LOOM-KNIT-02",
        "LOOM-KNIT-03",
        "LOOM-KNIT-04",
        "LOOM-KW01",
        "LOOM-KW02",
        "LOOM-KV01",
        "LOOM-KV02",
        "LOOM-KV03",
        "LOOM-WJ",
        "LOOM-W01",
        "LOOM-W03",
        "LOOM-V01",
        "LOOM-V02",
        "LOOM-V03",
        # Yarn
        "YRN-001",
        "YRN-002",
        "YRN-003",
        "YRN-004",
        "YRN-005",
        "YRN-006",
        "YRN-007",
        "YRN-010",
        "YRN-020",
        "YRN-030",
        "YRN-031",
        "YRN-032",
        "YRN-040",
        # Finishing
        "FIN-000",
        "FIN-001",
        "FIN-002",
        "FIN-003",
        "FIN-004",
        "FIN-005",
        "FIN-006",
        "FIN-007",
        "FIN-008",
        "FIN-009",
        "FIN-010",
        "FIN-011",
        "FIN-012",
        "FIN-013",
        # Construction
        "CON-000",
        "CON-001",
        "CON-301",
        "CON-401",
        "CON-504",
        "CON-602",
        "CON-607",
        "CON-THREAD",
        "CON-NEEDLE",
        "CON-SPI",
        "CON-ALLOWANCE",
        "CON-ASM-000",
        "CON-OBS",
    ]
