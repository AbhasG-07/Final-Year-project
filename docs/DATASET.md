# Dataset inspection — `Ishuuuuuuu/Fabric-spec-dataset`

Dataset: <https://huggingface.co/datasets/Ishuuuuuuu/Fabric-spec-dataset>

Inspected 14 December 2026. The repository is public and not gated.

## What is actually in the repository

| Source | Images | Labels | Notes |
|---|---:|---|---|
| BDFD9 v3 | 1,088 | 9 fabric-defect classes; `fabric_type` = knit / woven | Factory inspection photographs from Bangladesh. Metadata CSV gives split, group, device, dimensions, defect classes, and fabric type. |
| DTD subset | 240 | Perceptual texture classes including `knitted`, `woven` | Texture close-ups, not garment photographs. Useful as texture references, not as garment structure ground truth. |
| Batavia / Sarga | 4,303 manifest rows | `plain_weave` / `twill_weave` | **Image files are missing from the repository** — every `raw/batavia_sarga/...` path resolves to HTTP 404. |

`manifests/unified_manifest.jsonl` has 5,631 rows with fields:

`image_path`, `dataset_source`, `sample_id`, `original_label`, `mapped_label`,
`classification_task`, `annotation_notes`, `split`.

Label distribution in the manifest:

| Mapped label | Rows |
|---|---:|
| `plain_weave` | 2,755 |
| `twill_weave` | 1,548 |
| `knitted` | 1,098 |
| `woven` | 230 |

## Integrity issue

The manifest advertises 4,303 Batavia/Sarga plain/twill close-ups, but only `raw/bdfd9/` and
`raw/dtd/` are present in the repository's file listing. Every sampled Batavia/Sarga path returns
404. This blocks the only usable weave-class (plain/twill) ground truth in the dataset. It is recorded
as a dataset-integrity issue, not silently worked around.

Consequences for this implementation:

- Weave classification is implemented and demonstrated, but **not quantitatively evaluated**.
- The evaluation harness covers fabric structure only (woven vs knitted), where usable labelled
  texture images exist (DTD subset after the BDFD9 label audit).
- Surface finish and stitch classification are also not benchmarked; no labelled examples are present.

## BDFD9 details

- 1,088 images, 1,388 annotated defect instances, 9 defect classes.
- Splits: train 726, valid 220, test 142.
- `fabric_type`: knit 978, woven 110 (imbalanced).
- Test split: 127 knit, 15 woven.
- `fabric_detail`: `knit` (716), `single jersey, lycra` (262), `woven` (110).
- Licence: CC BY 4.0.
- Images are defect-inspection photographs; holes, stains, line marks, and markers are common. This
  makes them harder and noisier than clean macro photographs.

### Label reliability finding

A visual audit on 14 December 2026 found the BDFD9 `fabric_type` column unreliable for fabric
structure. Example: `BDFD9_0986.jpg` is labelled `woven` but is a fine-gauge knitted jersey with
clear interlocking loops. Several other selected "woven" test images showed the same discrepancy.

Therefore BDFD9 is **not** used as structure ground truth. The evaluation manifest now uses a
12-image DTD texture subset (6 woven + 6 knitted), visually checked with ambiguous printed/coated
examples excluded. The original BDFD9 run is retained only as a label-audit artifact. See
`evaluation/BDFD9_LABEL_AUDIT.md`.

This is itself a useful dataset finding: factory production metadata should not be assumed to be a
research-grade ground truth without verification.

## How FabricSpec uses the dataset

| Use | Status |
|---|---|
| Reference vocabulary for structure / weave labels | Yes |
| Small evaluation of hosted models on structure | Yes (`evaluation/`) |
| Training or fine-tuning | **No** — not part of this deliverable |
| Surface-finish / stitch reference retrieval | Not implemented; no suitable labelled images |
| Future fine-tuning preparation | Manifest and licence are preserved; no training code |

No dataset image is presented as a FabricSpec ground-truth label unless the label source is recorded.
The bundled denim demonstration sample is separate (Wikimedia Commons, see
`backend/data/samples/ATTRIBUTION.md`).

## Attribution

- BDFD9 v3: CC BY 4.0 (see the dataset README for authors and factory provenance).
- DTD: Describable Textures Dataset; check the original DTD terms before redistribution.
- Batavia/Sarga: manifest entries only; images unavailable at inspection time.
