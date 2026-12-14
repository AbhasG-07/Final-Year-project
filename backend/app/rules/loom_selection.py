"""Module 1 — loom and fabric-formation machine selection.

The output is a machine *class*, never an exact manufacturer model. Selection
depends on weave/knit structure, width, and production volume; missing
constraints are reported rather than invented. Numeric volume and width bands
are demonstration heuristics drawn from general textile-engineering practice,
not universal machine limits.
"""

from __future__ import annotations

from .base import ModuleResult, RuleInputs, RuleTrace

MODULE_ID = "loom_selection"
MODULE_NAME = "Loom / fabric formation selection"
VERSION = "1.0.0"


def _trace(
    rule_id: str,
    title: str,
    recommendation: str,
    rationale: str,
    *,
    inputs: dict[str, object] | None = None,
    source: str = "Lord & Mohamed, Weaving: Conversion of Yarn to Fabric; Spencer, Knitting Technology",
    assumptions: list[str] | None = None,
    missing: list[str] | None = None,
    review: bool = False,
    category: str = "machine",
) -> RuleTrace:
    return RuleTrace(
        rule_id=rule_id,
        title=title,
        recommendation=recommendation,
        rationale=rationale,
        inputs_used=inputs or {},
        assumptions=assumptions or [],
        missing_information=missing or [],
        human_confirmation_required=review,
        source=source,
        category=category,  # type: ignore[arg-type]
    )


