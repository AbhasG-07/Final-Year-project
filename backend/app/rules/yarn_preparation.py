"""Module 2 — yarn preparation process chain.

The paper's proposed short-staple sequence is preserved as the reference route:
opening → carding → combing (if applicable) → drawing → roving → spinning →
winding. Because fibre composition and yarn count are unavailable, every
fibre-dependent branch is conditional and no machine parameters are emitted.
"""

from __future__ import annotations

from .base import ModuleResult, ProcessStep, RuleInputs, RuleTrace

MODULE_ID = "yarn_preparation"
MODULE_NAME = "Yarn preparation process chain"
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
            "Combing is not universal: it depends on fibre length distribution, yarn count, "
            "strength/cleanliness requirements, and cost.",
            "No draft, speed, twist, temperature, or count parameters are prescribed. Those require "
            "fibre identity and a yarn specification.",
        ],
    )
    missing = [
        "Fibre composition (out of scope for RGB photography; a declared care label is not verified).",
        "Target yarn count (Ne/Nm/tex).",
        "Twist direction and twist level.",
        "Blend ratio and component fibre lengths.",
    ]

    chain: list[ProcessStep] = [
        _step(
            1,
            "opening",
            "Opening and cleaning",
            "Opens compressed fibre tufts, removes heavy trash, and provides a uniform feed to carding. "
            "The exact opening line depends on fibre type and cleanliness.",
            "YRN-001",
        ),
        _step(
            2,
            "carding",
            "Carding",
            "Individualises fibres, removes neps and fine trash, and forms a carded sliver. Carding is "
            "common to short-staple and woollen routes but the clothing and settings are fibre-specific.",
            "YRN-002",
        ),
        _step(
            3,
            "combing",
            "Combing",
            "Removes short fibres and aligns long fibres for finer, stronger, cleaner yarns. It is inserted "
            "only when the yarn count and quality requirement justify the extra cost.",
            "YRN-003",
            applicability="conditional",
            condition="Fine yarn count and/or high strength and cleanliness requirement; confirm fibre length.",
        ),
        _step(
            4,
            "drawing",
            "Drawing",
            "Doubles and drafts slivers to improve uniformity and fibre parallelisation. The number of "
            "passages depends on the fibre and the spinning route.",
            "YRN-004",
        ),
        _step(
            5,
            "roving",
            "Roving",
            "Reduces the drawn sliver to a finer roving suitable for ring spinning. Rotor spinning normally "
            "bypasses roving.",
            "YRN-005",
            applicability="conditional",
            condition="Ring-spinning route; not used for the usual rotor-spinning route.",
        ),
        _step(
            6,
            "spinning",
            "Spinning",
            "Converts roving or sliver into yarn. Ring, rotor, air-jet, or other systems are selected on "
            "count, fibre, quality, and cost; the choice is withheld until the yarn specification exists.",
            "YRN-006",
            applicability="conditional",
            condition="Spinning system to be selected after fibre and yarn count are confirmed.",
        ),
        _step(
            7,
            "winding",
            "Winding and clearing",
            "Builds a stable package and removes thick/thin defects and foreign matter. Winding tension and "
            "clearer settings are yarn-specific.",
            "YRN-007",
        ),
    ]
    result.process_chain = chain

    result.add(
        _trace(
            "YRN-010",
            "Reference short-staple route",
            "Use opening → carding → drawing → (roving) → spinning → winding as the reference route, "
            "with combing inserted only if the quality requirement justifies it.",
            "This is the paper's short-staple model. It is a reference chain, not a recipe: the fibre, "
            "count, and spinning system must be confirmed before the route is frozen.",
            source="Gohl & Vilensky, Textile Science; general short-staple yarn engineering",
            missing=missing,
            assumptions=["The garment uses a staple-fibre yarn unless a filament route is later confirmed."],
            review=True,
        )
    )

    if inputs.is_knitted:
        result.add(
            _trace(
                "YRN-020",
                "Knitting-yarn requirements",
                "Specify a knitting yarn with the elongation, cleanliness, and wax/lubrication needed for "
                "the knitting machine; do not carry over weaving-yarn twist levels unchanged.",
                "Knitting bends yarn into loops and is less tolerant of thick places and slubs. Yarn "
                "uniformity, elongation, and friction control matter more than the high twist used for "
                "some woven warps. Exact values require a yarn specification and knitting trial.",
                source="Spencer, Knitting Technology (2001)",
                missing=["Yarn count and elongation target.", "Knitting machine gauge and speed."],
                review=True,
            )
        )

    if inputs.blend_declared:
        result.add(
            _trace(
                "YRN-030",
                "Blend route requires reconciliation",
                "Define the blend at the opening/drawing stage and confirm that both component fibres can "
                "survive the same carding, spinning, and finishing route.",
                "An intimate blend is not simply two independent yarn routes added together. Fibre length, "
                "fineness, and crimp differences affect drafting and migration; the blend ratio also affects "
                "dyeing and finishing compatibility.",
                source="Gohl & Vilensky, Textile Science; Long-staple/blend spinning practice",
                missing=["Component fibre lengths and blend ratio.", "Compatibility of dyeing/finishing routes."],
                review=True,
            )
        )

    if inputs.protein_declared:
        result.add(
            _trace(
                "YRN-031",
                "Protein-fibre route (declared, not verified)",
                "If the declaration is correct, evaluate a worsted or woollen route: scouring, carding, "
                "gilling, and combing for worsted; carding and condensed spinning for woollen.",
                "Wool and other protein fibres need scouring and different opening/carding assumptions from "
                "cotton. Worsted combing removes short fibres and noils; woollen routes retain them for bulk. "
                "The care label is a declaration, not a laboratory verification.",
                source="Gohl & Vilensky, Textile Science; wool worsted/woollen yarn engineering",
                missing=["Fibre diameter, staple length, and vegetable-matter content."],
                review=True,
            )
        )

    if inputs.thermoplastic_declared and not inputs.cellulosic_declared and not inputs.protein_declared:
        result.add(
            _trace(
                "YRN-032",
                "Synthetic route may be filament or staple",
                "Confirm whether the declared synthetic is a continuous filament or a cut staple. Filament "
                "yarn follows extrusion → drawing → texturing → winding; staple follows the short-staple route.",
                "The declaration 'polyester' or 'nylon' does not reveal the yarn architecture. Treating a "
                "filament as staple (or the reverse) would produce the wrong process chain.",
                source="Gohl & Vilensky, Textile Science; filament yarn technology",
                missing=["Filament vs staple yarn architecture.", "Texturing requirement (e.g. false-twist)."],
                review=True,
                category="constraint",
            )
        )

    if not inputs.composition_known:
        result.add(
            _trace(
                "YRN-040",
                "Fibre-dependent decisions withheld",
                "Do not fix the spinning system, combing, or opening line until fibre composition is known. "
                "A declared care label can narrow the options but must be recorded as declared, not verified.",
                "Fibre identity determines fibre length, crimp, trash, lubrication, and the feasible spinning "
                "range. This is precisely the information that ordinary RGB photography cannot provide, and "
                "the project deliberately does not guess it.",
                source="FabricSpec scope decision (fibre identification deferred); Gohl & Vilensky",
                missing=["Verified fibre composition."],
                review=True,
                category="constraint",
            )
        )

    result.missing_information = list(dict.fromkeys(missing))
    result.human_review_required = True
    result.summary = (
        "Reference short-staple yarn chain prepared (opening → carding → combing if justified → drawing → "
        "roving → spinning → winding). The chain is conditional: fibre composition, yarn count, twist, and "
        "spinning system are unresolved, so no process parameters are prescribed."
    )
    return result
