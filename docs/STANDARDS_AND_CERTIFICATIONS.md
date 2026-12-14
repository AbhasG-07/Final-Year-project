# Standards and certifications relevant to FabricSpec

This document separates **normative textile construction standards** (encoded in the rule
engine) from **test methods** and **factory/product certification schemes** (relevant to
production, but deliberately not encoded as machine-selection rules).

## 1. Normative standards encoded in the rule engine

| Standard | Title / scope | Where used |
|---|---|---|
| **ISO 4915:1991** | Textiles — Stitch types — Classification and terminology. Defines the 100/200/300/400/500/600 stitch classes and three-digit codes. | Stitch taxonomy and ISO references: 301, 401, 504, 514, 602, 605, 607. |
| **ISO 4916:1991** | Textiles — Seam types — Classification and terminology. Defines seam classes 1–8. | Seam-class guidance for superimposed, lapped, bound, flat, decorative, edge-neatening, attached-item, and single-ply edge seams. |
| **ASTM D6193-16(2020)** | Standard Practice for Stitches and Seams. Covers stitch/seam categories, formation, and seam-engineering considerations (strength, elasticity, durability, security, appearance, SPI, thread tension). | Corroborates seam selection logic and the instruction that SPI/thread/needle choices need a seam trial. |

Official ISO catalogue pages: <https://www.iso.org/standard/10932.html> (ISO 4915) and
<https://www.iso.org/standard/10934.html> (ISO 4916). ASTM D6193: <https://store.astm.org/d6193-16r20.html>
(DOI 10.1520/D6193-16R20).

The standards themselves are paywalled; the public summaries and secondary technical
references used for this audit are listed in `docs/RULE_VALIDATION.md`.

## 2. Test methods that a production specification should reference

These are not encoded because they require physical testing, not image inference.

| Standard | Purpose |
|---|---|
| ISO 13934-1 | Fabric tensile strength and elongation (strip method) |
| ISO 13935-2 | Seam tensile strength (grab method) |
| ISO 6330 / AATCC TM135 | Domestic washing/drying and dimensional change |
| ISO 105 series | Colour fastness (light, washing, rubbing, perspiration, etc.) |
| ISO 12947 series | Martindale abrasion resistance |
| ISO 13937 series | Tear resistance |
| AATCC 20 / 20A | Fibre identification (deliberately out of scope at runtime) |

The report flags seam strength, shrinkage, colour fastness, and abrasion as missing
verification rather than inventing values.

## 3. Certification and compliance schemes

These answer different questions from “which loom/stitch/finish?”. They are production
and market-access gates, not visual properties.

| Scheme | What it covers | Relevance to FabricSpec |
|---|---|---|
| **ISO 9001:2015** | Quality management system | Factory consistency; not a product label. |
| **ISO 14001:2015** | Environmental management system | Waste, water, energy, effluent. |
| **ISO 45001:2018** | Occupational health and safety management | Factory safety; not encoded. |
| **ISO 50001:2018** | Energy management | Loom/energy choices; not encoded. |
| **OEKO-TEX STANDARD 100** | Harmful-substance testing of finished articles | Product safety; a finishing/chemical constraint. |
| **GOTS** | Organic fibre content and processing criteria, including environmental and social criteria | Fibre/organic chain; fibre is out of scope. |
| **GRS / RCS** | Recycled content and chain of custody | Material sourcing; fibre is out of scope. |
| **ZDHC** | Zero Discharge of Hazardous Chemicals; MRSL and wastewater guidance | Dyeing/finishing chemical selection. |
| **bluesign** | Input-stream chemical and resource management | Finishing/chemical selection. |
| **WRAP** | Lawful, humane, ethical production | Factory compliance. |
| **SA8000** | Social accountability | Labour/social compliance. |

**Important:** FabricSpec does not claim that a recommended process is certified. A
factory must confirm the applicable scheme, licence, restricted-substance list, and
audit scope before production. The report’s release-control section says this explicitly.

## 4. How the rule engine uses standards

- ISO 4915/4916 codes are treated as **normative strings** in the stitch/seam rules.
- ASTM D6193 is used as corroboration for the seam-engineering logic (strength,
  elasticity, durability, security, appearance, SPI, thread tension).
- Machine-selection rules use **manufacturer specifications and textile engineering
  texts**, not certifications.
- Certification schemes are recorded as **out-of-scope production gates**; the app does
  not infer them from photographs.

## 5. References

1. ISO 4915:1991, *Textiles — Stitch types — Classification and terminology*.
2. ISO 4916:1991, *Textiles — Seam types — Classification and terminology*.
3. ASTM D6193-16(2020), *Standard Practice for Stitches and Seams*.
4. ASTM D6193 significance/use section (seam strength, elasticity, durability, security, appearance).
5. ISO 13934-1, ISO 13935-2, ISO 6330, ISO 105, ISO 12947, ISO 13937, AATCC 20/20A.
6. ISO 9001:2015, ISO 14001:2015, ISO 45001:2018, ISO 50001:2018.
7. OEKO-TEX, GOTS, Textile Exchange GRS/RCS, ZDHC, bluesign, WRAP, SA8000 scheme documentation.
8. Certification overview used for cross-checking: <https://www.accredifyglobal.com/industry/iso-certification-for-textile-industry>.