def evaluate(inputs: RuleInputs) -> ModuleResult:
    result = ModuleResult(
        module_id=MODULE_ID,
        module_name=MODULE_NAME,
        version=VERSION,
        summary="",
        notes=[
            "Only a machine class is recommended. Model, reed width, shedding capacity, "
            "speed, and cost must be confirmed with a machinery supplier against a physical sample.",
            "Production-volume and width bands are indicative demonstration thresholds, not universal limits.",
        ],
    )
    missing: list[str] = []
    review = False

    if inputs.structure == "unknown":
        result.status = "insufficient_input"
        result.summary = "Fabric formation cannot be selected until the fabric structure is resolved."
        result.missing_information = [
            "Fabric structure (woven vs knitted) from a sharp macro photograph.",
            "Weave or knit subtype sufficient to determine patterning requirements.",
        ]
        result.add(
            _trace(
                "LOOM-000",
                "Structure unresolved — no machine recommendation",
                "Do not commit to a loom or knitting machine. First obtain a macro fabric close-up "
                "that resolves the yarn interlacing or loop structure.",
                "Machine selection is a hard constraint of fabric formation: a woven weave cannot be "
                "produced on a knitting machine, and dobby/jacquard patterning changes the shedding "
                "system required. Recommending a machine before the structure is known would be unsafe.",
                source="FabricSpec evidence policy; Lord & Mohamed (1982), ch. 1",
                review=True,
                category="evidence",
            )
        )
        result.human_review_required = True
        return result

    if inputs.is_knitted:
        _evaluate_knitted(inputs, result, missing)
    else:
        _evaluate_woven(inputs, result, missing)

    # If the weave/knit evidence is insufficient, do not let width/volume rules
    # imply that a machine family has been selected.
    if result.status == "insufficient_input":
        result.notes.append(
            "Width and production volume were not used to select a machine because the structure "
            "is unresolved. Resolve the weave/knit first, then re-run the selection."
        )
        result.missing_information = list(dict.fromkeys(missing))
        result.human_review_required = True
        result.summary = _summary(inputs, result)
        return result

    # Width / volume constraints depend on the fabric-formation technology.
    if inputs.is_knitted:
        if inputs.width_band == "wide":
            result.add(
                _trace(
                    "LOOM-KW01",
                    "Knitted width / machine geometry",
                    "Confirm the finished open width, then select circular-machine diameter (tubular fabric) "
                    "or flat V-bed needle-bed width (shaped panels). A wide knitted fabric does not imply a "
                    "wide weaving machine.",
                    f"Supplied fabric width is {inputs.fabric_width_cm:g} cm. For knits, width is governed by "
                    "cylinder diameter/tube flattening or needle-bed width, not by loom reed width.",
                    inputs={"fabric_width_cm": inputs.fabric_width_cm},
                    source="Spencer, Knitting Technology (2001), circular and flat-bed machine geometry",
                    missing=["Finished open width or tube diameter.", "Cut-and-sew vs fully-fashioned construction."],
                    review=True,
                )
            )
        elif inputs.width_band == "narrow":
            result.add(
                _trace(
                    "LOOM-KW02",
                    "Narrow knitted width",
                    "A small circular tube or a flat V-bed machine is likely appropriate; confirm the "
                    "finished width after relaxation and the required machine gauge.",
                    f"Supplied fabric width is {inputs.fabric_width_cm:g} cm (<150 cm).",
                    inputs={"fabric_width_cm": inputs.fabric_width_cm},
                    source="Spencer, Knitting Technology (2001)",
                    review=True,
                )
            )
        elif inputs.width_band == "unknown":
            missing.append("Finished knitted width or tube diameter for machine-geometry selection.")
            review = True

        if inputs.volume_band == "low":
            result.add(
                _trace(
                    "LOOM-KV01",
                    "Low-volume knitting",
                    "Favour a flat V-bed or sampling machine for short runs and shaped panels; a circular "
                    "machine is economical only when its minimum run is justified.",
                    "Low volumes make changeover, sampling, and panel shaping more important than raw speed. "
                    "The 1,000 m threshold is an indicative demonstration heuristic, not a machine limit.",
                    inputs={"production_volume_m": inputs.production_volume_m},
                    source="Spencer, Knitting Technology (2001); FabricSpec volume heuristic",
                    review=True,
                )
            )
        elif inputs.volume_band in ("medium", "high"):
            rule_id = "LOOM-KV02" if inputs.volume_band == "high" else "LOOM-KV03"
            result.add(
                _trace(
                    rule_id,
                    f"{inputs.volume_band.title()}-volume knitting",
                    "A circular weft-knitting machine is normally the production route for jersey, rib, or "
                    "interlock yardage; retain flat V-bed capacity for trims, collars, and shaped panels.",
                    "Circular machines produce tubular yardage at high output. Flat V-bed machines remain "
                    "necessary for fully-fashioned panels, intarsia, and some collars/cuffs.",
                    inputs={"production_volume_m": inputs.production_volume_m},
                    source="Spencer, Knitting Technology (2001)",
                    review=True,
                )
            )
        else:
            missing.append("Production volume (m) to distinguish sampling from circular production.")
            review = True
    else:
        if inputs.width_band == "wide":
            result.add(
                _trace(
                    "LOOM-W01",
                    "Wide-fabric constraint",
                    "Include projectile or wide-rapier looms in the shortlist; modern air-jets commonly cover "
                    "about 190–400 cm, so widths beyond that range need a wide-rapier or projectile machine. "
                    "Confirm reed width, selvedge, and cloth-roll handling.",
                    f"Supplied fabric width is {inputs.fabric_width_cm:g} cm (>400 cm), beyond the common "
                    "190–400 cm air-jet envelope. Projectile machines are offered up to about 655 cm and some "
                    "rapiers to about 540 cm.",
                    inputs={"fabric_width_cm": inputs.fabric_width_cm},
                    source="Picanol/Tsudakoma air-jet widths; Itema projectile and Dornier rapier width ranges (2026)",
                    missing=["Finished width, selvedge allowance, and shrinkage allowance."],
                    review=True,
                )
            )
        elif inputs.width_band == "narrow":
            result.add(
                _trace(
                    "LOOM-W03",
                    "Narrow-fabric consideration",
                    "A rapier, shuttle, or frame loom is likely a better fit than a high-speed air-jet; "
                    "narrow widths waste the productive width of wide air-jet machines.",
                    f"Supplied fabric width is {inputs.fabric_width_cm:g} cm (<150 cm).",
                    inputs={"fabric_width_cm": inputs.fabric_width_cm},
                    source="Lord & Mohamed (1982); modern air-jet width ranges (indicative)",
                )
            )
        elif inputs.width_band == "unknown":
            missing.append("Fabric width (cm) to check reed width, shrinkage allowance, and machine fit.")
            review = True

        if inputs.volume_band == "low":
            result.add(
                _trace(
                    "LOOM-V01",
                    "Low-volume production",
                    "Favour sampling or flexible short-run equipment (frame loom, sample loom, or rapier) "
                    "over a high-speed dedicated installation.",
                    "At volumes below roughly 1,000 m, changeover and minimum-run economics usually "
                    "dominate over machine speed. This band is an indicative demonstration threshold.",
                    inputs={"production_volume_m": inputs.production_volume_m},
                    source="FabricSpec production-volume heuristic; confirm against factory costing",
                    review=True,
                )
            )
        elif inputs.volume_band == "medium":
            result.add(
                _trace(
                    "LOOM-V02",
                    "Medium-volume production",
                    "A rapier loom is the usual flexible compromise for medium runs and multi-colour or "
                    "spun-yarn work; compare against a dobby/air-jet quote.",
                    "Rapier weft insertion handles a broad yarn range and several colours at moderate speed, "
                    "which suits medium volumes where flexibility matters.",
                    inputs={"production_volume_m": inputs.production_volume_m},
                    source="Lord & Mohamed (1982); Picanol/Dornier rapier specifications (indicative)",
                )
            )
        elif inputs.volume_band == "high":
            result.add(
                _trace(
                    "LOOM-V03",
                    "High-volume production",
                    "Shortlist air-jet (or projectile for heavy/wide work) after confirming yarn strength, "
                    "cleanliness, and the required weft colour count.",
                    "At volumes above roughly 10,000 m, high-speed weft insertion usually justifies dedicated "
                    "equipment. Air-jet requires strong, clean yarn and is intolerant of weak or hairy yarns.",
                    inputs={"production_volume_m": inputs.production_volume_m},
                    source="Lord & Mohamed (1982); Picanol/Toyota air-jet specifications (indicative)",
                    review=True,
                )
            )
        else:
            missing.append("Production volume (m) to distinguish sampling, flexible, and high-speed equipment.")
            review = True

        if inputs.thermoplastic_declared and not inputs.cellulosic_declared and not inputs.protein_declared:
            result.add(
                _trace(
                    "LOOM-WJ",
                    "Water-jet candidate for hydrophobic filament",
                    "If the declared synthetic is a continuous filament (not staple) and the fabric is "
                    "hydrophobic, evaluate water-jet weaving as well as air-jet. Do not use water-jet for "
                    "cotton, wool, or other absorbent yarns.",
                    "Water-jet machines are used for polyester and nylon filament cloth and can exceed 1,000 rpm, "
                    "but the yarn must not absorb water. The declared material does not currently distinguish "
                    "filament from staple, so this remains conditional.",
                    inputs={"declared_material": inputs.declared_material},
                    source="Toyota Industries and Tsudakoma water-jet guidance; Gohl & Vilensky (fibre properties)",
                    missing=["Filament vs staple yarn architecture.", "Hydrophobicity of the actual yarn."],
                    review=True,
                )
            )

    result.missing_information = list(dict.fromkeys(missing))
    result.human_review_required = result.human_review_required or review
    if not result.summary:
        result.summary = _summary(inputs, result)
    return result


