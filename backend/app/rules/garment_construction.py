"""Module 4 — stitch and garment construction specification.

Stitch observations come from seam-detail images. Where no stitch was
observed, the module returns conditional defaults and a review flag rather
than pretending the seam was inspected. Thread and needle recommendations are
deliberately conditional: fibre composition and exact fabric weight are
required before a production specification can be released.
"""

from __future__ import annotations

from .base import ModuleResult, ProcessStep, RuleInputs, RuleTrace

MODULE_ID = "garment_construction"
MODULE_NAME = "Stitch and garment construction"
VERSION = "1.0.0"

STITCH_DETAILS: dict[str, dict[str, object]] = {
    "lockstitch": {
        "iso": "ISO 4915:301",
        "seam": "ISO 4916 Class 1 (superimposed)",
        "applications": ["side seams", "shoulder seams", "armhole seams", "topstitching", "buttonholes"],
        "rationale": (
            "A two-thread lockstitch interlaces needle and bobbin threads inside the plies. It is strong "
            "and symmetric but has limited elongation, so it suits stable wovens and low-stretch seams."
        ),
        "caution": "Avoid as the sole seam on high-stretch knits; it can crack under extension.",
    },
    "overlock": {
        "iso": "ISO 4915:504 / 514",
        "seam": "ISO 4916 Class 6 (edge neatening) and Class 1 on knits",
        "applications": ["side seams on knits", "edge neatening", "armhole seams", "seam allowance finishing"],
        "rationale": (
            "Loopers wrap the raw edge while joining or neatening it. 504 is a three-thread overedge; 514 "
            "is a four-thread overedge with greater strength and coverage."
        ),
        "caution": "Confirm seam allowance width and needle/looper threading; overlock seams are not easily altered.",
    },
    "coverstitch": {
        "iso": "ISO 4915:602 / 605",
        "seam": "ISO 4916 Class 8 (single-ply edge finish) or Class 4",
        "applications": ["knit hems", "sleeve hems", "binding", "elastic attachment"],
        "rationale": (
            "Covering threads on both faces produce a flat, stretchy finish. 602 is a two-needle coverstitch; "
            "605 is a three-needle, wider coverstitch."
        ),
        "caution": "Requires a cylinder-bed or flat-bed coverstitch machine; confirm fold width and needle spacing.",
    },
    "chainstitch": {
        "iso": "ISO 4915:401",
        "seam": "ISO 4916 Class 1 or 2",
        "applications": ["waistbands", "basting", "low-stress seams", "decorative topstitching"],
        "rationale": (
            "A needle thread forms a chain with a looper. It is supple and extensible but can unravel from "
            "one end if the chain is not secured."
        ),
        "caution": "Secure chain ends; confirm that the seam will not run during wear or washing.",
    },
    "flatseam": {
        "iso": "ISO 4915:607 (covering chain)",
        "seam": "ISO 4916 Class 4 (flat)",
        "applications": ["activewear side seams", "lingerie", "swimwear", "performance knits"],
        "rationale": (
            "Edges are butted and joined with a covering stitch, producing a flat, high-stretch seam with "
            "no bulky seam allowance."
        ),
        "caution": "Requires precise edge trimming and a flatlock machine; confirm stretch and recovery targets.",
    },
}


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
    category: str = "construction",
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


ASSEMBLY: dict[str, list[str]] = {
    "shirt": [
        "Front placket / pocket preparation",
        "Yoke assembly",
        "Collar attachment",
        "Sleeve setting",
        "Side seams",
        "Cuff attachment",
        "Hem",
        "Buttonholes and buttons",
    ],
    "trousers": [
        "Fly / zip preparation",
        "Front pockets",
        "Back pockets",
        "Side seams",
        "Inseam",
        "Waistband",
        "Belt loops",
        "Hem",
    ],
    "dress": [
        "Darts / bodice preparation",
        "Shoulder seams",
        "Neckline facing",
        "Sleeve / armhole setting",
        "Side seams",
        "Waist seam (if any)",
        "Zip / closure",
        "Hem",
    ],
    "outerwear": [
        "Shell pockets / yokes",
        "Lining preparation",
        "Collar attachment",
        "Sleeve setting",
        "Side seams",
        "Lining attachment",
        "Closures",
        "Hem",
    ],
    "knitwear": [
        "Shoulder seams",
        "Neckband / collar",
        "Sleeve setting or linking",
        "Side seams",
        "Cuffs and hem bands",
        "Trims and labels",
    ],
}


