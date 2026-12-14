#!/usr/bin/env python3
"""Repeatable small-scale evaluation of hosted models on labelled fabric images.

This evaluates the *structure* task (woven vs knitted) using BDFD9 factory
metadata as the label source. It is a demonstration evaluation, not an
industrial benchmark: the sample is small, imbalanced in the source dataset,
and the labels were not collected for fabric-structure research.

Usage (from the repository root):
    backend/.venv/bin/python scripts/evaluate_models.py \
        --models gemini-4-argon,claude-haiku-5-5 --per-class 6

Results are written to evaluation/results/ with the model ID and UTC date.
"""

from __future__ import annotations

import argparse
import asyncio
import io
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "backend"))

from app.config import Settings, get_settings  # noqa: E402
from app.services.providers import build_provider  # noqa: E402
from app.services.providers.base import ProviderError, ProviderImage, VisionRequest, extract_json_object  # noqa: E402

MANIFEST_PATH = REPO / "evaluation" / "benchmark_manifest.json"
CACHE_DIR = REPO / "evaluation" / "cache"
RESULTS_DIR = REPO / "evaluation" / "results"

SYSTEM_PROMPT = """You are a textile technologist inspecting a fabric close-up photograph.
Classify the fabric structure as exactly one of: woven, knitted, unknown.

- woven: two yarn systems (warp and weft) cross approximately at right angles and interlace; yarn floats bridge over and under; cut edges may fray.
- knitted: yarns form interlocking loops with visible wales and courses; loop legs are visible; edges may curl.
- unknown: the image does not resolve the interlacing or loop structure, is dominated by a surface print/coating/defect, or is too blurred/low-resolution to tell.

Do not guess from colour, pattern, stretch, or garment type. Unknown is allowed.
Return one JSON object with keys: "structure" (woven|knitted|unknown), "confidence" (low|medium|high), "evidence" (one sentence)."""


def download_image(entry: dict[str, Any], cache: Path) -> Path:
    """Download and normalise to a metadata-stripped JPEG (as the app does for uploads)."""
    target = cache / (Path(entry["filename"]).stem + ".jpg")
    if target.exists() and target.stat().st_size > 1024:
        return target
    cache.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(entry["url"], headers={"User-Agent": "FabricSpec-eval/0.1"})
    with urllib.request.urlopen(request, timeout=120) as response:
        data = response.read()
    with Image.open(io.BytesIO(data)) as opened:
        image = ImageOps.exif_transpose(opened).convert("RGB")
        image.thumbnail((1280, 1280), Image.Resampling.LANCZOS)
        image.save(target, format="JPEG", quality=88, optimize=True)
    return target


def normalise_structure(value: object) -> str:
    key = str(value or "").strip().lower().replace("-", "_")
    aliases = {"knit": "knitted", "woven": "woven", "weave": "woven", "knitted": "knitted", "unknown": "unknown"}
    return aliases.get(key, "unknown")


def metrics(pairs: list[tuple[str, str]]) -> dict[str, Any]:
    labels = ["woven", "knitted"]
    total = len(pairs)
    correct = sum(1 for truth, pred in pairs if truth == pred)
    confusion = {truth: {pred: 0 for pred in labels + ["unknown"]} for truth in labels}
    for truth, pred in pairs:
        confusion[truth][pred if pred in confusion[truth] else "unknown"] += 1
    per_class: dict[str, Any] = {}
    for label in labels:
        tp = sum(1 for t, p in pairs if t == label and p == label)
        fp = sum(1 for t, p in pairs if t != label and p == label)
        fn = sum(1 for t, p in pairs if t == label and p != label)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_class[label] = {
            "support": tp + fn,
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
        }
    f1s = [per_class[label]["f1"] for label in labels]
    return {
        "n": total,
        "accuracy": round(correct / total, 4) if total else 0.0,
        "macro_f1": round(sum(f1s) / len(f1s), 4) if f1s else 0.0,
        "per_class": per_class,
        "confusion_matrix": confusion,
        "unknown_predictions": sum(1 for _, p in pairs if p == "unknown"),
    }


