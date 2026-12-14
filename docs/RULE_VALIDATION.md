# Rule-engine cross-validation

**Date:** 15 December 2026  
**Engine version:** `1.0.0`  
**Scope:** loom/fabric formation, yarn preparation, finishing, garment construction  
**Verdict:** the deterministic mapping works and the checked hard constraints hold, **after six
corrections**. It remains decision support, not a released production specification.

---

## 1. Method

1. Read the normative stitch/seam standards and their public summaries.
2. Checked machine-selection claims against current manufacturer width/speed/patterning data.
3. Checked finishing constraints against textile-finishing texts and reference sources.
4. Checked stitch/seam mappings against ISO 4915, ISO 4916, and ASTM D6193 summaries.
5. Ran 12 representative input cases through all four modules (`scripts/audit_rule_engine.py`).
6. Fixed any rule that contradicted the sources; added regression tests.
7. Re-ran the audit and the test suite.

The standards themselves are paywalled. The audit used the official catalogue entries plus public
technical summaries and manufacturer documentation; this is stated so the evidence level is clear.

---

## 2. Sources used

### Normative

| Source | Use |
|---|---|
| **ISO 4915:1991**, *Textiles — Stitch types — Classification and terminology* | Stitch classes and codes 301, 401, 504, 514, 602, 605, 607. |
| **ISO 4916:1991**, *Textiles — Seam types — Classification and terminology* | Seam classes 1–8. |
| **ASTM D6193-16(2020)**, *Standard Practice for Stitches and Seams* | Seam engineering: strength, elasticity, durability, security, appearance, SPI, thread tension. |

