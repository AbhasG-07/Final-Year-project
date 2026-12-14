# Model and provider investigation

Investigated on 14 December 2026 against the live OpenCode Go model catalogue
(<https://opencode.ai/inference/go/v1/models>) and the inference documentation
(<https://opencode.ai/docs/console/api/inference/> and <https://opencode.ai/docs/console/go/>).

## Selection criteria

The model is a **visual classifier**, so the first hard requirement is image input. Candidates were
then compared on:

1. photographic texture/detail reasoning and multi-image handling;
2. valid structured JSON output on the first attempt;
3. context window sufficient for 6–12 images plus a long textile system prompt;
4. cost and Go allowance headroom;
5. data-retention posture.

Context size alone was not treated as a quality signal.

## Endpoint findings

- The Go inference base is `https://opencode.ai/inference/go`.
- Text/vision models are callable through the OpenAI-compatible route
  `POST /inference/go/openai/v1/chat/completions`, even when their native protocol is Anthropic
  Messages, OpenAI Responses, or Gemini (the Console/Go gateway translates).
- A generic HTTP library user agent is blocked by Cloudflare (HTTP 403, code 1010). A truthful
  application user agent is required.
- Go requires a stable `x-opencode-session` header. Without it the gateway returns HTTP 400
  `MissingSessionID`. FabricSpec sends `fabricspec-{analysis_id}`, so all three stages of one
  analysis share a session and the report-polish call reuses the same conversation context.
- The Console pay-as-you-go route (`/inference/...`) returned HTTP 402 because the workspace balance
  is empty. Go models work with the Go subscription.
- **Terms caveat:** Go is documented for coding agents and similar traffic. A textile application is
  not the intended workload. This is reported to the user in the app and here. For production, use
  OpenCode Console with balance or another vision provider; the adapter is environment-selected.

## Image-capable Go candidates

Prices are USD per 1M input/output tokens from the catalogue at investigation time; they can change.

| Model ID | Inputs | Context | Price | Go allowance | Structured output | Note |
|---|---|---|---:|---:|---|---|
| `gemini-4-argon` | text, image, video, audio, PDF | 1.05M | $4 / $20 | $15 | yes | Flagship multimodal reasoning. Selected. |
| `kimi-k3.1-pro` | text, image | 1.05M | $2 / $10 | $60 | yes | Strong open-weight alternative, more allowance, higher output price. |
| `claude-haiku-5-5` | text, image, PDF | 1.0M | $0.10 / $0.50 | $15 | yes | Very cheap, concise evidence. |
| `qwen3.8-max` | text, image | 1.0M | $2 / $6 | $15 | yes | Zero-data-retention option. |
| `qwen3.8-flash` | text, image | 1.0M | $0.15 / $0.47 | $30 | yes | Cheap ZDR option. |
| `gpt-6-luna` | text, image | 1.05M | $0.10 / $0.50 | $15 | yes | Cheap and fast; short evidence. |
| `glm-5.4` | text, image, PDF | 1.0M | $1.40 / $4.40 | $15 | yes | Image-capable, no-retention option. |
| `grok-4.7` | text, image | 500k | $2 / $6 | $15 | yes | Not benchmarked. |
| `minimax-m4` | text, image | 1.0M | $0.80 / $3.10 | $15 | no | Not benchmarked. |
| `step-5` | text, image | 1.0M | $1.00 / $2.70 | $60 | yes | ZDR; not benchmarked. |
| `longcat-2.5` | text, image | 1.0M | $0.30 / $1.20 | $60 | no | Hosted in China; requires Global regions. |

Non-image Go models (e.g. `deepseek-v4-pro`, `glm-5.3`) were excluded as visual classifiers.

## Live probes (before selection)

Each model received a 1024 px JPEG close-up of a knitted texture and the same structure prompt.

| Model | Result | Latency | Observation |
|---|---|---|---|
| `gemini-4-argon` | knitted, high | 6.2 s | Detailed loop/ridge description; later also detected that two supplied photographs were different fabrics and refused to guess the unresolved subtype. |
| `kimi-k3.1-pro` | knitted, high | 4.5 s | Correct, concise, valid JSON. |
| `claude-haiku-5-5` | knitted, high | 1.7 s | Correct, verbose; cheapest. |
| `gpt-6-luna` | knitted, high | 1.8 s | Correct, brief. |

## Selected model

**Gemini 4 Argon** (`gemini-4-argon`) via OpenCode Go, with `claude-haiku-5-5` and `kimi-k3.1-pro`
as documented alternatives.

Reasons:

- strongest visual detail and evidence quality in the live probes;
- correctly used `unknown` when a knit subtype could not be resolved, instead of forcing a label;
- detected cross-image inconsistency in a test where two different fabrics were supplied;
- supports image + PDF input, structured output, and a 1M-token context for multi-image sessions;
- cost per analysis is acceptable for a demonstration (the six-image denim sample used roughly
  $0.07 list cost / $0.27 of Go allowance for classification).

Tradeoff: Gemini has a smaller Go allowance ($15) than Kimi K3.1 Pro or Step 5 ($60), and the extra
report-polish call can hit the Go rolling rate limit. When that happens, FabricSpec falls back to the
deterministic executive summary and records `deterministic (LLM polish unavailable)` in the report.

## Evaluation

See [`evaluation/README.md`](../evaluation/README.md) for the protocol. The harness is designed to be
re-run; only actual recorded runs are reported below.

<!-- EVAL_RESULTS_START -->
Recorded run: **14 December 2026**, DTD texture subset (6 woven + 6 knitted), same prompt and
images for both models. Full artifacts: [`evaluation/results/latest.md`](../evaluation/results/latest.md).

| Model | n | Accuracy | Macro F1 | Woven P/R/F1 | Knitted P/R/F1 | Mean latency | Cost (USD) | Errors |
|---|---:|---:|---:|---|---|---:|---:|---:|
| `gemini-4-argon` | 12 | 0.917 | 0.916 | 1.00 / 0.83 / 0.91 | 0.86 / 1.00 / 0.92 | 6.2 s | $0.0789 | 0 |
| `claude-haiku-5-5` | 12 | 0.917 | 0.916 | 1.00 / 0.83 / 0.91 | 0.86 / 1.00 / 0.92 | 2.2 s | $0.0019 | 0 |

Both models made the same single error: a metallic/coated woven sample (`woven_0004.jpg`) was
classified as knitted. Eleven of twelve were correct. This tiny set cannot distinguish the models
statistically.

Important context:

- The set is **texture close-ups, not garments**, and only tests the structure task.
- Labels were visually checked by the project author; they are not a certified expert annotation.
- An earlier BDFD9 attempt was discarded because the dataset's `fabric_type` column proved unreliable
  for structure (e.g. a clearly knitted jersey labelled `woven`). See
  [`evaluation/BDFD9_LABEL_AUDIT.md`](../evaluation/BDFD9_LABEL_AUDIT.md).
- No weave, finish, or stitch accuracy is claimed.

The selection of Gemini 4 Argon therefore rests on richer multi-image evidence, better `unknown`
discipline, and the live six-image garment run, not on a statistically significant accuracy lead.
Claude Haiku 5.5 remains the cost/latency fallback.
<!-- EVAL_RESULTS_END -->

## Production recommendation

Use OpenCode Console (pay-as-you-go) or a dedicated vision provider through the generic
`openai-compatible` adapter. The classification prompt, validation, rule engine, and report
template are provider-independent; switching providers requires only environment variables.
