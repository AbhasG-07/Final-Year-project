> **LABEL AUDIT ARTIFACT — not a model score.** The BDFD9 `fabric_type` labels were found unreliable for fabric structure; see `evaluation/BDFD9_LABEL_AUDIT.md`.

# FabricSpec hosted-model evaluation

- **Run (UTC):** 2026-12-14T17:08:01.998633+00:00
- **Task:** fabric structure (woven vs knitted)
- **Dataset:** Ishuuuuuuu/Fabric-spec-dataset — BDFD9 v3 (fabric_type metadata)
- **Split:** test
- **Samples:** 12 (6 woven / 6 knitted)
- **Status:** small demonstration evaluation; not an industrial benchmark.

| Model | Provider | n | Accuracy | Macro F1 | Woven P/R/F1 | Knitted P/R/F1 | Unknown preds | Mean latency | Cost (USD) | Errors |
|---|---|---:|---:|---:|---|---|---:|---:|---:|---:|
| `gemini-4-argon` | opencode-go | 12 | 0.250 | 0.214 | 0.00/0.00/0.00 | 0.38/0.50/0.43 | 1 | 7172 ms | 0.08224 | 0 |
| `claude-haiku-5-5` | opencode-go | 12 | 0.083 | 0.143 | 1.00/0.17/0.29 | 0.00/0.00/0.00 | 7 | 2804 ms | 0.00239 | 6 |

## Confusion matrices

### `gemini-4-argon`

| Truth \ Predicted | woven | knitted | unknown |
|---|---:|---:|---:|
| woven | 0 | 5 | 1 |
| knitted | 3 | 3 | 0 |

### `claude-haiku-5-5`

| Truth \ Predicted | woven | knitted | unknown |
|---|---:|---:|---:|
| woven | 1 | 4 | 1 |
| knitted | 0 | 0 | 6 |

## Notes and limits

- The prompt asks only for fabric structure (woven / knitted / unknown), not the full FabricSpec schema.
- Ground truth is BDFD9 factory metadata (`fabric_type`), not expert fabric-structure annotations collected for this project.
- BDFD9 images are defect-inspection photographs, often with holes, stains, or markers; they are harder and noisier than clean macro photographs.
- The source dataset is imbalanced (978 knit vs 110 woven); this run uses a balanced subset of the test split.
- Weave (plain/twill/satin), surface finish, and stitch classification are **not** evaluated here because the project dataset does not currently provide usable labelled images for them (Batavia/Sarga image files are missing from the Hugging Face repository).
- No claim of industrial accuracy is made. Re-run with a larger, expert-verified set before drawing conclusions.
