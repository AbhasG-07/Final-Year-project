# FabricSpec — Architecture

> FabricSpec: A Multimodal Pipeline for Automated Textile Manufacturing Specification from Garment Images.

This document describes the implemented architecture. The original research proposal proposed a
fine-tuned VLM (LoRA on LLaVA / Qwen-VL / InternVL) for Stage 1. For the demonstration deadline the
implementation substitutes a **hosted multimodal foundation model** performing zero-shot,
in-context textile classification. The three-stage architecture, rule-engine authority, report
structure, and honesty constraints are preserved. No fine-tuning is implemented or claimed.

## 1. Design principles

1. **The rule engine is the engineering authority.** A language model may observe and describe, but
   it may not invent machine models, process parameters, or override rule output.
2. **Unknown is a first-class answer.** Every classification allows `unknown`; the validator enforces
   it when evidence is missing.
3. **Status is explicit.** `observed`, `measured`, `inferred`, and `unknown` are distinct values.
   A visual weight estimate is never represented as a GSM measurement.
4. **Confidence is ordinal.** Bands are `low | medium | high`, never calibrated probabilities.
5. **Every recommendation is traceable.** Rules carry a stable ID, inputs, rationale, assumptions,
   missing information, and a technical source.
6. **Credentials stay server-side.** The frontend never receives API keys.
7. **Fixtures are labelled.** Demonstration fixtures require explicit environment flags and are
   marked `is_fixture` through the API, database, report, and UI.
8. **Fibre identification is out of scope.** No NIR, polarised imaging, microscopy, fibre
   morphology, blend ratio, or fibre guessing from RGB.

## 2. System overview

```
              ┌─────────────────────────────────────────────────────────────┐
              │ React + TypeScript + Tailwind frontend                      │
              │ upload · progress · classification · recommendations ·      │
              │ report · history · system                                   │
              └──────────────────────────────┬──────────────────────────────┘
                                             │ /api (JSON + multipart)
              ┌──────────────────────────────▼──────────────────────────────┐
              │ FastAPI backend                                              │
              │                                                              │
  images ───► │  image_service ──► validation_service ──► classification    │
  metadata    │       │                    ▲                    service      │
              │       ▼                    │                       │         │
              │  uploads/{id}/      Pydantic schema        Provider protocol │
              │       │                                         │         │
              │       │                          ┌──────────────┴──────┐  │
              │       │                          │ OpenCode Go adapter │  │
              │       │                          │ OpenAI-compatible   │  │
              │       │                          │ Fixture (explicit)  │  │
              │       │                          └─────────────────────┘  │
              │       ▼                                                     │
              │  rule_registry (v1.0.0, deterministic)                      │
              │    ├─ loom_selection      LOOM-*                            │
              │    ├─ yarn_preparation    YRN-*                             │
              │    ├─ finishing           FIN-*                             │
              │    └─ garment_construction CON-*                            │
              │       │                                                     │
              │       ▼                                                     │
              │  report_service (fixed 15-section template)                 │
              │    ├─ Jinja2 HTML                                           │
              │    ├─ WeasyPrint PDF                                        │
              │    └─ structured JSON                                       │
              │       │                                                     │
              │       ▼                                                     │
              │  SQLite (analyses, images) + local file storage             │
              └─────────────────────────────────────────────────────────────┘
```

## 3. Stage 1 — Visual classification

### 3.1 Input protocol

Images are grouped into three categories, matching the paper's capture protocol (the fourth
fiber-scale category is deliberately not implemented):

| Category | Purpose | Notes |
|---|---|---|
| `full_garment` | Silhouette, drape, print placement, garment category | Never accepted as evidence for fine weave or stitch. |
| `macro_fabric` | Structure, weave/knit, weight class, surface finish | Primary evidence for Stage 1. |
| `seam_detail` | Stitch type, seam class, edge neatening | Only source of stitch labels. |

Optional metadata: garment category, intended use, measured garment weight, measured fabric GSM,
fabric width, production volume, care-label text, declared material, notes. Every field is optional;
missing fields are recorded and propagated to the report. Per-image source URL and attribution are
preserved.

