# FabricSpec hosted-model evaluation

- **Run (UTC):** 2026-12-14T17:14:03.944655+00:00
- **Task:** fabric structure (woven vs knitted)
- **Dataset:** Ishuuuuuuu/Fabric-spec-dataset — DTD texture subset (knitted / woven classes)
- **Split:** dataset-provided texture classes; 6 per class selected after visual review
- **Samples:** 12 (6 woven / 6 knitted)
- **Status:** small demonstration evaluation; not an industrial benchmark.

| Model | Provider | n | Accuracy | Macro F1 | Woven P/R/F1 | Knitted P/R/F1 | Unknown preds | Mean latency | Cost (USD) | Errors |
|---|---|---:|---:|---:|---|---|---:|---:|---:|---:|
| `claude-haiku-5-5` | opencode-go | 12 | 0.917 | 0.916 | 1.00/0.83/0.91 | 0.86/1.00/0.92 | 0 | 2220 ms | 0.00188 | 0 |
| `gemini-4-argon` | opencode-go | 12 | 0.917 | 0.916 | 1.00/0.83/0.91 | 0.86/1.00/0.92 | 0 | 6197 ms | 0.07887 | 0 |

## Confusion matrices

### `claude-haiku-5-5`

| Truth \ Predicted | woven | knitted | unknown |
|---|---:|---:|---:|
| woven | 5 | 1 | 0 |
| knitted | 0 | 6 | 0 |

### `gemini-4-argon`

| Truth \ Predicted | woven | knitted | unknown |
|---|---:|---:|---:|
| woven | 5 | 1 | 0 |
| knitted | 0 | 6 | 0 |

## Notes and limits

- The prompt asks only for fabric structure (woven / knitted / unknown), not the full FabricSpec schema.
- Ground truth is the DTD `knitted` / `woven` texture class. Each selected image was visually checked for interlacement vs loop structure; ambiguous printed/coated examples were excluded. This was a project-author review, not a certified textile-expert annotation.
- The images are texture close-ups, not garments. They test fabric-structure perception, not garment context or construction.
- Weave (plain/twill/satin), surface finish, and stitch classification are **not** evaluated here because the project dataset does not currently provide usable labelled images for them (Batavia/Sarga image files are missing from the Hugging Face repository).
- The sample is tiny. No claim of industrial accuracy is made; re-run with a larger, expert-verified set before drawing conclusions.
