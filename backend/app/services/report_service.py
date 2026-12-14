"""Stage 3 — fixed manufacturing specification report.

Technical fields are populated programmatically from validated classifications
and rule-engine output. A language model may polish the executive summary, but
it receives a closed fact sheet and its output is discarded if it introduces a
new number, an undeclared fibre, or a claim the rules did not make.
"""

from __future__ import annotations

import html
import json
import logging
import re
from datetime import datetime, timezone
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape
from pydantic import BaseModel, Field

from ..config import Settings
from ..models.schemas import AnalysisRecord, ClassificationResult
from ..rules.base import ModuleResult, RuleEngineResult, RuleTrace
from ..rules.rule_registry import FIBRE_TERMS
from .providers.base import ProviderError, VisionProvider

REPORT_VERSION = "1.0.0"
logger = logging.getLogger("fabricspec.report")


class ReportTable(BaseModel):
    title: str = ""
    columns: list[str]
    rows: list[list[str]]


class ReportSection(BaseModel):
    id: str
    title: str
    body: list[str] = Field(default_factory=list)
    bullets: list[str] = Field(default_factory=list)
    tables: list[ReportTable] = Field(default_factory=list)
    rule_refs: list[str] = Field(default_factory=list)


class ReportDocument(BaseModel):
    report_version: str
    generated_at: datetime
    analysis_id: str
    title: str
    status: str
    executive_summary: str
    narrative_source: str
    model: dict[str, Any]
    sections: list[ReportSection]
    rule_ids: list[str]
    review_flags: list[str]
    is_fixture: bool
    disclaimer: str


def _fmt(value: object) -> str:
    if value is None or value == "":
        return "Not supplied"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, float):
        return f"{value:g}"
    return str(value)


def _rule_rows(rules: list[RuleTrace]) -> list[list[str]]:
    return [
        [
            r.rule_id,
            r.title,
            r.recommendation,
            r.category,
            "Yes" if r.human_confirmation_required else "No",
        ]
        for r in rules
    ]


def _chain_rows(module: ModuleResult | None) -> list[list[str]]:
    if not module:
        return []
    return [
        [
            str(step.order),
            step.name,
            step.applicability.replace("_", " "),
            step.condition or "—",
            step.rule_id,
        ]
        for step in module.process_chain
    ]


def _module_recs(rules: RuleEngineResult, module_id: str) -> list[RuleTrace]:
    module = rules.module(module_id)
    return module.recommendations if module else []


def _section(
    section_id: str,
    title: str,
    *,
    body: list[str] | None = None,
    bullets: list[str] | None = None,
    tables: list[ReportTable] | None = None,
    rule_refs: list[str] | None = None,
) -> ReportSection:
    return ReportSection(
        id=section_id,
        title=title,
        body=body or [],
        bullets=bullets or [],
        tables=tables or [],
        rule_refs=rule_refs or [],
    )


def _deterministic_summary(record: AnalysisRecord, rules: RuleEngineResult) -> str:
    c = record.classification
    assert c is not None
    structure = c.structure.value
    weave = c.weave.value
    knit = c.knit.value
    weight = c.weight.value
    machine = rules.primary_machine["machine_class"] if rules.primary_machine else "not yet selectable"
    sample_label = record.metadata.garment_category or "garment"
    article = "an" if sample_label[:1].lower() in ("a", "e", "i", "o", "u") else "a"
    parts = [
        f"FabricSpec analysed {len(record.images)} photograph(s) of {article} "
        f"{sample_label} sample using the hosted model {c.provenance.model_id}."
    ]
    if structure == "woven":
        parts.append(
            f"The fabric was visually classified as woven"
            + (f" with a {weave} weave" if weave not in ("unknown", "not_applicable") else " with an unresolved weave")
            + "."
        )
    elif structure == "knitted":
        parts.append(
            "The fabric was visually classified as knitted"
            + (f" ({knit} structure)" if knit not in ("unknown", "not_applicable") else " with an unresolved knit subtype")
            + "."
        )
    else:
        parts.append("The fabric structure could not be resolved from the supplied photographs.")
    parts.append(
        f"The weight class is {weight.replace('_', ' ')}"
        + (
            f", based on the measured {c.measured_gsm:g} g/m2 supplied by the user"
            if c.measured_gsm is not None
            else " and is a visual inference, not a measured GSM"
        )
        + "."
    )
    parts.append(
        f"The deterministic rule engine proposes {machine} as the primary machine family and "
        f"{len(rules.flattened_rules())} traceable recommendations across yarn preparation, finishing, "
        "and garment construction."
    )
    if c.review_flags:
        parts.append(
            f"{len(c.review_flags)} classification review flag(s) and "
            f"{len(rules.review_flags)} engineering review flag(s) require human confirmation."
        )
    parts.append(
        "Fibre composition was not assessed, and no chemical recipe, machine model, or physical measurement "
        "was invented. This report is decision support and is not a released production specification."
    )
    return " ".join(parts)


