# Evaluation

## Scope

This is a **small demonstration evaluation**, not an industrial benchmark. It evaluates the visual
backbone on one task — fabric structure (woven vs knitted) — because that is the only task with
usable labelled images in the project dataset.

Not evaluated here:

- weave subtype (plain / twill / satin / dobby / jacquard) — Batavia/Sarga images are missing;
- surface finish — no labelled image set;
- stitch construction — no labelled seam image set;
- full-pipeline report quality — no expert rubric or manual reference specifications yet.

## Protocol

1. `evaluation/benchmark_manifest.json` fixes the sample: 6 woven + 6 knitted DTD texture close-ups,
   selected after visual review. Ambiguous printed/coated examples are excluded.
2. The script downloads and caches the images under `evaluation/cache/` (gitignored).
3. Every model receives the **same images**, the same structure-only system prompt, and the same
   `json_object` response request. Requests are sequential to avoid rate-limit collisions.
4. Predictions are normalised (`knit → knitted`, etc.). `unknown` is a valid prediction and counts as
   incorrect for accuracy but is reported separately.
5. Metrics: accuracy, per-class precision/recall/F1, macro F1, confusion matrix, mean latency,
   reported cost, and error count.
6. Results record the exact model ID and UTC timestamp.

## Run

```bash
# from the repository root
backend/.venv/bin/python scripts/evaluate_models.py \
  --models gemini-4-argon,claude-haiku-5-5 \
  --per-class 6
```

Options: `--per-class N`, `--sleep S`, `--retries N`.

Requires `FABRICSPEC_OPENCODE_API_KEY` in `.env` (or the process environment). The fixture provider is
refused.

## Outputs

- `evaluation/results/eval-<UTC>-<model>.json` — full predictions and metrics per model.
- `evaluation/results/summary-<UTC>.md` — combined table and confusion matrices.
- `evaluation/results/latest.md` — the most recent summary (stable link).

## Recorded run

14 December 2026, 6 woven + 6 knitted DTD texture close-ups:

| Model | Accuracy | Macro F1 | Mean latency | Cost (USD) | Errors |
|---|---:|---:|---:|---:|---:|
| `gemini-4-argon` | 0.917 | 0.916 | 6.2 s | $0.0789 | 0 |
| `claude-haiku-5-5` | 0.917 | 0.916 | 2.2 s | $0.0019 | 0 |

Both models misclassified the same metallic/coated woven texture. Full artifacts:
`evaluation/results/latest.md`.

An earlier BDFD9 run is kept separately as a **label audit**, not a model score; see
`evaluation/BDFD9_LABEL_AUDIT.md`.

## Ground-truth limitation

BDFD9 `fabric_type` is factory metadata, not an expert fabric-structure annotation collected for
FabricSpec. Some images are dominated by defects, markers, or unusual finishes. The sample is
balanced for evaluation, but the source dataset is imbalanced (978 knit / 110 woven). Accuracy from
this run must not be presented as industrial performance.

## Reproducibility notes

- The selected image list is committed; downloaded images are not (licence and repository size).
- The prompt is embedded in the script so the evaluation is stable even if the production prompt
  evolves. It intentionally tests only structure, not the full schema.
- Provider, model ID, date, and per-request cost are recorded.