Uploads are validated (JPEG/PNG/WebP, ≤15 MB, ≤40 MP), EXIF-transposed, flattened, resized to a
1600 px longest edge, re-encoded as progressive JPEG, stripped of metadata, and thumbnailed. SHA-256
hashes are stored.

### 3.2 Prompt

`backend/app/services/prompts.py` (`PROMPT_VERSION = 1.0.0`) contains a textile-specific system
prompt that defines:

- the exact taxonomies for structure, weave, knit, weight, surface finish, and stitch;
- visual evidence standards for woven vs knitted, plain/twill/satin/dobby/jacquard, knit subtypes,
  finish types, and ISO 4915 stitch classes;
- explicit warnings against confusing surface prints with weave, or finish with fibre;
- honesty rules: no fibre identification, no invented EPI/PPI/GSM/yarn count, unknown allowed;
- image-type rules: no weave/knit without macro images; no stitch without seam images;
- the JSON output shape and evidence citation convention (1-based image indices).

Every image is labelled in the user prompt with its index, category, dimensions, and filename.

### 3.3 Provider abstraction

`backend/app/services/providers/` defines `VisionProvider` with two operations:

- `complete_json(VisionRequest) -> VisionResponse` — multimodal classification;
- `complete_text(...) -> VisionResponse` — prose only (report executive-summary polish).

Adapters:

| Adapter | `FABRICSPEC_PROVIDER` | Transport | Notes |
|---|---|---|---|
| OpenCode Go | `opencode-go` | `{base}/openai/v1/chat/completions` | Sends `Authorization`, a truthful `User-Agent`, and `x-opencode-session: fabricspec-{analysis_id}`. |
| OpenAI-compatible | `openai-compatible` | `{base}/chat/completions` | Any vision-capable OpenAI-compatible endpoint. |
| Fixture | `fixture` | none | Requires `FABRICSPEC_ALLOW_FIXTURE_MODE=true`; every analysis is marked `is_fixture`. |

Images are sent as `data:image/jpeg;base64,...` image parts. `response_format={"type":"json_object"}`
is requested. The OpenCode Go endpoint is documented for coding-agent traffic and requires the
session header; using it from a textile application works technically but is a terms-of-service
consideration. The production recommendation is OpenCode Console (pay-as-you-go) or another
vision provider, selectable by environment without frontend changes.

### 3.4 Validation (`validation_service.py`)

The model's JSON is never trusted directly. The validator:

- normalises aliases and invalid values to `unknown`;
- maps confidence to ordinal bands; maps numeric confidence to bands if returned;
- maps evidence image indices to stored image IDs and kinds;
- forces weave/knit to `unknown` with low confidence and review when no macro image exists;
- returns no stitches when no seam image exists;
- resolves structure/weave contradictions conservatively and flags them;
- makes measured GSM authoritative: derives the weight band, sets status `measured`, confidence
  `high`, and notes any conflict with the visual impression;
- caps visual weight confidence at `medium`, marks it `inferred`, and requires measured GSM;
- forces `unknown` to low confidence and review;
- aggregates `overall_limitations` and `review_flags`;
- records provenance (provider, model, prompt/schema versions, latency, retries, usage, fixture).

Malformed JSON and retryable provider errors are retried up to `FABRICSPEC_MAX_RETRIES` times with a
corrective instruction. Non-retryable errors (401/402/403/404) fail fast and are persisted.

### 3.5 Versioned output schema

`backend/app/models/schemas.py` (schema `1.0.0`) defines `ClassificationResult`:

- `structure`, `weave`, `knit`, `weight`: `PropertyAssessment` (property, value, status,
  confidence_band, evidence[], rationale, missing_information[], human_review_required);
- `surface_finishes[]`: `PropertyAssessment`;
- `stitches[]`: `StitchAssessment` (adds `stitch_class`, ISO reference, locations);
- `construction_observations[]`, `image_quality`, `overall_limitations[]`, `review_flags[]`,
  `measured_gsm`, `model_summary`, `provenance`.

## 4. Stage 2 — Deterministic rule engine

