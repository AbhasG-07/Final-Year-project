# FabricSpec

**A multimodal pipeline for automated textile manufacturing specification from garment images.**

FabricSpec accepts a structured set of garment photographs, classifies visually observable fabric and
construction properties with a hosted multimodal model, routes those classifications through a
deterministic textile-engineering rule engine, and generates a traceable manufacturing specification
with a downloadable PDF and structured JSON.

This repository implements a working demonstration of the original final-year project proposal.
The proposal planned a fine-tuned VLM; this implementation intentionally substitutes a hosted
multimodal foundation model using zero-shot, in-context classification. **No fine-tuning is
implemented or claimed.** Fibre identification (NIR, polarised imaging, microscopy, blend ratios)
is explicitly out of scope.

> Decision support, not a released production specification. Every output requires review by a
> qualified textile engineer.

---

## What works

- Upload full-garment, macro-fabric, and seam-detail photographs (JPEG/PNG/WebP), with optional
  metadata and per-image source/attribution.
- Live hosted-model classification of fabric structure, weave/knit, weight class, surface finish, and
  stitch construction, with image-level evidence.
- Strict validation: unknown is allowed, missing macro/seam images are enforced, measured GSM
  overrides visual weight, confidence is an ordinal band, and review flags are explicit.
- Deterministic four-module rule engine (63 declared rule IDs): loom/fabric formation, yarn
  preparation, finishing, and garment construction. Fibre-dependent processes stay conditional.
- Rule engine cross-validated against ISO 4915/4916, ASTM D6193, finishing references, and current
  manufacturer width/speed/patterning data. Six real issues were found and fixed; see
  [`docs/RULE_VALIDATION.md`](docs/RULE_VALIDATION.md).
- Fixed 15-section manufacturing report, PDF via WeasyPrint, and full JSON export.
- Searchable analysis history, stage progress, retry on failure, and an explicit provider/system page.
- A bundled denim-jacket demonstration sample with Wikimedia Commons attribution.
- A repeatable model-evaluation harness with actual results recorded.

## How many images does it need?

| Coverage | Images | What the report can do |
|---|---:|---|
| Minimum to run | **1** (any category) | Generates a report, but most properties are `unknown` and flagged for review. |
| Structure + weave/knit | **3** (1 full garment + 2 macro) | Resolves fabric structure, weave/knit, weight class, surface finish; no stitch assessment. |
| Adds construction | **5** (1 full + 2 macro + 2 seam) | Adds stitch type, seam/construction recommendations, assembly guidance. |
| Recommended / strong demo | **7–9** (1 full + 3–4 macro + 3–4 seam) | Best evidence coverage; fewer review flags. |
| Hard maximum | **12** | Configurable via `FABRICSPEC_MAX_IMAGES_PER_ANALYSIS`. |

The six-image bundled denim sample (1 full + 2 macro + 3 seam) already produces the full 15-section
report. Fibre-scale/microscopy images are not used — fibre identification is out of scope.

## At a glance

| | |
|---|---|
| Frontend | React 19 · TypeScript · Vite · Tailwind CSS · React Router |
| Backend | Python 3.10+ · FastAPI · Pydantic v2 · SQLite · Jinja2 · WeasyPrint |
| Provider | OpenCode Go (default `gemini-4-argon`), OpenAI-compatible adapter, explicit fixture adapter |
| Schema | `1.0.0` (Pydantic), prompt `1.0.0`, rule engine `1.0.0` |
| Tests | 49 backend tests (rules, validation, report/PDF/JSON, API, QR) |
| Evaluation | 12-image DTD structure set: 0.917 accuracy / 0.916 macro F1 for both tested models; full artifacts in `evaluation/results/` |

## Deploy, mobile, and QR