def _evaluate_woven(inputs: RuleInputs, result: ModuleResult, missing: list[str]) -> None:
    weave = inputs.weave
    base = {"structure": inputs.structure, "weave": weave}
    result.status = "conditional"

    if weave == "jacquard":
        result.add(
            _trace(
                "LOOM-020",
                "Jacquard shedding is indicated",
                "A jacquard loom is required for the observed large-repeat or figurative pattern; "
                "confirm the pattern repeat and warp-end count before selecting a machine.",
                "Jacquard shedding controls individual warp ends, which is the only way to weave motifs "
                "whose repeat or complexity exceeds the shaft/heddle capacity of a dobby. A jacquard can "
                "also weave dobby designs, but at lower speed and higher cost.",
                inputs=base,
                source="Lord & Mohamed (1982), shedding systems",
                missing=["Pattern repeat width and height.", "Warp-end count and harness capacity."],
                review=True,
            )
        )
        result.primary_machine = {
            "machine_class": "Electronic jacquard loom",
            "fit": "primary",
            "reason": "Large or complex motif requires individual warp-end control.",
        }
        result.machine_alternatives.append(
            {
                "machine_class": "Dobby loom",
                "fit": "rejected_unless_repeat_fits",
                "reason": "Only viable if the repeat fits the available shafts and is not truly jacquard.",
            }
        )
    elif weave == "dobby":
        result.add(
            _trace(
                "LOOM-030",
                "Dobby shedding is indicated",
                "Select a dobby loom for the small geometric repeat; at high volume, an air-jet loom "
                "with a dobby shedding motion is the usual production route.",
                "Dobby shedding supports small geometric repeats (stripes, checks, small motifs) beyond "
                "cam/tappet capability. The repeat must be checked against the dobby's shaft count.",
                inputs=base,
                source="Lord & Mohamed (1982), shedding systems",
                missing=["Repeat size and shaft count.", "Weft colour sequence."],
                review=True,
            )
        )
        result.primary_machine = {
            "machine_class": "Dobby loom (rapier or air-jet weft insertion)",
            "fit": "primary",
            "reason": "Small geometric repeat requires dobby shedding.",
        }
    elif weave == "plain":
        result.add(
            _trace(
                "LOOM-040",
                "Plain-weave shedding",
                "A cam/tappet (plain) loom is the lowest-cost shedding route for a true 1/1 plain weave; "
                "use dobby/rapier only if the width or yarn requires it.",
                "Plain weave requires only two harness positions in its simplest form, so cam shedding "
                "avoids the cost of a dobby or jacquard. The weave itself does not constrain weft insertion.",
                inputs=base,
                source="Lord & Mohamed (1982), shedding systems",
            )
        )
        result.primary_machine = {
            "machine_class": "Cam/tappet loom (weft insertion selected by volume and width)",
            "fit": "primary",
            "reason": "1/1 interlacing requires only simple shedding; weft insertion is chosen by economics.",
        }
    elif weave == "twill":
        result.add(
            _trace(
                "LOOM-050",
                "Twill shedding",
                "Use a cam/tappet loom for a simple repeating twill, or a dobby if the twill is part of a "
                "larger geometric design; select weft insertion from volume and width.",
                "Simple 2/1, 2/2, or 3/1 twills repeat on a small number of harnesses and can be cam-driven. "
                "The diagonal is a weave effect, not a print effect, and must be confirmed on the macro image.",
                inputs=base,
                source="Lord & Mohamed (1982), weave shedding",
                missing=["Twill repeat (2/1, 2/2, 3/1) and direction."],
                review=True,
            )
        )
        result.primary_machine = {
            "machine_class": "Cam/tappet or dobby loom",
            "fit": "primary",
            "reason": "Simple twill repeat; dobby only if the design requires additional shafts.",
        }
    elif weave == "satin":
        result.add(
            _trace(
                "LOOM-060",
                "Satin/sateen shedding",
                "Use a dobby or jacquard shedding system capable of the required harness count; confirm the "
                "float length and harness count from the macro image. Four-harness satin exists; 5- and "
                "8-harness satins are common and need correspondingly more harnesses.",
                "Satin is defined by long floats over four or more yarns. A 4-harness satin can be woven on "
                "some cam systems, while 5- and 8-harness satins generally need dobby or jacquard shedding. "
                "The harness count, not the word 'satin' alone, determines the shedding requirement.",
                inputs=base,
                source="Lord & Mohamed (1982); weave-structure definitions",
                missing=["Satin harness count (4, 5, or 8).", "Warp/weft float direction."],
                review=True,
            )
        )
        result.primary_machine = {
            "machine_class": "Dobby or jacquard loom (harness count matched to the satin repeat)",
            "fit": "primary",
            "reason": "Long floats require multi-harness shedding; 4-, 5-, and 8-harness satins differ.",
        }
    elif weave in ("other", "not_applicable"):
        result.status = "insufficient_input"
        result.add(
            _trace(
                "LOOM-070",
                "Weave outside the supported taxonomy",
                "Obtain a clearer macro image and a weave repeat diagram before selecting a loom; "
                "an unusual compound or multi-layer weave may need specialist machinery.",
                "The observed structure does not map cleanly to plain, twill, satin, dobby, or jacquard. "
                "Machine selection cannot be reduced to a standard class without identifying the interlacing.",
                inputs=base,
                source="FabricSpec evidence policy",
                review=True,
                category="evidence",
            )
        )
        missing.append("A resolved weave repeat and, if possible, a fabric technician's confirmation.")
        result.human_review_required = True
    else:
        result.status = "insufficient_input"
        result.add(
            _trace(
                "LOOM-010",
                "Weave unresolved — no specific loom recommendation",
                "Do not select a shedding system yet. Provide a macro close-up that resolves the "
                "interlacing, or a weave repeat diagram from the mill.",
                "Plain, twill, satin, dobby, and jacquard place different hard requirements on shedding. "
                "A machine recommendation without a weave would be a guess.",
                inputs=base,
                source="FabricSpec evidence policy",
                review=True,
                category="evidence",
            )
        )
        missing.append("Resolved weave structure from a macro fabric close-up.")
        result.human_review_required = True