async def _polish_summary(
    *,
    record: AnalysisRecord,
    rules: RuleEngineResult,
    provider: VisionProvider,
    deterministic: str,
) -> tuple[str, str]:
    c = record.classification
    assert c is not None
    facts = {
        "garment_category": record.metadata.garment_category,
        "image_count": len(record.images),
        "model_id": c.provenance.model_id,
        "structure": c.structure.value,
        "weave": c.weave.value,
        "knit": c.knit.value,
        "weight_class": c.weight.value,
        "measured_gsm": c.measured_gsm,
        "surface_finishes": [f.value for f in c.surface_finishes],
        "stitches": [s.stitch_class.value for s in c.stitches],
        "primary_machine": rules.primary_machine,
        "review_flag_count": len(c.review_flags) + len(rules.review_flags),
        "declared_material": record.metadata.declared_material,
        "fibre_assessed": False,
    }
    system_prompt = (
        "You are a technical editor for a textile engineering report. Rewrite the supplied fact sheet as one "
        "concise executive-summary paragraph of 110-170 words. Use ONLY facts present in the sheet. Do not add "
        "numbers, machine models, chemical recipes, temperatures, fibre claims, or performance claims. Do not "
        "claim that fibre composition was identified. Do not claim the system was fine-tuned. State that the "
        "output is a visual inference requiring expert review. Return prose only, no heading, no markdown."
    )
    user_prompt = (
        "FACT SHEET (JSON):\n"
        + json.dumps(facts, ensure_ascii=False, default=str)
        + "\n\nDETERMINISTIC DRAFT (for meaning, not for copying):\n"
        + deterministic
    )
    response = await provider.complete_text(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        session_id=f"report-{record.id}",
        max_output_tokens=500,
    )
    text = " ".join(response.text.split())
    if len(text) < 80 or len(text) > 2200:
        raise ValueError("Narrative length outside the accepted range.")

    # Guard 1: no new numbers. Every number in the prose must appear in the fact sheet.
    allowed_numbers = set(re.findall(r"\d+(?:\.\d+)?", json.dumps(facts) + " " + deterministic))
    used_numbers = set(re.findall(r"\d+(?:\.\d+)?", text))
    if not used_numbers.issubset(allowed_numbers):
        raise ValueError("Narrative introduced a number not present in the fact sheet.")

    # Guard 2: no undeclared fibre family may be named.
    declared = {f.lower() for f in (rules.inputs.declared_fibers or [])}
    text_lower = text.lower()
    for family_terms in FIBRE_TERMS.values():
        for term in family_terms:
            if term in declared:
                continue
            if re.search(rf"(?<![a-z]){re.escape(term)}(?![a-z])", text_lower):
                raise ValueError(f"Narrative named an undeclared fibre term: {term}")

    # Guard 3: forbidden claims.
    for phrase in ("fine-tuned", "finetuned", "trained on", "identified fibre", "identified fiber"):
        if phrase in text_lower:
            raise ValueError(f"Narrative contains a forbidden claim: {phrase}")
    return text, "llm_polished"