async def evaluate_model(
    model: str,
    entries: list[dict[str, Any]],
    *,
    settings: Settings,
    sleep_s: float,
    retries: int,
) -> dict[str, Any]:
    model_settings = settings.model_copy(update={"provider": settings.provider, "model": model})
    provider = build_provider(model_settings)
    outcome: dict[str, Any] = {
        "model_id": model,
        "provider": provider.name,
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "task": "fabric structure (woven vs knitted)",
        "predictions": [],
        "errors": [],
    }
    pairs: list[tuple[str, str]] = []
    latencies: list[int] = []
    costs: list[float] = []

    for index, entry in enumerate(entries, start=1):
        path = download_image(entry, CACHE_DIR)
        request = VisionRequest(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=(
                "Classify the fabric structure in this close-up. "
                "Return only the JSON object: {\"structure\":\"woven|knitted|unknown\","
                "\"confidence\":\"low|medium|high\",\"evidence\":\"...\"}"
            ),
            images=[ProviderImage(label=entry["filename"], data=path.read_bytes(), mime_type="image/jpeg")],
            session_id=f"eval-{model}-{entry['sample_id']}",
            json_object=True,
            max_output_tokens=350,
        )
        prediction = "unknown"
        raw = ""
        error: str | None = None
        usage: dict[str, Any] = {}
        latency_ms: int | None = None
        for attempt in range(retries + 1):
            try:
                response = await provider.complete_json(request)
                latency_ms = response.latency_ms
                usage = response.usage or {}
                raw = response.text[:500]
                payload = extract_json_object(response.text)
                prediction = normalise_structure(payload.get("structure"))
                error = None
                break
            except ProviderError as exc:
                error = str(exc)
                if not exc.retryable or attempt == retries:
                    break
                await asyncio.sleep(5 * (attempt + 1))
            except Exception as exc:  # malformed JSON, etc.
                error = f"parse_error: {exc}"
                break
        if error:
            outcome["errors"].append({"sample_id": entry["sample_id"], "error": error})
        pairs.append((entry["label"], prediction))
        if latency_ms is not None:
            latencies.append(latency_ms)
        if isinstance(usage.get("cost_usd"), (int, float)):
            costs.append(float(usage["cost_usd"]))
        outcome["predictions"].append(
            {
                "sample_id": entry["sample_id"],
                "filename": entry["filename"],
                "truth": entry["label"],
                "prediction": prediction,
                "correct": prediction == entry["label"],
                "latency_ms": latency_ms,
                "cost_usd": usage.get("cost_usd"),
                "raw": raw,
                "error": error,
            }
        )
        print(
            f"[{model}] {index}/{len(entries)} {entry['filename']}: "
            f"truth={entry['label']} pred={prediction} {'OK' if prediction == entry['label'] else 'MISS'}"
            + (f" ({error[:80]})" if error else ""),
            flush=True,
        )
        if sleep_s:
            await asyncio.sleep(sleep_s)

    outcome["metrics"] = metrics(pairs)
    outcome["mean_latency_ms"] = round(sum(latencies) / len(latencies)) if latencies else None
    outcome["total_cost_usd"] = round(sum(costs), 5) if costs else None
    if hasattr(provider, "aclose"):
        await provider.aclose()  # type: ignore[attr-defined]
    return outcome