The app is a long-running FastAPI service with SQLite, local uploads, background stages, and
WeasyPrint — so **Vercel serverless alone is not suitable as-is**. Use a container host with a
persistent disk (Render, Railway, Fly.io, or a VPS). A `Dockerfile` and `docker-compose.yml` are
included. Full steps, mobile notes, and the QR workflow are in
[`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

The System page has a **“Open on a phone / judge QR”** card: enter the deployed HTTPS URL, download
the QR, put it on a slide, and judges can scan it to open the live app. For a local demo, run
`uvicorn --host 0.0.0.0`, use the laptop LAN IP, and generate the QR for that address.

### One-command LAN demo (laptop + phone QR)

With `.env` configured and the frontend built:

```bash
bash scripts/run_lan_demo.sh
```

It starts FastAPI on `0.0.0.0:8000`, prints the laptop and phone URLs, writes a 660 px QR to
`~/Desktop/fabricspec-lan-qr.png`, and opens the app + QR on the laptop. The phone must be on the
same Wi-Fi. Stop with `kill $(cat /tmp/fabricspec-uvicorn.pid)`.

## Quick start

### 1. Prerequisites

- Python 3.10 or newer
- Node.js 20+ and npm
- An OpenCode Go key (or any OpenAI-compatible vision endpoint)

This machine has Node installed locally at `~/.local/node/bin`; add it to `PATH` if needed.

### 2. Configure

```bash
cd /home/abhas/fabricspec
cp .env.example .env
```

Edit `.env`:

```dotenv
FABRICSPEC_PROVIDER=opencode-go
FABRICSPEC_MODEL=gemini-4-argon
FABRICSPEC_OPENCODE_API_KEY=oc_sk_...
FABRICSPEC_REPORT_LLM_ENABLED=true
```

`.env` is gitignored and is read only by the backend. The browser never receives the key.

### 3. Backend

```bash
python3 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements.txt
cd backend
.venv/bin/uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- API: <http://127.0.0.1:8000>
- OpenAPI: <http://127.0.0.1:8000/docs>
- Health: <http://127.0.0.1:8000/api/health>

### 4. Frontend

Development (Vite proxies `/api` to port 8000):

```bash
cd frontend
export PATH=$HOME/.local/node/bin:$PATH
npm install
npm run dev
```

Open <http://localhost:5173>.

Production build served by FastAPI:

```bash
cd frontend
npm run build
# restart backend if it was already running
```

Then open <http://127.0.0.1:8000>.

### 5. Demo

On **New analysis**, click **Run sample** on the bundled *Denim jacket — twill & overlock* set, or
upload your own frames. The sample runs the real model; it is not a fixture.

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `FABRICSPEC_PROVIDER` | `opencode-go` | `opencode-go`, `openai-compatible`, or `fixture` |
| `FABRICSPEC_MODEL` | `gemini-4-argon` | Model ID sent to the provider |
| `FABRICSPEC_OPENCODE_API_KEY` | — | OpenCode personal/service-account key |
| `FABRICSPEC_OPENCODE_BASE_URL` | `https://opencode.ai/inference/go` | Go base URL |
| `FABRICSPEC_OPENAI_BASE_URL` | `https://api.openai.com/v1` | Generic OpenAI-compatible base URL |
| `FABRICSPEC_OPENAI_API_KEY` | — | Key for the generic adapter |
| `FABRICSPEC_REQUEST_TIMEOUT_S` | `150` | Provider timeout |
| `FABRICSPEC_MAX_RETRIES` | `2` | Retries for malformed JSON / transient errors |
| `FABRICSPEC_MAX_OUTPUT_TOKENS` | `6000` | Classification response cap |
| `FABRICSPEC_REPORT_LLM_ENABLED` | `true` | Allow LLM polish of the executive summary only |
| `FABRICSPEC_MAX_IMAGES_PER_ANALYSIS` | `12` | Upload limit |
| `FABRICSPEC_ALLOW_FIXTURE_MODE` | `false` | Required for the explicit fixture provider |
| `FABRICSPEC_CORS_ORIGINS` | localhost:5173 | Dev CORS origins |

## Tests

The ROS pytest plugins on this machine fail to import, so plugin autoload is disabled:

```bash
cd backend
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/pytest
```

Coverage:

- `test_rules.py` — all four modules, fibre guards, missing inputs, determinism, no vendor models.
- `test_validation.py` — unknown handling, measured GSM override, evidence mapping, contradictions.
- `test_report.py` — 15 sections, rule traceability, HTML/PDF rendering, JSON consistency.
- `test_api.py` — full pipeline, incomplete sets, invalid uploads, provider failure/retry, downloads.

## Evaluation

```bash
backend/.venv/bin/python scripts/evaluate_models.py \
  --models gemini-4-argon,claude-haiku-5-5 --per-class 6
```

The harness uses the same images and prompt for every model, records the model ID and UTC date, and
reports accuracy, per-class precision/recall/F1, macro F1, confusion matrix, latency, and cost.
Recorded run (14 Dec 2026, 12 texture images): `gemini-4-argon` and `claude-haiku-5-5` both scored
0.917 accuracy / 0.916 macro F1, with the same single error (a metallic woven). This is a small
texture-level demonstration, not an industrial benchmark. Results: `evaluation/results/`. See
`evaluation/README.md` and `evaluation/BDFD9_LABEL_AUDIT.md`.

## Project structure

```
backend/
  app/
    main.py                 FastAPI app + SPA hosting
    config.py               env-driven settings
    api/routes.py           HTTP endpoints
    models/schemas.py       versioned Pydantic domain model
    services/
      image_service.py      validation, normalisation, thumbnails
      prompts.py            textile system prompt (v1.0.0)
      classification_service.py
      validation_service.py post-processing / evidence enforcement
      providers/            provider protocol + Go/OpenAI/fixture adapters
      pipeline.py           three-stage orchestration
      report_service.py     15-section report, PDF, JSON
      store.py              SQLite persistence
      sample_service.py     bundled demonstration samples
    rules/                  deterministic engine (63 rules)
    templates/              print report template
    tests/                  pytest suite
  data/samples/             attributed demonstration images
frontend/src/
  components/               layout, upload, evidence cards, rule traces
  pages/                    dashboard, wizard, progress, results, report, history, system
  services/                 typed API client + app context
  types/api.ts
docs/                       architecture, model selection, dataset notes
evaluation/                 benchmark manifest, harness docs, results
scripts/evaluate_models.py
```

## Model and provider

Default: **Gemini 4 Argon** via OpenCode Go — selected for photographic texture reasoning,
multi-image input, structured output, and 1M-token context. The live probe correctly classified a
knitted texture and refused to guess an unresolvable knit subtype. Full selection notes and the
current evaluation results are in [`docs/MODEL_SELECTION.md`](docs/MODEL_SELECTION.md).

OpenCode Go is documented for coding-agent traffic and requires a stable `x-opencode-session` header.
FabricSpec sends a truthful user agent and a per-analysis session ID. For production, use OpenCode
Console (pay-as-you-go) or another vision provider via `FABRICSPEC_PROVIDER=openai-compatible`.

## Honesty constraints

- No fine-tuning; the architecture is modular so a future fine-tuned model can replace the hosted
  provider without redesigning the app.
- Fibre composition, blend ratio, NIR, polarised imaging, and microscopy are not implemented.
- No GSM, EPI, PPI, yarn count, or twist is inferred from pixels. A visual weight class is labelled
  `inferred`; a user-supplied GSM is labelled `measured`.
- Confidence is an ordinal band, not a probability.
- No exact machine model, chemical concentration, temperature, or dwell time is fabricated.
- Demonstration fixtures require explicit flags and are labelled everywhere.
- Benchmark claims are only made from actual runs, with model ID and date recorded.

## Documentation

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — full architecture, data flow, validation, rules.
- [`docs/RULE_VALIDATION.md`](docs/RULE_VALIDATION.md) — ISO/ASTM and machine-data cross-validation, with the six corrections.
- [`docs/STANDARDS_AND_CERTIFICATIONS.md`](docs/STANDARDS_AND_CERTIFICATIONS.md) — encoded standards vs. test methods and certification schemes.
- [`docs/MODEL_SELECTION.md`](docs/MODEL_SELECTION.md) — provider investigation and evaluation.
- [`docs/DATASET.md`](docs/DATASET.md) — dataset inspection, labels, integrity issue.
- [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) — hosting, mobile access, QR, security.
- [`evaluation/README.md`](evaluation/README.md) — evaluation methodology.

## License / attribution

Project code: final-year engineering project. Demonstration images are bundled from Wikimedia
Commons under their respective licences; see `backend/data/samples/ATTRIBUTION.md`. The Hugging Face
dataset (`Ishuuuuuuu/Fabric-spec-dataset`) is used for evaluation; BDFD9 is CC BY 4.0.