`backend/app/rules/` (engine `1.0.0`, 63 declared rule IDs) is pure Python with no model calls.

Inputs (`RuleInputs`) are extracted from the validated classification and optional metadata. Fibre
declarations are parsed conservatively into presence flags (`cellulosic_declared`,
`protein_declared`, `thermoplastic_declared`, `elastane_declared`, `blend_declared`) and are always
labelled as declared, not verified.

Every rule trace contains: `rule_id`, `title`, `recommendation`, `rationale`, `inputs_used`,
`assumptions`, `missing_information`, `human_confirmation_required`, `source`, `category`.

| Module | Rules | Logic |
|---|---|---|
| `loom_selection` | `LOOM-*` | Machine **class** from structure + weave/knit subtype, width band, volume band. Jacquard for large repeats, dobby for small geometric repeats, cam/tappet for plain/twill, multi-harness for satin (4/5/8-harness), circular weft knitting for jersey/rib/interlock, specialist route for purl, and a conditional water-jet note for hydrophobic filament. Never an exact vendor model. Missing structure → no machine; width/volume are not allowed to imply a machine when the structure is unresolved. |
| `yarn_preparation` | `YRN-*` | Paper's reference chain opening → carding → combing (conditional) → drawing → roving (conditional) → spinning (conditional) → winding. Combing/spinning route depend on fibre, count, and yarn architecture. No draft/speed/twist parameters. |
| `finishing` | `FIN-*` | Desizing only for woven; scouring; bleaching conditional; mercerisation cellulosic-only, withheld without composition; heat-setting thermoplastic-only, withheld without composition; dyeing conditional on fibre chemistry; printing only for observed print; raising/calendering/embossing mapped to observed finishes; compaction for knits; chemical finishing requirement-driven; inspection. No recipes. |
| `garment_construction` | `CON-*` | ISO 4915 stitch mapping (301, 401, 504/514, 602/605, 607) to ISO 4916 seam classes, thread/needle logic (ballpoint for knits, sharp/universal for wovens, indicative size ranges), SPI starting ranges, seam-allowance starting range, category-specific assembly sequence, provisional defaults when no stitch was observed. |

Determinism: identical inputs produce identical module outputs (only `generated_at` changes).
`overall_missing_information`, `assumptions`, and `review_flags` are aggregated and returned.

Numeric envelopes (volume `<1,000 / 1,000–10,000 / >10,000 m`; width `<150 / 150–400 / >400 cm`;
needle and SPI ranges) are explicitly labelled as indicative starting points requiring trials.

## 5. Stage 3 — Report generation

`report_service.py` builds a `ReportDocument` with 15 fixed sections populated programmatically:

1. Executive summary
2. Garment overview and evidence
3. Visual classification results
4. Fabric structure specification
5. Fabric weight and surface characteristics
6. Weave construction analysis
7. Yarn preparation recommendations
8. Fabric formation machinery recommendations
9. Finishing process recommendations
10. Garment construction and stitch specification
11. Manufacturing workflow
12. Machine selection rationale and constraints
13. Assumptions and missing information
14. Confidence and human-review warnings
15. Final consolidated manufacturing specification

The executive summary is generated deterministically. If `FABRICSPEC_REPORT_LLM_ENABLED=true` and a
live provider is available, a language model may polish it using a closed JSON fact sheet. Guards
reject the prose if it introduces a number absent from the fact sheet, names an undeclared fibre, or
contains forbidden claims (fine-tuning, fibre identification). On any failure the deterministic
summary is kept; the report records `narrative_source`. Technical sections are never written by the
LLM.

Outputs:

- HTML rendered from `templates/manufacturing_report.html` (Jinja2 autoescape);
- PDF via WeasyPrint (A4, cover, contents, tables, release-control page);
- structured JSON export containing report, classification, rule-engine output, inputs, and provenance.

## 6. Persistence and pipeline

SQLite (`backend/data/fabricspec.db`, WAL) stores `analyses` and `images`. Pipeline state is a
three-stage state machine (`pending | running | complete | failed`) persisted per analysis. Uploads
are stored under `backend/data/uploads/{analysis_id}/`. Each stage is restartable: on retry, the
pipeline resets and re-runs from the failed stage. Provider failures are stored with `failed_stage`
and error text.