def _build_sections(record: AnalysisRecord, rules: RuleEngineResult) -> list[ReportSection]:
    c = record.classification
    assert c is not None
    meta = record.metadata
    sections: list[ReportSection] = []

    sections.append(
        _section(
            "executive_summary",
            "1. Executive summary",
            body=[],
            rule_refs=[r.rule_id for r in rules.flattened_rules()[:8]],
        )
    )

    overview_rows = [
        ["Garment category", _fmt(meta.garment_category), "User-supplied"],
        ["Intended use", _fmt(meta.intended_use), "User-supplied"],
        ["Measured garment weight", f"{meta.garment_weight_g:g} g" if meta.garment_weight_g else "Not supplied", "Measured by user" if meta.garment_weight_g else "—"],
        ["Measured fabric GSM", f"{meta.fabric_gsm:g} g/m2" if meta.fabric_gsm else "Not supplied", "Measured by user" if meta.fabric_gsm else "—"],
        ["Fabric width", f"{meta.fabric_width_cm:g} cm" if meta.fabric_width_cm else "Not supplied", "User-supplied" if meta.fabric_width_cm else "—"],
        ["Production volume", f"{meta.production_volume_m:g} m" if meta.production_volume_m else "Not supplied", "User-supplied" if meta.production_volume_m else "—"],
        ["Declared material", _fmt(meta.declared_material), "Declared, not verified"],
        ["Care label", _fmt(meta.care_label_text), "Declared, not verified"],
    ]
    image_rows = [
        [
            str(image.position + 1),
            image.kind.value.replace("_", " "),
            f"{image.width}×{image.height}",
            image.filename,
            image.attribution or image.source_url or "Local upload",
        ]
        for image in record.images
    ]
    sections.append(
        _section(
            "garment_overview",
            "2. Garment overview and evidence",
            body=[c.model_summary] if c.model_summary else [],
            tables=[
                ReportTable(title="Sample metadata", columns=["Field", "Value", "Provenance"], rows=overview_rows),
                ReportTable(
                    title="Image set",
                    columns=["#", "Type", "Pixels", "File", "Source / attribution"],
                    rows=image_rows,
                ),
            ],
            bullets=[
                f"Image quality: {c.image_quality.quality}."
                + (f" Notes: {'; '.join(c.image_quality.quality_notes)}" if c.image_quality.quality_notes else ""),
                f"Macro coverage: {'yes' if c.image_quality.macro_coverage else 'no'}; "
                f"seam coverage: {'yes' if c.image_quality.seam_coverage else 'no'}; "
                f"full-garment coverage: {'yes' if c.image_quality.full_garment_coverage else 'no'}.",
            ],
        )
    )

    class_rows: list[list[str]] = []
    for label, prop in (
        ("Fabric structure", c.structure),
        ("Weave", c.weave),
        ("Knit structure", c.knit),
        ("Weight class", c.weight),
    ):
        class_rows.append(
            [
                label,
                prop.value.replace("_", " "),
                prop.status.value,
                prop.confidence_band.value,
                "Yes" if prop.human_review_required else "No",
            ]
        )
    for finish in c.surface_finishes:
        class_rows.append(
            [
                "Surface finish",
                finish.value.replace("_", " "),
                finish.status.value,
                finish.confidence_band.value,
                "Yes" if finish.human_review_required else "No",
            ]
        )
    for stitch in c.stitches:
        class_rows.append(
            [
                "Stitch",
                f"{stitch.value} ({stitch.iso_reference})",
                stitch.status.value,
                stitch.confidence_band.value,
                "Yes" if stitch.human_review_required else "No",
            ]
        )
    evidence_bullets = []
    for prop in (c.structure, c.weave, c.knit, c.weight, *c.surface_finishes, *c.stitches):
        for ev in prop.evidence:
            evidence_bullets.append(f"{prop.property} ({prop.value}): {ev.observation}")
    sections.append(
        _section(
            "visual_classification",
            "3. Visual classification results",
            body=[
                "Every label below is a visual inference from photographs. Confidence is an ordinal band, "
                "not a calibrated probability. Measured metadata is labelled as measured."
            ],
            tables=[
                ReportTable(
                    title="Classified properties",
                    columns=["Property", "Value", "Status", "Confidence", "Review"],
                    rows=class_rows,
                )
            ],
            bullets=evidence_bullets,
        )
    )

    structure_tables: list[ReportTable] = []
    for label, prop in (("Fabric structure", c.structure), ("Weave", c.weave), ("Knit", c.knit)):
        structure_tables.append(
            ReportTable(
                title=label,
                columns=["Field", "Value"],
                rows=[
                    ["Value", prop.value.replace("_", " ")],
                    ["Status", prop.status.value],
                    ["Confidence", prop.confidence_band.value],
                    ["Rationale", prop.rationale or "—"],
                    ["Missing information", "; ".join(prop.missing_information) or "—"],
                ],
            )
        )
    sections.append(
        _section(
            "fabric_structure",
            "4. Fabric structure specification",
            body=[
                "Structure is established from yarn interlacing or loop geometry. A full-garment photograph "
                "alone is not accepted as evidence for a fine weave or knit subtype."
            ],
            tables=structure_tables,
        )
    )

    weight_bullets = [
        f"Weight class: {c.weight.value.replace('_', ' ')} ({c.weight.status.value}).",
        f"Measured GSM: {c.measured_gsm:g} g/m2." if c.measured_gsm is not None
        else "Measured GSM: not supplied. The weight class is a visual inference and must not be read as a GSM value.",
    ]
    if c.surface_finishes:
        weight_bullets.extend(
            f"{f.value.replace('_', ' ')}: {f.rationale or 'observed surface characteristic'}"
            for f in c.surface_finishes
        )
    else:
        weight_bullets.append("No surface finish was established from the photographs.")
    sections.append(
        _section(
            "weight_surface",
            "5. Fabric weight and surface characteristics",
            bullets=weight_bullets,
            tables=[
                ReportTable(
                    title="Surface finish assessments",
                    columns=["Finish", "Status", "Confidence", "Rationale"],
                    rows=[
                        [f.value.replace("_", " "), f.status.value, f.confidence_band.value, f.rationale or "—"]
                        for f in c.surface_finishes
                    ],
                )
            ]
            if c.surface_finishes
            else [],
        )
    )

    weave_bullets = [
        "EPI, PPI, yarn count, twist, and crimp are not estimated from photographs.",
        "A printed pattern is not a woven motif; the classifier explicitly separates print from weave.",
    ]
    if c.weave.value == "unknown":
        weave_bullets.append("The weave repeat could not be resolved; obtain a higher-magnification macro image.")
    sections.append(
        _section(
            "weave_construction",
            "6. Weave construction analysis",
            body=[c.weave.rationale or "No weave rationale was returned."],
            bullets=weave_bullets,
            rule_refs=["LOOM-020", "LOOM-030", "LOOM-040", "LOOM-050", "LOOM-060"],
        )
    )

    yarn = rules.module("yarn_preparation")
    sections.append(
        _section(
            "yarn_preparation",
            "7. Yarn preparation recommendations",
            body=[yarn.summary] if yarn else [],
            tables=[
                ReportTable(
                    title="Reference process chain",
                    columns=["#", "Step", "Applicability", "Condition", "Rule"],
                    rows=_chain_rows(yarn),
                ),
                ReportTable(
                    title="Yarn rules",
                    columns=["Rule", "Title", "Recommendation", "Category", "Needs confirmation"],
                    rows=_rule_rows(_module_recs(rules, "yarn_preparation")),
                ),
            ],
        )
    )

    loom = rules.module("loom_selection")
    machine_rows = []
    if rules.primary_machine:
        machine_rows.append(
            [
                rules.primary_machine.get("machine_class", "—"),
                rules.primary_machine.get("fit", "—"),
                rules.primary_machine.get("reason", "—"),
            ]
        )
    for alt in rules.machine_alternatives:
        machine_rows.append([alt.get("machine_class", "—"), alt.get("fit", "—"), alt.get("reason", "—")])
    sections.append(
        _section(
            "fabric_formation",
            "8. Fabric formation machinery recommendations",
            body=[
                "Only a machine class is recommended. Model, reed width, gauge, shedding capacity, speed, "
                "and cost must be confirmed with a machinery supplier against a physical sample."
            ],
            tables=[
                ReportTable(
                    title="Machine shortlist",
                    columns=["Machine class", "Fit", "Reason"],
                    rows=machine_rows,
                ),
                ReportTable(
                    title="Machine-selection rules",
                    columns=["Rule", "Title", "Recommendation", "Category", "Needs confirmation"],
                    rows=_rule_rows(_module_recs(rules, "loom_selection")),
                ),
            ],
            rule_refs=[r.rule_id for r in _module_recs(rules, "loom_selection")],
        )
    )

    fin = rules.module("finishing")
    sections.append(
        _section(
            "finishing",
            "9. Finishing process recommendations",
            body=[
                "The chain below is conditional. No chemical concentration, temperature, pH, or dwell time "
                "is prescribed, because fibre composition and colour targets are not verified."
            ],
            tables=[
                ReportTable(
                    title="Finishing chain",
                    columns=["#", "Step", "Applicability", "Condition", "Rule"],
                    rows=_chain_rows(fin),
                ),
                ReportTable(
                    title="Finishing rules",
                    columns=["Rule", "Title", "Recommendation", "Category", "Needs confirmation"],
                    rows=_rule_rows(_module_recs(rules, "finishing")),
                ),
            ],
            rule_refs=[r.rule_id for r in _module_recs(rules, "finishing")],
        )
    )

    construction = rules.module("garment_construction")
    stitch_rows = [
        [s.value, s.iso_reference, s.status.value, s.confidence_band.value, ", ".join(s.locations) or "—"]
        for s in c.stitches
    ]
    sections.append(
        _section(
            "garment_construction",
            "10. Garment construction and stitch specification",
            body=[construction.summary] if construction else [],
            tables=[
                ReportTable(
                    title="Observed stitches",
                    columns=["Stitch", "ISO reference", "Status", "Confidence", "Locations"],
                    rows=stitch_rows,
                )
                if stitch_rows
                else ReportTable(
                    title="Observed stitches",
                    columns=["Stitch", "ISO reference", "Status", "Confidence", "Locations"],
                    rows=[["Not observed", "—", "unknown", "low", "Seam-detail images required"]],
                ),
                ReportTable(
                    title="Assembly sequence (provisional)",
                    columns=["#", "Operation", "Applicability", "Condition", "Rule"],
                    rows=_chain_rows(construction),
                ),
                ReportTable(
                    title="Construction rules",
                    columns=["Rule", "Title", "Recommendation", "Category", "Needs confirmation"],
                    rows=_rule_rows(_module_recs(rules, "garment_construction")),
                ),
            ],
            rule_refs=[r.rule_id for r in _module_recs(rules, "garment_construction")],
        )
    )

    workflow = []
    if yarn:
        workflow.extend(
            f"Yarn preparation — {step.name}"
            + (f" ({step.condition})" if step.applicability == "conditional" and step.condition else "")
            for step in yarn.process_chain
        )
    workflow.append(
        f"Fabric formation — {(rules.primary_machine or {}).get('machine_class', 'machine class unresolved')}"
    )
    if fin:
        workflow.extend(
            f"Finishing — {step.name}"
            + (f" ({step.condition})" if step.applicability == "conditional" and step.condition else "")
            for step in fin.process_chain
            if step.applicability in ("core", "conditional")
        )
    if construction:
        workflow.extend(f"Garment assembly — {step.name}" for step in construction.process_chain)
    workflow.append("Final inspection and release by a qualified textile engineer")
    sections.append(
        _section(
            "workflow",
            "11. Manufacturing workflow",
            body=[
                "High-level sequence assembled from the rule-engine modules. Conditional steps must be "
                "released by the responsible engineer before production."
            ],
            bullets=workflow,
        )
    )

    machine_body = []
    if rules.primary_machine:
        machine_body.append(
            f"Primary family: {rules.primary_machine.get('machine_class')} — {rules.primary_machine.get('reason')}"
        )
    else:
        machine_body.append("No primary machine family could be selected from the current evidence.")
    if rules.machine_alternatives:
        machine_body.append(
            "Alternatives: "
            + "; ".join(
                f"{a.get('machine_class')} ({a.get('fit')}) — {a.get('reason')}" for a in rules.machine_alternatives
            )
        )
    sections.append(
        _section(
            "machine_rationale",
            "12. Machine selection rationale and constraints",
            body=machine_body,
            bullets=list(loom.notes) if loom else [],
            rule_refs=[r.rule_id for r in _module_recs(rules, "loom_selection")],
        )
    )

    missing = list(dict.fromkeys(rules.overall_missing_information + meta.missing_fields()))
    assumptions = list(dict.fromkeys(rules.assumptions))
    sections.append(
        _section(
            "assumptions",
            "13. Assumptions and missing information",
            body=[
                "The following information was not available and materially limits the specification. "
                "It must be supplied before production release."
            ],
            bullets=[f"Missing: {m}" for m in missing] + [f"Assumption: {a}" for a in assumptions],
        )
    )

    confidence_rows = [
        ["Fabric structure", c.structure.value, c.structure.confidence_band.value, "Yes" if c.structure.human_review_required else "No"],
        ["Weave", c.weave.value, c.weave.confidence_band.value, "Yes" if c.weave.human_review_required else "No"],
        ["Knit", c.knit.value, c.knit.confidence_band.value, "Yes" if c.knit.human_review_required else "No"],
        ["Weight", c.weight.value, c.weight.confidence_band.value, "Yes" if c.weight.human_review_required else "No"],
    ]
    sections.append(
        _section(
            "review",
            "14. Confidence and human-review warnings",
            body=[
                "Confidence bands are ordinal and uncalibrated. They indicate how much visual evidence "
                "supports a label, not the probability that the label is correct."
            ],
            tables=[
                ReportTable(
                    title="Property confidence",
                    columns=["Property", "Value", "Confidence", "Review required"],
                    rows=confidence_rows,
                )
            ],
            bullets=[f"Review: {flag}" for flag in (c.review_flags + rules.review_flags)]
            or ["No explicit review flags were raised; expert review is still required."],
        )
    )

    final_rows = [
        ["Fabric structure", c.structure.value],
        ["Weave / knit", f"{c.weave.value} / {c.knit.value}"],
        ["Weight class", c.weight.value],
        ["Measured GSM", f"{c.measured_gsm:g} g/m2" if c.measured_gsm is not None else "Not measured"],
        ["Surface finishes", ", ".join(f.value for f in c.surface_finishes) or "Not established"],
        ["Primary machine family", (rules.primary_machine or {}).get("machine_class", "Unresolved")],
        ["Yarn route", "Reference short-staple chain; conditional on fibre and count"],
        [
            "Finishing route",
            " → ".join(
                step.name
                for step in (fin.process_chain if fin else [])
                if step.applicability in ("core", "conditional")
            )
            or "Unresolved",
        ],
        [
            "Stitches",
            ", ".join(f"{s.value} ({s.iso_reference})" for s in c.stitches) or "Not observed",
        ],
        ["Production release", "DRAFT — requires textile-engineer review and physical trials"],
    ]
    sections.append(
        _section(
            "final_specification",
            "15. Final consolidated manufacturing specification",
            tables=[
                ReportTable(
                    title="Consolidated specification",
                    columns=["Item", "Specification"],
                    rows=final_rows,
                )
            ],
            rule_refs=[r.rule_id for r in rules.flattened_rules()],
        )
    )
    return sections


