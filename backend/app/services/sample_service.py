"""Bundled demonstration samples with preserved attribution."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from ..config import Settings


class SampleError(ValueError):
    pass


SAMPLE_ID_PATTERN = re.compile(r"^[a-z0-9_]+$")


def list_samples(settings: Settings) -> list[dict[str, Any]]:
    samples: list[dict[str, Any]] = []
    root = settings.samples_dir
    if not root.exists():
        return samples
    for directory in sorted(root.iterdir()):
        if not directory.is_dir():
            continue
        manifest_path = directory / "manifest.json"
        if not manifest_path.exists():
            continue
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        samples.append(
            {
                "id": manifest.get("id", directory.name),
                "name": manifest.get("name", directory.name),
                "description": manifest.get("description", ""),
                "image_count": len(manifest.get("images", [])),
                "attribution": [image.get("attribution") for image in manifest.get("images", []) if image.get("attribution")],
            }
        )
    return samples


def get_sample(settings: Settings, sample_id: str) -> dict[str, Any]:
    if not SAMPLE_ID_PATTERN.match(sample_id):
        raise SampleError("Invalid sample id.")
    path = settings.samples_dir / sample_id / "manifest.json"
    if not path.exists():
        raise SampleError("Sample not found.")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    images = []
    for image in manifest.get("images", []):
        filename = str(image.get("file", ""))
        file_path = (path.parent / filename).resolve()
        if not str(file_path).startswith(str(path.parent.resolve())):
            raise SampleError("Sample manifest references a file outside its directory.")
        if not file_path.exists():
            raise SampleError(f"Sample image is missing: {filename}")
        images.append({**image, "path": file_path})
    manifest["images"] = images
    return manifest