def _evaluate_knitted(inputs: RuleInputs, result: ModuleResult, missing: list[str]) -> None:
    knit = inputs.knit
    base = {"structure": inputs.structure, "knit": knit}
    result.status = "conditional"

    if knit in ("jersey", "rib", "interlock"):
        result.add(
            _trace(
                "LOOM-KNIT-01",
                "Circular weft knitting is indicated",
                "Select a circular weft-knitting machine for yardage in the observed structure; use a "
                "flat V-bed machine instead if shaped panels, fully-fashioned trims, or intarsia are required.",
                f"{knit.title()} is a weft-knitted structure. Circular machines produce high-volume tubular "
                "yardage; flat V-bed machines produce shaped panels and trims. The choice depends on garment "
                "construction, not only on the stitch.",
                inputs=base,
                source="Spencer, Knitting Technology (2001)",
                missing=["Finished open width / tube diameter.", "Gauge and required fabric weight."],
                review=True,
            )
        )
        result.primary_machine = {
            "machine_class": "Circular weft-knitting machine",
            "fit": "primary",
            "reason": f"{knit.title()} is normally produced as circular yardage for cut-and-sew garments.",
        }
        result.machine_alternatives.append(
            {
                "machine_class": "Flat V-bed knitting machine",
                "fit": "alternative",
                "reason": "Use for shaped panels, fully-fashioned collars/cuffs, or intarsia.",
            }
        )
    elif knit == "purl":
        result.add(
            _trace(
                "LOOM-KNIT-02",
                "Purl structure — specialist machine",
                "Confirm machine availability before committing: purl structures are commonly produced on "
                "flat or special circular purl machines, and are less widely available than jersey/rib.",
                "Purl loops alternate faces and create horizontal ridges; not every knitting mill has the "
                "specialised needle arrangement required. This is a machine-availability constraint, not a "
                "quality judgement.",
                inputs=base,
                source="Spencer, Knitting Technology (2001)",
                missing=["Machine gauge and availability at the intended factory."],
                review=True,
            )
        )
        result.primary_machine = {
            "machine_class": "Flat or special circular purl machine",
            "fit": "conditional",
            "reason": "Purl structures require a specific needle arrangement; confirm availability.",
        }
    elif knit == "other":
        result.status = "insufficient_input"
        result.add(
            _trace(
                "LOOM-KNIT-03",
                "Knit subtype unresolved",
                "Provide a macro image that shows the loop structure, or a fabric technician's "
                "identification, before selecting a knitting machine.",
                "Jersey, rib, interlock, and purl require different machine configurations. A generic "
                "'knitted' label is not enough to specify equipment.",
                inputs=base,
                source="Spencer, Knitting Technology (2001)",
                review=True,
                category="evidence",
            )
        )
        missing.append("Knit subtype (jersey, rib, interlock, purl).")
        result.human_review_required = True
    else:
        result.add(
            _trace(
                "LOOM-KNIT-04",
                "Knit subtype unresolved — provisional circular route",
                "A circular weft-knitting route is the provisional family for cut-and-sew knitwear, but "
                "confirm the loop structure before selecting gauge or machine type.",
                "The fabric is knitted but the subtype is unknown. Circular weft knitting is the most common "
                "route for apparel yardage, yet gauge and needle configuration depend on the unresolved subtype.",
                inputs=base,
                source="Spencer, Knitting Technology (2001)",
                missing=["Knit subtype and loop diagram.", "Finished width / tube diameter."],
                review=True,
                category="evidence",
            )
        )
        result.primary_machine = {
            "machine_class": "Circular weft-knitting machine (provisional)",
            "fit": "conditional",
            "reason": "Knitted structure established; subtype still unresolved.",
        }
        missing.append("Knit subtype to choose gauge and needle configuration.")
        result.human_review_required = True


def _summary(inputs: RuleInputs, result: ModuleResult) -> str:
    if result.primary_machine:
        machine = result.primary_machine["machine_class"]
        return (
            f"Primary machine family: {machine}. Selection is based on "
            f"{'a ' + inputs.weave + ' weave' if inputs.is_woven else inputs.knit + ' knit structure'}, "
            f"width ({inputs.width_band}), and volume ({inputs.volume_band}). "
            "Confirm the exact model, reed width, and gauge with a supplier."
        )
    return "No machine family can be selected confidently from the current evidence."