async def generate_report(
    *,
    record: AnalysisRecord,
    rules: RuleEngineResult,
    settings: Settings,
    provider: VisionProvider | None = None,
) -> ReportDocument:
    c = record.classification
    if c is None:
        raise ValueError("Report generation requires a validated classification.")
    summary = _deterministic_summary(record, rules)
    narrative_source = "deterministic"
    if provider is not None and settings.report_llm_enabled and not provider.is_fixture:
        try:
            polished, source = await _polish_summary(
                record=record, rules=rules, provider=provider, deterministic=summary
            )
            summary = polished
            narrative_source = source
        except (ProviderError, ValueError, Exception) as exc:  # noqa: BLE001 - fallback is intentional
            logger.warning("Report narrative polish rejected; keeping deterministic summary: %s", exc)
            narrative_source = f"deterministic (LLM polish unavailable: {type(exc).__name__})"

    sections = _build_sections(record, rules)
    sections[0].body = [summary]
    if narrative_source.startswith("deterministic"):
        sections[0].bullets = [
            "The executive summary is template-generated from validated fields; no language model rewrote it."
        ]
    else:
        sections[0].bullets = [
            "The executive summary was polished by a language model from a closed fact sheet. "
            "All technical recommendations remain those of the deterministic rule engine."
        ]

    return ReportDocument(
        report_version=REPORT_VERSION,
        generated_at=datetime.now(timezone.utc),
        analysis_id=record.id,
        title=record.title,
        status="draft_for_expert_review",
        executive_summary=summary,
        narrative_source=narrative_source,
        model={
            "provider": c.provenance.provider,
            "model_id": c.provenance.model_id,
            "prompt_version": c.provenance.prompt_version,
            "schema_version": c.provenance.schema_version,
            "evaluated_at": c.provenance.evaluated_at.isoformat(),
            "is_fixture": c.provenance.is_fixture,
        },
        sections=sections,
        rule_ids=[r.rule_id for r in rules.flattened_rules()],
        review_flags=list(dict.fromkeys(c.review_flags + rules.review_flags)),
        is_fixture=c.provenance.is_fixture,
        disclaimer=(
            "FabricSpec produces decision support from photographs. It does not identify fibre composition "
            "and does not replace physical testing, a tech pack, a seam trial, or a qualified textile engineer's "
            "judgement. Confidence bands are not calibrated probabilities."
        ),
    )