def write_markdown(results: list[dict[str, Any]], meta: dict[str, Any], path: Path) -> None:
    lines = [
        "# FabricSpec hosted-model evaluation",
        "",
        f"- **Run (UTC):** {meta['evaluated_at']}",
        f"- **Task:** {meta['task']}",
        f"- **Dataset:** {meta['dataset']} — {meta['subset']}",
        f"- **Split:** {meta['split']}",
        f"- **Samples:** {meta['n_samples']} ({meta['class_balance']})",
        f"- **Status:** small demonstration evaluation; not an industrial benchmark.",
        "",
        "| Model | Provider | n | Accuracy | Macro F1 | Woven P/R/F1 | Knitted P/R/F1 | Unknown preds | Mean latency | Cost (USD) | Errors |",
        "|---|---|---:|---:|---:|---|---|---:|---:|---:|---:|",
    ]
    for result in results:
        m = result["metrics"]
        w = m["per_class"]["woven"]
        k = m["per_class"]["knitted"]
        lines.append(
            f"| `{result['model_id']}` | {result['provider']} | {m['n']} | {m['accuracy']:.3f} | {m['macro_f1']:.3f} | "
            f"{w['precision']:.2f}/{w['recall']:.2f}/{w['f1']:.2f} | {k['precision']:.2f}/{k['recall']:.2f}/{k['f1']:.2f} | "
            f"{m['unknown_predictions']} | {result['mean_latency_ms'] or '—'} ms | {result['total_cost_usd'] if result['total_cost_usd'] is not None else '—'} | {len(result['errors'])} |"
        )
    lines += [
        "",
        "## Confusion matrices",
        "",
    ]
    for result in results:
        lines += [f"### `{result['model_id']}`", "", "| Truth \\ Predicted | woven | knitted | unknown |", "|---|---:|---:|---:|"]
        for truth in ("woven", "knitted"):
            row = result["metrics"]["confusion_matrix"][truth]
            lines.append(f"| {truth} | {row.get('woven', 0)} | {row.get('knitted', 0)} | {row.get('unknown', 0)} |")
        lines.append("")
    subset = str(meta.get("subset", ""))
    if "DTD" in subset:
        ground_truth_note = (
            "- Ground truth is the DTD `knitted` / `woven` texture class. Each selected image was visually "
            "checked for interlacement vs loop structure; ambiguous printed/coated examples were excluded. "
            "This was a project-author review, not a certified textile-expert annotation."
        )
        domain_note = (
            "- The images are texture close-ups, not garments. They test fabric-structure perception, not "
            "garment context or construction."
        )
    else:
        ground_truth_note = (
            "- Ground truth is BDFD9 factory `fabric_type` metadata. A visual audit found this column unreliable "
            "for fabric structure (see evaluation/BDFD9_LABEL_AUDIT.md); do not interpret this run as a model score."
        )
        domain_note = (
            "- BDFD9 images are defect-inspection photographs, often with holes, stains, or markers; they are "
            "harder and noisier than clean macro photographs."
        )
    lines += [
        "## Notes and limits",
        "",
        "- The prompt asks only for fabric structure (woven / knitted / unknown), not the full FabricSpec schema.",
        ground_truth_note,
        domain_note,
        "- Weave (plain/twill/satin), surface finish, and stitch classification are **not** evaluated here because "
        "the project dataset does not currently provide usable labelled images for them (Batavia/Sarga image files "
        "are missing from the Hugging Face repository).",
        "- The sample is tiny. No claim of industrial accuracy is made; re-run with a larger, expert-verified set "
        "before drawing conclusions.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", default="gemini-4-argon,claude-haiku-5-5", help="Comma-separated Go model IDs")
    parser.add_argument("--per-class", type=int, default=6, help="Samples per class (woven, knitted)")
    parser.add_argument("--sleep", type=float, default=0.5, help="Delay between requests in seconds")
    parser.add_argument("--retries", type=int, default=2, help="Retries for transient provider errors")
    args = parser.parse_args()

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    entries = []
    for label in ("woven", "knitted"):
        entries.extend([entry for entry in manifest["images"] if entry["label"] == label][: args.per_class])
    if not entries:
        print("No benchmark entries found.", file=sys.stderr)
        return 2
    settings: Settings = get_settings()
    if not settings.provider_configured:
        print(
            "No provider key configured. Set FABRICSPEC_OPENCODE_API_KEY in .env before running evaluation.",
            file=sys.stderr,
        )
        return 2
    if settings.provider == "fixture":
        print("Refusing to evaluate the fixture provider as a real model.", file=sys.stderr)
        return 2

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    started = datetime.now(timezone.utc)
    results: list[dict[str, Any]] = []
    for model in [m.strip() for m in args.models.split(",") if m.strip()]:
        print(f"\n=== Evaluating {model} on {len(entries)} images ===", flush=True)
        try:
            result = await evaluate_model(
                model,
                entries,
                settings=settings,
                sleep_s=args.sleep,
                retries=args.retries,
            )
        except Exception as exc:  # noqa: BLE001
            print(f"Evaluation failed for {model}: {exc}", file=sys.stderr)
            continue
        results.append(result)
        stamp = started.strftime("%Y%m%dT%H%M%SZ")
        (RESULTS_DIR / f"eval-{stamp}-{model}.json").write_text(
            json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        # Incremental summary so partial runs are never lost.
        write_markdown(
            results,
            {
                "evaluated_at": started.isoformat(),
                "task": "fabric structure (woven vs knitted)",
                "dataset": manifest["dataset"],
                "subset": manifest["subset"],
                "split": manifest["split"],
                "n_samples": len(entries),
                "class_balance": f"{sum(1 for e in entries if e['label']=='woven')} woven / {sum(1 for e in entries if e['label']=='knitted')} knitted",
            },
            RESULTS_DIR / f"summary-{stamp}.md",
        )
        (RESULTS_DIR / "latest.md").write_text((RESULTS_DIR / f"summary-{stamp}.md").read_text(encoding="utf-8"), encoding="utf-8")

    if not results:
        print("No model produced results.", file=sys.stderr)
        return 1
    print("\n=== Summary ===")
    for result in results:
        m = result["metrics"]
        print(f"{result['model_id']}: accuracy={m['accuracy']:.3f} macro_f1={m['macro_f1']:.3f} n={m['n']} errors={len(result['errors'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