## 7. HTTP API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Liveness and configuration summary |
| GET | `/api/config` | Public configuration + taxonomy |
| GET | `/api/provider/status` | Whether a provider is configured; never exposes keys |
| GET | `/api/stats` | Analysis counts |
| GET | `/api/rules` | Declared rule catalogue |
| POST | `/api/analyses` | Multipart upload (`metadata`, `attributions`, `auto_run`, image fields) |
| GET | `/api/analyses` | History list |
| GET | `/api/analyses/{id}` | Full record |
| GET | `/api/analyses/{id}/status` | Stage state + progress |
| POST | `/api/analyses/{id}/run` | Start/continue pipeline |
| POST | `/api/analyses/{id}/retry` | Reset and re-run |
| DELETE | `/api/analyses/{id}` | Delete record + files |
| GET | `/api/analyses/{id}/images/{image_id}` | Original or `?thumbnail=true` |
| GET | `/api/analyses/{id}/report` | Report + classification + rules |
| GET | `/api/analyses/{id}/report.pdf` | Downloadable PDF |
| GET | `/api/analyses/{id}/report.json` | Structured JSON export |
| GET | `/api/samples` | Bundled demonstration samples |
| POST | `/api/samples/{id}/analyse` | Create + run an analysis from a sample |

OpenAPI UI is served at `/docs`.

## 8. Frontend

React 19 + TypeScript + Vite + Tailwind CSS + React Router. Pages:

- `/` Dashboard — pipeline explanation, stats, recent analyses, scope.
- `/analyses/new` — three-step wizard: images (three upload zones, per-image attribution, demo sample),
  optional context, review & run.
- `/analyses/:id/run` — polling progress for the three stages with retry on failure.
- `/analyses/:id/classification` — result cards with status, ordinal confidence, evidence text,
  evidence thumbnails, lightbox, review flags, limitations, provenance.
- `/analyses/:id/recommendations` — four rule-module panels, machine shortlist, process chains,
  expandable rule traces, missing information.
- `/analyses/:id/report` — 15-section specification, table of contents, PDF/JSON download, print.
- `/analyses/:id/overview` — images, metadata, missing context, pipeline record, exports.
- `/history` — searchable archive with status filter and delete.
- `/system` — provider status, environment template, model investigation table, Go caveat,
  scope/exclusions, dataset provenance, run commands.

The production build (`frontend/dist`) is served by FastAPI; during development Vite proxies `/api`
to `127.0.0.1:8000`.

## 9. Dataset integration

`evaluation/benchmark_manifest.json` defines a 12-image DTD texture benchmark (6 woven + 6 knitted),
visually checked with ambiguous examples excluded. An earlier BDFD9 attempt was discarded after a
label audit found its `fabric_type` column unreliable for structure (see
`evaluation/BDFD9_LABEL_AUDIT.md`). `scripts/evaluate_models.py` downloads and normalises the images,
evaluates one or more Go models with the same prompt/samples, and writes per-model JSON plus a
Markdown summary with accuracy, per-class precision/recall/F1, confusion matrix, latency, cost, and
recorded model ID + UTC date.

No training occurs. The Hugging Face dataset is used for evaluation and as future fine-tuning
groundwork only.

## 10. Known limitations

- Fibre composition is intentionally unavailable, so yarn preparation, dyeing, mercerisation, and
  heat-setting remain conditional.
- Weave-class ground truth is not currently usable (Batavia/Sarga manifest entries 404 in the
  dataset); weave, finish, and stitch accuracy are not benchmarked.
- The model's confidence is an ordinal self-report and is not calibrated.
- BDFD9 `fabric_type` labels were audited and found unreliable for structure; the evaluation uses a small visually reviewed DTD texture subset instead.
- Single-user local demonstration: no authentication, quotas, or multi-tenancy.
- Go endpoint terms target coding-agent traffic; see `docs/MODEL_SELECTION.md`.
