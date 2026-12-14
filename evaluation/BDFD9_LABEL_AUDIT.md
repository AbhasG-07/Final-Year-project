# BDFD9 label audit — why its `fabric_type` is not used as ground truth

Date: 14 December 2026.

## What happened

The first evaluation attempt used the BDFD9 `fabric_type` metadata (`knit` / `woven`) from the
Hugging Face dataset as structure ground truth. It produced implausible results:

| Model | Accuracy | Woven recall | Knitted recall | Errors |
|---|---:|---:|---:|---:|
| `gemini-4-argon` | 0.250 | 0.00 | 0.50 | 0 |
| `claude-haiku-5-5` | 0.083 | 0.17 | 0.00 | 6 |

Artifacts: `bdfd9-label-audit-gemini.json`, `bdfd9-label-audit-claude.json`,
`bdfd9-label-audit-summary.md`.

## Visual inspection

The selected `woven` test images were inspected directly. Example: `BDFD9_0986.jpg`, labelled
`woven` in `dataset_metadata.csv`, is a **fine-gauge knitted jersey** with clear interlocking loops,
needle lines, and a hole exposing loop fragments. It is not a woven fabric.

Other selected "woven" images (`BDFD9_0998`, `BDFD9_1007`, `BDFD9_1030`, `BDFD9_1031`) show the
same fine-knit structure. The model's predictions of `knitted` for those images are visually
consistent with the pixels, not evidence of a model failure.

Possible explanations include a metadata column that does not mean what its name suggests, factory
coding differences, or label errors. Regardless of the cause, the column cannot be used as structure
ground truth without independent verification.

## Consequence

- The BDFD9 result is retained as a **label-audit artifact**, not as a model-performance claim.
- The current benchmark (`evaluation/benchmark_manifest.json`) uses a small DTD texture subset whose
  labels were visually checked for interlacement vs loop structure, with ambiguous examples excluded.
- The DTD set is texture imagery, not garments. It is still a demonstration set, not an industrial
  benchmark.
- A larger, expert-annotated garment set is required before reporting meaningful accuracy.

## Additional finding

The `claude-haiku-5-5` run returned HTTP 400 for the six raw WebP images in the BDFD9 sample. The
production pipeline normalises every upload to JPEG before inference, so this does not affect
FabricSpec itself; the evaluation harness now normalises images too. It is recorded here so the
error is not mistaken for a classification failure.