def render_html(report: ReportDocument, record: AnalysisRecord, rules: RuleEngineResult, settings: Settings) -> str:
    env = Environment(
        loader=FileSystemLoader(str(settings.templates_dir)),
        autoescape=select_autoescape(["html", "xml"]),
    )

    def nl2br(value: str) -> str:
        return html.escape(value).replace("\n", "<br>")

    env.filters["nl2br"] = nl2br
    template = env.get_template("manufacturing_report.html")
    return template.render(
        report=report,
        record=record,
        rules=rules,
        settings=settings,
        image_urls={image.id: f"/api/analyses/{record.id}/images/{image.id}" for image in record.images},
    )


def render_pdf(report: ReportDocument, record: AnalysisRecord, rules: RuleEngineResult, settings: Settings) -> bytes:
    from weasyprint import HTML

    document = render_html(report, record, rules, settings)
    return HTML(string=document, base_url=str(settings.data_dir)).write_pdf()


def export_json(report: ReportDocument, record: AnalysisRecord, rules: RuleEngineResult) -> dict[str, Any]:
    return {
        "report": report.model_dump(mode="json"),
        "analysis": {
            "id": record.id,
            "title": record.title,
            "created_at": record.created_at.isoformat(),
            "status": record.status.value,
            "metadata": record.metadata.model_dump(mode="json"),
            "images": [image.model_dump(mode="json") for image in record.images],
            "is_fixture": record.is_fixture,
        },
        "classification": record.classification.model_dump(mode="json") if record.classification else None,
        "rule_engine": rules.model_dump(mode="json"),
        "schema_version": report.model_dump(mode="json").get("report_version", "unknown"),
        "engine_version": rules.engine_version,
        "disclaimer": report.disclaimer,
    }