Official pages: [ISO 4915](https://www.iso.org/standard/10932.html),
[ISO 4916](https://www.iso.org/standard/10934.html),
[ASTM D6193](https://store.astm.org/d6193-16r20.html) (DOI 10.1520/D6193-16R20).
Public technical summaries used for cross-checking: [in2eff stitch/seam guide](https://in2eff.com/article.php?slug=stitch-classes-iso-4915-and-seam-types&lang=en),
[ScanERP ISO 4915/4916 summary](https://scanerp.pro/stitch-types),
[GlobalSpec ISO 4916 scope](https://standards.globalspec.com/std/370922/iso-4916),
[ISO 4915 sample PDF](https://cdn.standards.iteh.ai/samples/10932/49dcbdca6036446bacaac82c74211176/ISO-4915-1991.pdf).

### Machine selection

| Source | Use |
|---|---|
| [Picanol air-jet/rapier data](https://www.picanol.be/en/news/picanol-celebrates-historic-milestone-production-400000th-weaving-machine-ieper) and brochures | Air-jet up to ~1,350 ppm, 190–400 cm; rapier >800 ppm, 190–400 cm. |
| [Lindauer Dornier P2](https://www.lindauerdornier.com/en/weaving-machines/rapier-weaving-machine-p2/) | Rapier up to ~600 ppm, 150–540 cm. |
| [Itema P7300HP](https://www.itemagroup.com/en/products/projectile/p7300hp/) | Projectile 220–655 cm, up to 1,570 m/min weft insertion, up to 6 colours. |
| [Toyota JAT910](https://textile-machinery.toyota-industries.com/en/catalog2022/catalog/jat910_e.pdf) / [Tsudakoma ZW8200](https://www.tsudakoma.co.jp/english/download/data/textile/zw8200/ZW8200_E.pdf) | Air-jet and water-jet envelopes; water-jet restricted to filament synthetics. |
| [Textile School shuttle/rapier/air-jet comparison](https://www.textileschool.com/10436/shuttle-loom-vs-shuttleless-loom-a-technical-comparison) | Independent synthesis of manufacturer widths/speeds, energy, selvedge, yarn suitability. |
| [Textile School dobby review](https://www.textileschool.com/10496/dobby-loom-technology-for-complex-patterns-design-operation-and-future-trends) | Stäubli rotary dobbies 16–24 lifting units (up to 30/56 technical); cam motions 8/10; jacquard boundary. |
| [Circular vs flat knitting](https://runtangtex.com/circular-vs-flat-knit-production-differences-bulk), [weft-knit structures](https://textileengineering.net/weft-knitted-structures-guide-jersey-rib-purl-interlock) | Circular = high-volume jersey/rib/interlock; flat V-bed = shaped panels/trims; purl needs specific machines. |

### Finishing, construction, and recent literature

| Source | Use |
|---|---|
| [Finishing (textiles)](https://en.wikipedia.org/wiki/Finishing_(textiles)) | Heat-setting for thermoplastics; mercerisation for cellulosics; different routes for natural vs synthetic. |
| [Mercerisation overview](https://sciencedirect.com/topics/engineering/mercerisation) | Cellulosic (cotton/hemp) treatment, alkali swelling, lustre/dye uptake. |
| [Heat-setting parameters](https://textilelearner.net/heat-setting-process-parameters) | Thermoplastic dimensional stability; blends need care. |
| [A&E SPI technical bulletin](https://www.amefird.com/wp-content/uploads/2010/01/Selecting-the-right-SPI-2-5-10.pdf), [SDF SPI guide](https://sdfltd.com/insights/stitch-quality-spi-explained) | SPI varies by garment/weight; ranges are starting points. |
| [Needle-size guides](https://sewingtrip.com/sewing-machine-needle-chart), [Thread & Feed](https://threadandfeed.com/blog/sewing-machine-needle-size-chart) | Ballpoint for knits, sharp/universal for wovens; size follows weight; trial required. |
| Wang et al., **Cost-Aware VLM Arbitration for Fabric Structure Recognition**, IEEE IEEM 2026 ([arXiv:2609.10065](https://ar5iv.labs.arxiv.org/html/2609.10065)) | Zero-shot 14-way VLM is weak on fine structure; taxonomy-constrained arbitration + human review is the defensible pattern. |
| Huang, Leonas & Quddus, **Deep Learning-Based Woven and Knit Fabric Classification**, *Circular Economy and Sustainability* 6:234 (2026), [DOI 10.1007/s43615-026-00914-2](https://doi.org/10.1007/s43615-026-00914-2) | DenseNet-121, 1,029 images, 94.2% test accuracy; structure classification is a real research task. |
| Abdelrazek et al., **FabricNet**, *International Design Journal* 15(6):107–115 (2025) | Multi-task weave classification + density estimation. |
| Jung et al., **StitchingNet**, *Journal of Computational Design and Engineering* 12(4):140–154 (2025) | 14,565 sewing-stitch images; stitch-defect detection, not stitch-type classification. |
| **GCWOT 2024** weave classification, [DOI 10.1109/GCWOT63882.2024.10805736](https://doi.org/10.1109/GCWOT63882.2024.10805736) | Plain/twill/satin CNN: 72% average, satin 50% — a reminder that satin is visually hard. |

Certification schemes are catalogued separately in
[`docs/STANDARDS_AND_CERTIFICATIONS.md`](STANDARDS_AND_CERTIFICATIONS.md); they are not encoded as
machine-selection rules.

---

## 3. Defects found and corrected

| # | Issue found | Evidence | Correction |
|---|---|---|---|
| 1 | **Knitted fabric width/volume triggered weaving-machine recommendations.** A wide knit could produce “projectile or wide-rapier loom” advice. | Knits are formed on circular or flat-bed knitting machines; projectile/air-jet are weaving machines. | Added knit-specific `LOOM-KW01/02` and `LOOM-KV01/02/03`; generic weaving width/volume rules now run only for woven structures. |
| 2 | **“Wide fabric” threshold was 220 cm**, so a 300 cm air-jet-suitable fabric was pushed toward projectile. | Picanol air-jets are offered 190–400 cm; Tsudakoma 150–390 cm; projectile 220–655 cm; rapier 150–540 cm. | Width bands are now `<150 / 150–400 / >400 cm`; `LOOM-W01` triggers only above 400 cm. |
| 3 | **Satin rule said “at least five harnesses”.** | Four-harness satin is a standard weave; 5- and 8-harness satins are common. | Reworded to “harness count matched to the satin repeat”; 4-, 5-, and 8-harness explicitly acknowledged. |
| 4 | **Embossing was merely “conditional” even when no thermoplastic/resin was confirmed.** | Durable embossing needs a settable polymer or resin; cellulosic fabric alone is not sufficient. | The embossing step is now `withheld` unless a thermoplastic is declared; recommendation says so. |
| 5 | **Unknown weave still emitted a volume-based rapier recommendation.** | If the weave is unresolved, shedding/weft-insertion selection is not defensible; the machine family should remain unselected. | When the module status is `insufficient_input`, width/volume rules are skipped and the module says so. |
| 6 | **Duplicate “Chemical finishing (conditional) (conditional)” label.** | Cosmetic/consistency defect in the process chain. | Step name is now “Chemical finishing”; applicability is shown separately. |

**Added, not a defect:** `LOOM-WJ` — a conditional water-jet candidate for declared hydrophobic
thermoplastic **filament** yarn. It is explicitly withheld from cotton/wool and requires confirmation
that the yarn is filament, not staple.

---

## 4. Rule-by-rule assessment

Legend: **validated** = normative/primary source; **qualified** = correct under stated conditions;
**heuristic** = engineering starting point requiring a trial; **policy** = project honesty/evidence
rule; **fixed** = corrected in this audit.

### Loom / fabric formation

| Rule(s) | Claim | Verdict | Basis |
|---|---|---|---|
| `LOOM-000` | No machine when structure is unknown | policy | Can't choose weaving vs knitting without structure. |
| `LOOM-010` | No shedding selection when weave is unknown | qualified | Weave determines shedding; width/volume no longer imply a machine. |
| `LOOM-020` | Jacquard for large/figurative repeats | validated | Jacquard lifts individual ends; required when repeat exceeds dobby capacity. |
| `LOOM-030` | Dobby for small geometric repeats | validated | 16–24 shafts typical (up to 30/56 technical); cam ~8–10. |
| `LOOM-040` | Plain weave on cam/tappet | validated | 1/1 interlacing needs simple shedding. |
| `LOOM-050` | Twill on cam or dobby | validated | 2/1, 2/2, 3/1 repeat on few shafts; dobby for larger designs. |
| `LOOM-060` | Satin on harness-matched dobby/jacquard | **fixed** | 4-, 5-, 8-harness satins exist; harness count must be confirmed. |
| `LOOM-KNIT-01` | Jersey/rib/interlock → circular (flat V-bed alternative) | validated | Circular for volume yardage; flat V-bed for panels/trims. |
| `LOOM-KNIT-02` | Purl → flat/special circular | qualified | Purl machines are less common; availability must be checked. |
| `LOOM-KNIT-03/04` | Unresolved knit → provisional circular | policy | Subtype determines gauge/needle configuration. |
| `LOOM-W01` | >400 cm → projectile/wide rapier | **fixed** | Air-jets commonly 190–400 cm; projectile 220–655; rapier 150–540. |
| `LOOM-W03` | <150 cm → rapier/shuttle/frame | qualified | Air-jets can weave ~140–150 cm, but narrow widths waste their envelope. |
| `LOOM-V01/02/03` | 1,000 / 10,000 m volume bands | heuristic | Useful economics heuristic, not a machine limit; explicitly labelled. |
| `LOOM-KW01/02`, `LOOM-KV01/02/03` | Knit width/volume → circular vs flat | **fixed/added** | No weaving-machine advice for knits; geometry is cylinder/needle-bed based. |
| `LOOM-WJ` | Water-jet for hydrophobic filament | qualified | Water-jet is for polyester/nylon filament; not cotton/wool; filament vs staple unconfirmed. |

### Yarn preparation

| Rule(s) | Claim | Verdict | Basis |
|---|---|---|---|
| `YRN-001..007` | Opening → carding → combing (conditional) → drawing → roving (conditional) → spinning (conditional) → winding | validated as a **reference** route | Short-staple model; combing depends on count/quality; rotor spinning bypasses roving. |
| `YRN-010` | Preserve paper sequence | validated | Matches the proposal and standard short-staple yarn engineering. |
| `YRN-020` | Knitting yarn needs elongation/cleanliness; don't reuse weaving twist | qualified | Knitting bends yarn into loops; exact values need a yarn spec/trial. |
| `YRN-030` | Blend route reconciliation | qualified | Component lengths/fineness and dyeing compatibility matter. |
| `YRN-031` | Wool worsted/woollen routes | qualified | Worsted = carding, gilling, combing; woollen = carding/condensed spinning. |
| `YRN-032` | Filament vs staple synthetic | validated | “Polyester” alone does not reveal yarn architecture. |
| `YRN-040` | Withhold fibre-dependent decisions | policy | Fibre identity is out of scope; no invented parameters. |

### Finishing

| Rule(s) | Claim | Verdict | Basis |
|---|---|---|---|
| `FIN-001` | Desizing only for woven/sized | validated | Warp sizing is a woven preparation; knits normally excluded. |
| `FIN-002` | Scouring is a base step | validated | Removes oils/waxes/pectins; chemistry is fibre-specific. |
| `FIN-003` | Bleaching conditional on shade/fibre | validated | Oxidant/alkali compatibility varies. |
| `FIN-004` | Mercerisation cellulosic-only; withheld if unknown | validated | Cotton/hemp/regenerated cellulose; damages wool/silk/many synthetics. |
| `FIN-005` | Heat-setting thermoplastic-only; withheld if unknown | validated | Polyester/nylon/etc.; no useful effect on cotton/wool/silk/viscose. |
| `FIN-006` | Dye class follows fibre | validated | Reactive/acid/disperse routes are not interchangeable. |
| `FIN-007` | Printed surface → printing route | validated | Print is not a woven motif. |
| `FIN-008` | Raising for brushed/napped | qualified | Fibre strength/elongation determines feasibility; pilot trial. |
| `FIN-009` | Calendering for pressed sheen | qualified | Durability depends on thermoplasticity/resin. |
| `FIN-010` | Embossing needs thermoplastic/resin; withheld otherwise | **fixed** | Durable relief requires a settable polymer. |
| `FIN-011` | Compaction/relaxation for knits | validated | Removes knitting stress; controls shrinkage/loop distortion. |
| `FIN-012` | Chemical finishing requirement-driven | qualified | No formulation without performance spec and compliance target. |
| `FIN-013` | Final inspection/testing | validated | Physical tests required. |

### Garment construction

| Rule(s) | Claim | Verdict | Basis |
|---|---|---|---|
| `CON-301` | Lockstitch = ISO 4915:301, Class 1 superimposed | validated | Two-thread lockstitch; low elongation; stable wovens/topstitching. |
| `CON-401` | Chainstitch = ISO 4915:401, Class 1/2 | validated | Needle + looper; waistbands, basting, denim. |
| `CON-504` | Overlock = ISO 4915:504/514, Class 6/1 | validated | 3-/4-thread overedge; edge neatening and knit seaming. |
| `CON-602` | Coverstitch = ISO 4915:602/605, Class 8/4 | validated | Covering chain; knit hems, flat finishes. |
| `CON-607` | Flatseam = ISO 4915:607, Class 4 | validated | Four-needle flatlock/covering chain; butted seam. |
| `CON-THREAD` | Polyester corespun default; knit requires extensible thread | qualified | Final choice depends on fibre, weight, fastness, seam performance. |
| `CON-NEEDLE` | Ballpoint for knits, sharp/universal for wovens; size by weight | qualified | Published charts; ranges vary; seam trial required. |
| `CON-SPI` | 12–16 / 10–12 / 8–10 SPI by weight and structure | heuristic | Sources vary (e.g. light wovens 12–16, denim 7–10); tech pack governs. |
| `CON-ALLOWANCE` | 1.0–1.5 cm main seams; 2.5–4.0 cm hems | heuristic | No single ISO allowance; tech pack governs. |
| `CON-ASM-*` | Conventional assembly sequences | qualified | Brand/factory operation bulletin can reorder. |
| `CON-000/001` | No stitch observed → provisional default | policy | Must be replaced by seam inspection. |

---

## 5. Representative audit cases

`backend/.venv/bin/python scripts/audit_rule_engine.py` currently produces:

| Case | Primary machine | Key behaviour |
|---|---|---|
| Woven plain, 160 cm, 5,000 m | Cam/tappet loom | `LOOM-040`, `LOOM-V02`; mercerisation/heat-setting withheld without fibre. |
| Woven twill, 300 cm, 50,000 m | Cam/tappet or dobby loom | `LOOM-050`, `LOOM-V03`; no false wide-fabric flag at 300 cm. |
| Woven satin | Dobby/jacquard (harness-matched) | `LOOM-060`; 4/5/8-harness acknowledged. |
| Woven jacquard | Electronic jacquard | `LOOM-020`; repeat/harness confirmation required. |
| Woven unknown weave | **None** | `LOOM-010` only; width/volume do not imply a machine. |
| Knitted jersey, 420 cm | Circular weft knitting | `LOOM-KNIT-01`, `LOOM-KW01`, `LOOM-KV03`; no projectile/air-jet. |
| Knitted purl | Flat/special circular purl | `LOOM-KNIT-02`; availability flagged. |
| Cellulosic finishing | — | Mercerisation conditional; heat-setting not applicable. |
| Thermoplastic finishing | — | Heat-setting conditional; water-jet candidate flagged; mercerisation not applicable. |
| Unknown fibre + embossed | — | Embossing **withheld**; mercerisation/heat-setting withheld. |
| Lockstitch construction | — | `CON-301` with ISO 4915:301 / ISO 4916 Class 1. |
| No seam image | — | `CON-000` + provisional default; human review. |

---

## 6. What this does **not** prove

1. **No textile-engineer sign-off yet.** The audit checks standards and manufacturer data; it is not
   a substitute for a practising textile engineer reviewing the rule set and sample outputs.
2. **No physical trials.** SPI, needle size, seam allowance, seam strength, shrinkage, and finishing
   parameters still require fabric-specific trials.
3. **No certified machine selection.** The engine recommends a machine *class*, never a model,
   reed width, gauge, or cost.
4. **No certification claim.** ISO 9001/14001/45001/50001, OEKO-TEX, GOTS, GRS, ZDHC, bluesign,
   WRAP, and SA8000 are production/compliance gates, not image properties. See
   `docs/STANDARDS_AND_CERTIFICATIONS.md`.
5. **No weave/finish/stitch accuracy claim.** The evaluation covers fabric structure only, on a
   small DTD texture set. The Batavia/Sarga weave data is missing and the BDFD9 labels were audited
   as unreliable.
6. **Process parameters remain withheld.** No temperature, concentration, pH, dwell time, draft,
   twist, or yarn count is emitted.

---

## 7. Reproduce

```bash
cd /home/abhas/fabricspec
backend/.venv/bin/python scripts/audit_rule_engine.py
cd backend
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/pytest
```

The audit is deterministic: the same inputs produce the same rule IDs and recommendations. The
regression tests include the six corrected behaviours above.

## 8. Bottom line

The rule engine **works as a deterministic decision-support mapping** and now agrees with the
checked ISO/ASTM stitch/seam classifications, standard fibre-chemistry constraints, and current
manufacturer width/speed/patterning envelopes. The remaining risk is not the mapping logic; it is
the absence of expert sign-off and physical trials, plus the limited visual evaluation. Those are
the next gates before calling it an industrial-grade specification system.
