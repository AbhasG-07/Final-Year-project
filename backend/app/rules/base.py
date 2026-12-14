"""Shared types for the deterministic textile rule engine.

A rule is a pure function of its inputs. Every recommendation carries a stable
rule ID, the inputs it used, an engineering rationale, its assumptions, the
information it still needs, and a technical source. The engine never guesses a
machine model, a chemical recipe, or a fibre-dependent parameter.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field


class RuleInputs(BaseModel):
    analysis_id: str
    structure: str = "unknown"
    weave: str = "unknown"
    knit: str = "unknown"
    weight_class: str = "unknown"
    measured_gsm: float | None = None
    surface_finishes: list[str] = Field(default_factory=list)
    stitches: list[str] = Field(default_factory=list)
    garment_category: str | None = None
    intended_use: str | None = None
    fabric_width_cm: float | None = None
    production_volume_m: float | None = None
    declared_material: str | None = None
    care_label_text: str | None = None
    declared_fibers: list[str] = Field(default_factory=list)
    cellulosic_declared: bool = False
    protein_declared: bool = False
    thermoplastic_declared: bool = False
    elastane_declared: bool = False
    blend_declared: bool = False
    construction_observations: list[str] = Field(default_factory=list)
    has_macro: bool = False
    has_seam: bool = False
    has_full_garment: bool = False

    @property
    def is_woven(self) -> bool:
        return self.structure == "woven"

    @property
    def is_knitted(self) -> bool:
        return self.structure == "knitted"

    @property
    def composition_known(self) -> bool:
        return bool(self.declared_fibers)

    @property
    def volume_band(self) -> Literal["low", "medium", "high", "unknown"]:
        if self.production_volume_m is None:
            return "unknown"
        if self.production_volume_m < 1_000:
            return "low"
        if self.production_volume_m <= 10_000:
            return "medium"
        return "high"

    @property
    def width_band(self) -> Literal["narrow", "standard", "wide", "unknown"]:
        if self.fabric_width_cm is None:
            return "unknown"
        if self.fabric_width_cm < 150:
            return "narrow"
        if self.fabric_width_cm <= 400:
            return "standard"
        return "wide"


class RuleTrace(BaseModel):
    rule_id: str
    title: str
    recommendation: str
    rationale: str
    inputs_used: dict[str, Any] = Field(default_factory=dict)
    assumptions: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    human_confirmation_required: bool = False
    source: str
    category: Literal["machine", "process", "construction", "constraint", "evidence"] = "process"


class ProcessStep(BaseModel):
    order: int
    key: str
    name: str
    applicability: Literal["core", "conditional", "not_applicable", "withheld"] = "core"
    condition: str | None = None
    rationale: str
    rule_id: str


class ModuleResult(BaseModel):
    module_id: str
    module_name: str
    version: str
    status: Literal["ok", "conditional", "insufficient_input"] = "ok"
    summary: str
    recommendations: list[RuleTrace] = Field(default_factory=list)
    process_chain: list[ProcessStep] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    human_review_required: bool = False
    primary_machine: dict[str, Any] | None = None
    machine_alternatives: list[dict[str, Any]] = Field(default_factory=list)

    def add(self, trace: RuleTrace) -> None:
        if any(existing.rule_id == trace.rule_id for existing in self.recommendations):
            return
        self.recommendations.append(trace)
        if trace.human_confirmation_required:
            self.human_review_required = True


class RuleEngineResult(BaseModel):
    analysis_id: str
    engine_version: str
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    inputs: RuleInputs
    modules: list[ModuleResult]
    primary_machine: dict[str, Any] | None = None
    machine_alternatives: list[dict[str, Any]] = Field(default_factory=list)
    overall_missing_information: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    review_flags: list[str] = Field(default_factory=list)
    is_deterministic: bool = True

    def module(self, module_id: str) -> ModuleResult | None:
        return next((m for m in self.modules if m.module_id == module_id), None)

    def flattened_rules(self) -> list[RuleTrace]:
        return [trace for module in self.modules for trace in module.recommendations]


ENGINE_VERSION = "1.0.0"
