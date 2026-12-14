"""Image validation, normalisation, thumbnailing, and storage."""

from __future__ import annotations

import hashlib
import io
import re
import uuid
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from ..config import Settings
from ..models.schemas import ImageAsset, ImageKind

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}

Image.MAX_IMAGE_PIXELS = 40_000_000


class ImageValidationError(ValueError):
    pass


def safe_stem(filename: str) -> str:
    stem = Path(filename).stem.lower()
    stem = re.sub(r"[^a-z0-9]+", "-", stem).strip("-")
    return (stem or "image")[:48]


def _flatten(image: Image.Image) -> Image.Image:
    if image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info):
        rgba = image.convert("RGBA")
        background = Image.new("RGB", rgba.size, (255, 255, 255))
        background.paste(rgba, mask=rgba.split()[-1])
        return background
    return image.convert("RGB")


def normalise_image(data: bytes, settings: Settings) -> tuple[bytes, int, int, Image.Image]:
    """Validate and re-encode an upload as a metadata-stripped JPEG."""
    if len(data) == 0:
        raise ImageValidationError("The uploaded file is empty.")
    if len(data) > settings.max_image_bytes:
        limit_mb = settings.max_image_bytes / (1024 * 1024)
        raise ImageValidationError(f"Image exceeds the {limit_mb:.0f} MB limit.")
    try:
        with Image.open(io.BytesIO(data)) as probe:
            if probe.format not in ALLOWED_FORMATS:
                raise ImageValidationError(
                    f"Unsupported image format {probe.format or 'unknown'}. Use JPEG, PNG, or WebP."
                )
            probe.verify()
        with Image.open(io.BytesIO(data)) as opened:
            image = ImageOps.exif_transpose(opened)
            image = _flatten(image)
            image.thumbnail(
                (settings.image_max_dimension, settings.image_max_dimension),
                Image.Resampling.LANCZOS,
            )
            output = io.BytesIO()
            image.save(output, format="JPEG", quality=88, optimize=True, progressive=True)
    except UnidentifiedImageError as exc:
        raise ImageValidationError("The file is not a readable image.") from exc
    except ImageValidationError:
        raise
    except OSError as exc:
        raise ImageValidationError(f"The image could not be processed: {exc}") from exc

    payload = output.getvalue()
    width, height = image.size
    return payload, width, height, image


def make_thumbnail(image: Image.Image, settings: Settings) -> bytes:
    thumb = image.copy()
    thumb.thumbnail(
        (settings.thumbnail_max_dimension, settings.thumbnail_max_dimension),
        Image.Resampling.LANCZOS,
    )
    buffer = io.BytesIO()
    thumb.save(buffer, format="JPEG", quality=82, optimize=True)
    return buffer.getvalue()


def save_image(
    *,
    analysis_id: str,
    kind: ImageKind,
    filename: str,
    content_type: str,
    data: bytes,
    position: int,
    settings: Settings,
    source_url: str | None = None,
    attribution: str | None = None,
) -> tuple[ImageAsset, Path, Path]:
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise ImageValidationError(
            f"Unsupported content type {content_type!r}. Use JPEG, PNG, or WebP."
        )
    payload, width, height, image = normalise_image(data, settings)
    thumb_payload = make_thumbnail(image, settings)

    analysis_dir = settings.uploads_dir / analysis_id
    analysis_dir.mkdir(parents=True, exist_ok=True)
    image_id = f"img_{uuid.uuid4().hex[:16]}"
    stem = safe_stem(filename)
    stored = analysis_dir / f"{image_id}_{stem}.jpg"
    thumb = analysis_dir / f"{image_id}_{stem}_thumb.jpg"
    stored.write_bytes(payload)
    thumb.write_bytes(thumb_payload)

    asset = ImageAsset(
        id=image_id,
        kind=kind,
        filename=filename,
        content_type="image/jpeg",
        size_bytes=len(payload),
        width=width,
        height=height,
        sha256=hashlib.sha256(payload).hexdigest(),
        source_url=source_url,
        attribution=attribution,
        position=position,
    )
    return asset, stored, thumb


def delete_analysis_files(analysis_id: str, settings: Settings) -> None:
    directory = settings.uploads_dir / analysis_id
    if directory.exists():
        for path in directory.iterdir():
            if path.is_file():
                path.unlink(missing_ok=True)
        directory.rmdir()
