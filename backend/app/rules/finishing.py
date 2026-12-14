"""Module 3 — finishing process chain.

Finishing is where an unconstrained language model is most dangerous: it will
happily invent temperatures, pH values, and chemical concentrations. This
module emits an ordered chain with applicability conditions and refuses to
prescribe recipes or fibre-incompatible processes.
"""

from __future__ import annotations

from .base import ModuleResult, ProcessStep, RuleInputs, RuleTrace

MODULE_ID = "finishing"
MODULE_NAME = "Finishing process chain"
VERSION = "1.0.0"


def _step(
    order: int,
    key: str,
    name: str,
    rationale: str,
    rule_id: str,
    *,
    applicability: str = "core",
    condition: str | None = None,
) -> ProcessStep:
    return ProcessStep(
        order=order,
        key=key,
        name=name,
        applicability=applicability,  # type: ignore[arg-type]
        condition=condition,
        rationale=rationale,
        rule_id=rule_id,
    )


def _trace(
    rule_id: str,
    title: str,
    recommendation: str,
    rationale: str,
    *,
    source: str,
    missing: list[str] | None = None,
    assumptions: list[str] | None = None,
    review: bool = False,
    category: str = "process",
) -> RuleTrace:
    return RuleTrace(
        rule_id=rule_id,
        title=title,
        recommendation=recommendation,
        rationale=rationale,
        inputs_used={},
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
        status="conditional",
        summary="",
        notes=[
            "No chemical concentrations, temperatures, pH values, dwell times, or liquor ratios are "
            "prescribed. Those require fibre identity, colour targets, water quality, and a dyehouse trial.",
            "Finishing compatibility is a fibre-chemistry constraint, not a visual preference.",
        ],
    )
    missing = [
        "Fibre composition (mercerisation and heat-setting cannot be released without it).",
        "Colour / whiteness target and colour-fastness requirements.",
        "Size composition on the warp (for desizing).",
        "Target hand-feel and any functional-finish performance standard.",
        "Factory chemical inventory, effluent limits, and restricted-substance compliance.",
    ]

    finishes = set(inputs.surface_finishes)
    chain: list[ProcessStep] = []
    order = 1

    # 1. Desizing — woven, sized fabrics only.
    if inputs.is_woven:
        chain.append(
            _step(
                order,
                "desizing",
                "Desizing",
                "Removes warp size before wet finishing. The route depends on whether the warp was sized "
                "and on the size chemistry (starch, PVA, or modified size), which is not known from a photo.",
                "FIN-001",
                applicability="conditional",
                condition="Woven fabric with a sized warp; confirm size composition with the mill.",
            )
        )
        result.add(
            _trace(
                "FIN-001",
                "Desizing is conditional on warp sizing",
                "Confirm whether the warp was sized and with what. Do not run a desizing recipe until the "
                "size chemistry is known.",
                "Desizing is necessary for sized woven fabrics but is not applicable to typical weft knits. "
                "Starch and PVA sizes need different removal routes, and a wrong route can leave residual size "
                "or damage the fabric.",
                source="Marsh, An Introduction to Textile Finishing; Broadbent, Basic Principles of Textile Coloration",
                missing=["Warp size composition and add-on."],
                review=True,
            )
        )
        order += 1
    else:
        result.add(
            _trace(
                "FIN-000",
                "Desizing not applicable to the observed knit structure",
                "Exclude desizing from the base chain unless the mill confirms a sized warp or a "
                "size-like preparation on a warp-knitted fabric.",
                "Desizing is a woven-warp preparation. Applying it to a weft-knitted garment is normally "
                "unnecessary and adds wet-processing risk.",
                source="Marsh, An Introduction to Textile Finishing",
                category="constraint",
            )
        )

    # 2. Scouring.
    chain.append(
        _step(
            order,
            "scouring",
            "Scouring",
            "Removes oils, waxes, pectins, and knitting/weaving lubricants. The chemistry and severity are "
            "fibre-specific and must be set by the dyehouse.",
            "FIN-002",
        )
    )
    result.add(
        _trace(
            "FIN-002",
            "Scouring is a base preparation step",
            "Include scouring in the base chain, but select the chemistry and severity only after the fibre "
            "composition is confirmed.",
            "All apparel fabrics need preparation before dyeing or finishing. Alkali sensitivity differs "
            "sharply between cellulosic, protein, and synthetic fibres, so a single generic recipe is unsafe.",
            source="Marsh, An Introduction to Textile Finishing; Broadbent (2001)",
            missing=["Fibre composition for scouring chemistry."],
            review=True,
        )
    )
    order += 1

    # 3. Bleaching.
    chain.append(
        _step(
            order,
            "bleaching",
            "Bleaching",
            "Removes natural colour for white or bright shades. It may be omitted for dark shades or "
            "fibres that are damaged by the required oxidant.",
            "FIN-003",
            applicability="conditional",
            condition="White/pale target shade or a dyeing route that needs a clean base.",
        )
    )
    result.add(
        _trace(
            "FIN-003",
            "Bleaching is shade- and fibre-dependent",
            "Decide bleaching after the colour target and fibre composition are known. Do not bleach a "
            "protein fibre with a cotton bleach route.",
            "Bleaching improves whiteness and dye brightness but can degrade protein fibres and some "
            "elastane-containing fabrics. The colour target is not available from the photographs.",
            source="Broadbent (2001); Marsh, An Introduction to Textile Finishing",
            missing=["Colour/whiteness target.", "Fibre composition."],
            review=True,
        )
    )
    order += 1

    # 4. Mercerisation.
    mercerise_condition = "Cellulosic fibre confirmed; improves lustre, strength, and dye uptake."
    if inputs.cellulosic_declared and not inputs.protein_declared:
        merc_applicability = "conditional"
        merc_review = True
        merc_recommendation = (
            "Mercerisation is compatible with the declared cellulosic component, but confirm the blend "
            "and the intended sheen before releasing it."
        )
    elif inputs.protein_declared or (inputs.thermoplastic_declared and not inputs.cellulosic_declared):
        merc_applicability = "not_applicable"
        merc_review = False
        merc_recommendation = (
            "Do not apply mercerisation: the declared fibre is not cellulosic and would be damaged."
        )
    else:
        merc_applicability = "withheld"
        merc_review = True
        merc_recommendation = (
            "Do not release mercerisation until a cellulosic fibre is confirmed. It is not a universal "
            "lustre treatment."
        )
    chain.append(
        _step(
            order,
            "mercerisation",
            "Mercerisation",
            "A strong-alkali treatment that swells cellulosic fibres and improves lustre, strength, and dye "
            "uptake. It is incompatible with protein and many synthetic fibres.",
            "FIN-004",
            applicability=merc_applicability,
            condition=mercerise_condition,
        )
    )
    result.add(
        _trace(
            "FIN-004",
            "Mercerisation requires a cellulosic fibre",
            merc_recommendation,
            "Mercerisation is a fibre-chemistry decision. Applying it to wool, silk, or an unconfirmed "
            "blend risks fibre damage. A visual sheen can come from calendering or a resin finish, so a "
            "mercerised look in a photograph is not proof that mercerisation is appropriate.",
            source="Marsh, An Introduction to Textile Finishing; Gohl & Vilensky, Textile Science",
            missing=[] if inputs.cellulosic_declared else ["Confirmed cellulosic fibre composition."],
            review=merc_review,
            category="constraint",
        )
    )
    order += 1

    # 5. Heat-setting.
    if inputs.thermoplastic_declared:
        heat_applicability = "conditional"
        heat_recommendation = (
            "Heat-setting is compatible with the declared thermoplastic component; confirm the blend, "
            "elastane content, and dimensional-stability target before setting conditions."
        )
        heat_missing = ["Fibre blend ratio and elastane content."]
        heat_review = True
    elif inputs.cellulosic_declared or inputs.protein_declared:
        heat_applicability = "not_applicable"
        heat_recommendation = "Do not prescribe heat-setting: the declared fibres are not thermoplastic."
        heat_missing = []
        heat_review = False
    else:
        heat_applicability = "withheld"
        heat_recommendation = (
            "Do not prescribe heat-setting until a thermoplastic fibre is confirmed. It is not a universal "
            "stabilisation step."
        )
        heat_missing = ["Confirmed thermoplastic fibre composition."]
        heat_review = True
    chain.append(
        _step(
            order,
            "heat_setting",
            "Heat-setting",
            "Stabilises thermoplastic fibres and sets twist/dimensions. It has no useful effect on cotton, "
            "wool, silk, or viscose and can yellow or degrade them.",
            "FIN-005",
            applicability=heat_applicability,
            condition="Thermoplastic synthetic fibre confirmed.",
        )
    )
    result.add(
        _trace(
            "FIN-005",
            "Heat-setting is restricted to thermoplastics",
            heat_recommendation,
            "Heat-setting works by relaxing and re-setting molecular orientation in thermoplastic fibres. "
            "Without a confirmed thermoplastic component, the process is at best ineffective and at worst "
            "damaging.",
            source="Marsh, An Introduction to Textile Finishing; Gohl & Vilensky",
            missing=heat_missing,
            review=heat_review,
            category="constraint",
        )
    )
    order += 1

    # 6. Dyeing.
    chain.append(
        _step(
            order,
            "dyeing",
            "Dyeing",
            "Applies colour. The dye class follows the fibre (reactive for cellulose, acid for protein/nylon, "
            "disperse for polyester), so the recipe is withheld until composition is known.",
            "FIN-006",
            applicability="conditional",
            condition="Colour target requires dyeing; select dye class from confirmed fibre composition.",
        )
    )
    result.add(
        _trace(
            "FIN-006",
            "Dye class is a fibre-chemistry decision",
            "Record the colour target and confirm fibre composition before selecting a dye class. No dye "
            "recipe, temperature, or auxiliary system is issued by this engine.",
            "Reactive, acid, disperse, vat, and pigment routes are not interchangeable. Recommending one "
            "without fibre identity would violate the project's fibre-identification exclusion.",
            source="Broadbent, Basic Principles of Textile Coloration",
            missing=["Fibre composition.", "Colour target and fastness standard."],
            review=True,
            category="constraint",
        )
    )
    order += 1

    # 7. Printing — only when observed.
    if "printed" in finishes:
        chain.append(
            _step(
                order,
                "printing",
                "Printing / print preparation",
                "The surface pattern was classified as printed. Confirm the print method and colour-fastness "
                "requirement; the print design is not a weave or jacquard structure.",
                "FIN-007",
                applicability="conditional",
                condition="Printed surface confirmed by the visual classifier; select print method with the printer.",
            )
        )
        result.add(
            _trace(
                "FIN-007",
                "Printed surface — separate printing from weaving",
                "Plan a print preparation route rather than a woven-pattern route. Confirm the print method "
                "(screen, digital, rotary) and fastness standard with the printer.",
                "A printed motif can mimic a jacquard or dobby design. The visual classifier flagged a "
                "surface print; the manufacturing route is printing, not a more complex shedding system.",
                source="Broadbent (2001); FabricSpec visual-taxonomy rule",
                missing=["Print method and colour-fastness standard."],
                review=True,
            )
        )
        order += 1

    # 8. Mechanical finishing mapped from observed surface.
    if "brushed_napped" in finishes:
        chain.append(
            _step(
                order,
                "raising",
                "Raising / brushing",
                "Produces the observed nap by lifting fibre ends. The intensity must be tuned to fibre strength "
                "and the target hand; over-raising weakens the fabric.",
                "FIN-008",
                applicability="conditional",
                condition="Brushed/napped surface confirmed; fibre strength adequate for raising.",
            )
        )
        result.add(
            _trace(
                "FIN-008",
                "Raising for the observed brushed surface",
                "Include a raising/brushing trial, then confirm the nap depth and strength loss against the "
                "target hand.",
                "A brushed surface is a mechanical finish, not a fibre identity. The number of raising passes "
                "and cylinder settings require a pilot trial.",
                source="Marsh, An Introduction to Textile Finishing",
                missing=["Fibre strength/elongation.", "Target nap depth."],
                review=True,
            )
        )
        order += 1

    if "calendered" in finishes:
        chain.append(
            _step(
                order,
                "calendering",
                "Calendering",
                "Flattens the surface and develops sheen. Thermoplastic fabrics may retain the effect; "
                "cellulosic effects are less durable.",
                "FIN-009",
                applicability="conditional",
                condition="Calendered surface confirmed; confirm durable vs temporary effect.",
            )
        )
        result.add(
            _trace(
                "FIN-009",
                "Calendering for the observed pressed sheen",
                "Include calendering in the trial plan, but distinguish a durable thermoplastic set from a "
                "temporary mechanical press.",
                "Calendering is mechanical and does not change fibre composition. Its durability depends on "
                "fibre thermoplasticity and any resin treatment.",
                source="Marsh, An Introduction to Textile Finishing",
                missing=["Fibre composition for durability expectation."],
                review=True,
            )
        )
        order += 1

    if "embossed" in finishes:
        emboss_applicability = "conditional" if inputs.thermoplastic_declared else "withheld"
        chain.append(
            _step(
                order,
                "embossing",
                "Embossing",
                "Creates a raised/impressed relief. A durable emboss normally requires a thermoplastic fibre "
                "or a resin system; otherwise the effect is temporary.",
                "FIN-010",
                applicability=emboss_applicability,
                condition="Thermoplastic or resin-treated fabric confirmed.",
            )
        )
        if inputs.thermoplastic_declared:
            emboss_rec = (
                "Confirm the thermoplastic component and the emboss pattern before releasing a heat/pressure "
                "trial; a durable relief is plausible but not guaranteed."
            )
            emboss_missing = ["Resin compatibility and emboss durability target."]
        else:
            emboss_rec = (
                "Embossing is withheld: no thermoplastic fibre is confirmed. Confirm a thermoplastic component "
                "or a resin system before promising a durable relief; otherwise treat it as temporary."
            )
            emboss_missing = ["Thermoplastic content or resin compatibility."]
        result.add(
            _trace(
                "FIN-010",
                "Embossing requires a settable surface",
                emboss_rec,
                "Embossing is a heat/pressure relief process. Without a settable polymer or resin, the relief "
                "relaxes on washing or wear.",
                source="Marsh, An Introduction to Textile Finishing",
                missing=emboss_missing,
                review=True,
                category="constraint",
            )
        )
        order += 1

    # 9. Compaction / relaxation for knits.
    if inputs.is_knitted:
        chain.append(
            _step(
                order,
                "compaction",
                "Compaction / relaxation drying",
                "Removes knitting stresses and controls shrinkage and loop distortion. It is a knit-specific "
                "finishing step.",
                "FIN-011",
                applicability="conditional",
                condition="Knitted fabric; confirm shrinkage target and machine capability.",
            )
        )
        result.add(
            _trace(
                "FIN-011",
                "Relaxation/compaction for knitted fabric",
                "Include a relaxation/compaction trial to control residual shrinkage and loop distortion.",
                "Knitted loops store internal stress. Without relaxation, garments can shrink or skew after "
                "washing. The exact compaction setting requires a shrinkage trial.",
                source="Spencer, Knitting Technology (2001); Marsh",
                missing=["Shrinkage target and washing standard."],
                review=True,
            )
        )
        order += 1

    # 10. Chemical finishing.
    chain.append(
        _step(
            order,
            "chemical_finishing",
            "Chemical finishing",
            "Softener, repellency, anti-pilling, or other functional finish only if the intended use requires "
            "it and the chemistry is compatible with the confirmed fibre.",
            "FIN-012",
            applicability="conditional",
            condition="Functional performance requirement and fibre compatibility confirmed.",
        )
    )
    result.add(
        _trace(
            "FIN-012",
            "Chemical finishing is requirement-driven",
            "Do not add a chemical finish by default. Specify it only against a performance requirement "
            "(e.g. water repellency for outerwear) and a fibre-compatible chemistry.",
            "Chemical finishes add cost, effluent load, and restricted-substance risk. The intended use is "
            "user-supplied and often incomplete, so no formulation is issued.",
            source="Marsh, An Introduction to Textile Finishing; restricted-substance practice",
            missing=["Performance requirement and chemical compliance target."],
            review=True,
            category="constraint",
        )
    )
    order += 1

    # 11. Inspection.
    chain.append(
        _step(
            order,
            "inspection",
            "Final inspection and testing",
            "Verify appearance, hand, shrinkage, colour fastness, and dimensional stability against the "
            "agreed specification.",
            "FIN-013",
        )
    )
    result.process_chain = chain
    result.missing_information = list(dict.fromkeys(missing))
    result.human_review_required = True

    active = [s.name for s in chain if s.applicability in ("core", "conditional")]
    withheld = [s.name for s in chain if s.applicability == "withheld"]
    result.summary = (
        f"{len(active)} finishing steps are indicated or conditional; {len(withheld)} are withheld pending "
        "fibre confirmation. "
        + ("Mercerisation is withheld. " if "Mercerisation" in withheld else "")
        + ("Heat-setting is withheld. " if "Heat-setting" in withheld else "")
        + "No chemical recipe or process parameter is prescribed."
    )
    return result