def evaluate(inputs: RuleInputs) -> ModuleResult:
    result = ModuleResult(
        module_id=MODULE_ID,
        module_name=MODULE_NAME,
        version=VERSION,
        status="conditional",
        summary="",
        notes=[
            "Seam classes refer to ISO 4916 and stitch codes to ISO 4915. The engine does not invent "
            "sub-type codes or machine model numbers.",
            "Thread ticket, needle size, and stitch density must be confirmed by a seam trial on the actual fabric.",
        ],
    )
    missing = [
        "Confirmed fibre composition for thread and needle compatibility.",
        "Exact fabric weight and finish for stitch density and needle size.",
        "Seam allowance and seam-type requirements from the tech pack.",
        "Thread ticket/tex and colour-fastness requirements.",
        "Seam performance standard (strength, stretch, pilling).",
    ]

    # Stitch observations.
    if inputs.stitches:
        for stitch in inputs.stitches:
            details = STITCH_DETAILS.get(stitch)
            if not details:
                continue
            rule_id = {
                "lockstitch": "CON-301",
                "overlock": "CON-504",
                "coverstitch": "CON-602",
                "chainstitch": "CON-401",
                "flatseam": "CON-607",
            }[stitch]
            result.add(
                _trace(
                    rule_id,
                    f"{stitch.title()} observed ({details['iso']})",
                    f"Use {details['iso']} stitching with {details['seam']} seams for "
                    f"{', '.join(str(x) for x in details['applications'])}. {details['caution']}",
                    str(details["rationale"]),
                    source="ISO 4915:1991; ISO 4916:1991; Carr & Latham, The Technology of Clothing Manufacture",
                    review=True,
                )
            )
    else:
        result.add(
            _trace(
                "CON-000",
                "Stitch construction not observed",
                "No stitch is specified from the photographs. Supply inside-out seam-detail images before "
                "freezing the construction specification; provisional defaults are listed only as a starting point.",
                "A garment overview cannot resolve stitch formation. Lockstitch, overlock, coverstitch, "
                "chainstitch, and flatseam produce visibly different thread paths and edge treatments.",
                source="ISO 4915:1991; FabricSpec evidence policy",
                missing=["Seam-detail images (inside and outside) for each major seam."],
                review=True,
                category="evidence",
            )
        )
        default_stitch = "overlock" if inputs.is_knitted else "lockstitch"
        details = STITCH_DETAILS[default_stitch]
        result.add(
            _trace(
                "CON-001",
                f"Provisional {default_stitch} default",
                f"Provisional starting point: {details['iso']} / {details['seam']}. Replace this with the "
                "observed stitch after seam inspection.",
                "For cut-and-sew garments, a lockstitch is a common default on stable wovens and an overlock "
                "on knits. This is a provisional default, not an observation.",
                source="Carr & Latham, The Technology of Clothing Manufacture",
                review=True,
            )
        )

    # Thread selection.
    if inputs.is_knitted:
        thread_rec = (
            "Specify an extensible sewing thread (for example a polyester corespun or suitable textured "
            "thread) and confirm seam stretch and recovery in a trial. Do not use a high-twist, low-elongation "
            "thread without testing."
        )
        thread_reason = (
            "Knitted seams must extend with the fabric. A stiff thread can cause seam cracking or puckering "
            "even when the stitch type is correct."
        )
    else:
        thread_rec = (
            "A polyester corespun thread is the usual general-purpose industrial default; confirm ticket/tex, "
            "colour fastness, and compatibility with the confirmed fibre before ordering."
        )
        thread_reason = (
            "Corespun thread combines strength with heat resistance, but the final choice depends on fibre, "
            "fabric weight, and seam performance requirements."
        )
    if not inputs.composition_known:
        thread_rec += " Fibre composition is unconfirmed, so this remains conditional."
    result.add(
        _trace(
            "CON-THREAD",
            "Thread selection is conditional on fibre and seam performance",
            thread_rec,
            thread_reason,
            source="Carr & Latham (1994); Glock & Kunz, Apparel Manufacturing",
            missing=["Confirmed fibre composition.", "Thread ticket/tex and colour-fastness standard."],
            review=True,
        )
    )

    # Needle selection.
    if inputs.is_knitted:
        needle = "ballpoint or stretch needle"
        needle_reason = (
            "A ballpoint tip separates knit loops instead of cutting them; a sharp needle can create holes "
            "and ladders in fine knits."
        )
    else:
        needle = "sharp or universal needle"
        needle_reason = (
            "A sharp/universal needle penetrates stable woven yarns cleanly. Needle size must follow fabric "
            "weight and finish."
        )
    size_hint = {
        "lightweight": "approximately 70/10 to 80/12 (indicative starting range)",
        "medium_weight": "approximately 80/12 to 90/14 (indicative starting range)",
        "heavyweight": "approximately 90/14 to 110/18 (indicative starting range)",
    }.get(inputs.weight_class, "size withheld until fabric weight is confirmed")
    result.add(
        _trace(
            "CON-NEEDLE",
            "Needle type and size require a seam trial",
            f"Use a {needle}; size {size_hint}. Confirm with a seam trial on the actual fabric and seam.",
            needle_reason,
            source="Carr & Latham (1994); Glock & Kunz (2005), needle selection",
            missing=["Exact fabric weight/finish.", "Seam trial result."],
            review=True,
        )
    )

    # Stitch density.
    spi = {
        ("woven", "lightweight"): "12–16 stitches/inch",
        ("woven", "medium_weight"): "10–12 stitches/inch",
        ("woven", "heavyweight"): "8–10 stitches/inch",
        ("knitted", "lightweight"): "10–12 stitches/inch",
        ("knitted", "medium_weight"): "8–12 stitches/inch",
        ("knitted", "heavyweight"): "8–10 stitches/inch",
    }.get(
        ("knitted" if inputs.is_knitted else "woven", inputs.weight_class),
        "to be established by seam trial",
    )
    result.add(
        _trace(
            "CON-SPI",
            "Stitch density starting point",
            f"Start the seam trial at {spi}; adjust for seam strength, pucker, and extensibility. "
            "This is a starting range, not a released specification.",
            "Stitch density affects strength, pucker, and elongation. The published ranges are industry "
            "starting points; the correct value depends on yarn, fabric weight, thread, and seam type.",
            source="Carr & Latham (1994); Glock & Kunz (2005); industry starting ranges",
            missing=["Seam trial and seam performance standard."],
            review=True,
        )
    )

    # Seam allowance.
    result.add(
        _trace(
            "CON-ALLOWANCE",
            "Seam allowance requires the tech pack",
            "Use the tech-pack allowance. A common starting range is 1.0–1.5 cm for main seams and "
            "2.5–4.0 cm for hems; confirm before cutting.",
            "Seam allowance is a design and construction decision, not a property of the photograph. "
            "It must account for seam type, fabric fraying, finishing, and the garment's fit allowance.",
            source="Glock & Kunz (2005); Carr & Latham (1994)",
            missing=["Tech-pack seam allowance.", "Fabric fraying behaviour."],
            review=True,
        )
    )

    # Assembly sequence.
    category = (inputs.garment_category or "").strip().lower()
    sequence = ASSEMBLY.get(category)
    if not sequence:
        sequence = ASSEMBLY["shirt"] if not inputs.is_knitted else ASSEMBLY["knitwear"]
        result.add(
            _trace(
                "CON-ASM-000",
                "Assembly sequence is provisional",
                "The garment category was not supplied. The sequence below is a generic cut-and-sew "
                "starting point; replace it with the tech-pack operation bulletin.",
                "Assembly order depends on garment category, machinery layout, and sub-assembly strategy. "
                "Without a category, only a generic sequence is defensible.",
                source="Glock & Kunz (2005); Carr & Latham (1994)",
                missing=["Garment category and tech-pack operation sequence."],
                review=True,
            )
        )
    for index, step_name in enumerate(sequence, start=1):
        result.process_chain.append(
            ProcessStep(
                order=index,
                key=f"assembly_{index}",
                name=step_name,
                applicability="conditional",
                condition="Confirm against the tech-pack operation bulletin.",
                rationale="Conventional assembly order; the factory may sub-assemble differently.",
                rule_id=f"CON-ASM-{index:02d}",
            )
        )

    if inputs.construction_observations:
        result.add(
            _trace(
                "CON-OBS",
                "Model-reported construction observations",
                "Treat these observations as prompts for human inspection: "
                + "; ".join(inputs.construction_observations[:6]),
                "The multimodal model reported visible construction details. They are not a substitute for "
                "an inside-out seam inspection.",
                source="FabricSpec Stage 1 output (visual inference)",
                review=True,
                category="evidence",
            )
        )

    if inputs.garment_category:
        missing = [m for m in missing if not m.startswith("Garment category")]
    result.missing_information = list(dict.fromkeys(missing))
    result.human_review_required = True
    result.summary = (
        f"{'Observed' if inputs.stitches else 'No observed'} stitch construction; provisional seam and "
        "assembly recommendations prepared. Thread, needle, stitch density, and seam allowance remain "
        "conditional on fibre, fabric weight, and the tech pack."
    )
    return result
