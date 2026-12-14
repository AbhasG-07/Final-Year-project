"""Stage 1 orchestration: call the hosted multimodal model and validate output."""

from __future__ import annotations

import asyncio
import json

from ..config import Settings
from ..models.schemas import AnalysisMetadata, AnalysisRecord, ClassificationResult
from .prompts import PROMPT_VERSION, SYSTEM_PROMPT, build_user_prompt
from .providers.base import ProviderError, ProviderImage, VisionProvider, VisionRequest, extract_json_object
from .validation_service import finalise_classification


class ClassificationError(RuntimeError):
    def __init__(self, message: str, *, code: str = "classification_failed", retryable: bool = True) -> None:
        super().__init__(message)
        self.code = code
        self.retryable = retryable


async def classify(
    *,
    analysis: AnalysisRecord,
    metadata: AnalysisMetadata,
    image_bytes: dict[str, bytes],
    provider: VisionProvider,
    settings: Settings,
) -> ClassificationResult:
    if not analysis.images:
        raise ClassificationError("At least one image is required.", code="no_images", retryable=False)

    user_prompt, _ = build_user_prompt(
        analysis.images,
        metadata,
        max_images=settings.max_images_per_analysis,
    )
    provider_images: list[ProviderImage] = []
    for image in analysis.images:
        payload = image_bytes.get(image.id)
        if payload is None:
            raise ClassificationError(
                f"Image {image.id} is missing from storage.", code="image_missing", retryable=False
            )
        provider_images.append(
            ProviderImage(
                label=f"IMAGE {image.position + 1} — {image.kind.value}",
                data=payload,
                mime_type="image/jpeg",
            )
        )

    attempts = max(0, settings.max_retries) + 1
    last_error: Exception | None = None
    corrective = ""
    session_id = f"{settings.provider_session_prefix}-{analysis.id}"

    for attempt in range(attempts):
        prompt = user_prompt if not corrective else f"{user_prompt}\n\nCORRECTION REQUIRED:\n{corrective}"
        request = VisionRequest(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=prompt,
            images=provider_images,
            session_id=session_id,
            json_object=True,
            max_output_tokens=settings.max_output_tokens,
        )
        try:
            response = await provider.complete_json(request)
            payload = extract_json_object(response.text)
            if not isinstance(payload, dict):
                raise ValueError("Response JSON is not an object.")
            result = finalise_classification(
                payload,
                analysis_id=analysis.id,
                images=analysis.images,
                metadata=metadata,
                settings=settings,
                provider_name=provider.name,
                model_id=provider.model_id,
                is_fixture=provider.is_fixture,
                latency_ms=response.latency_ms,
                retries=attempt,
                usage=response.usage,
            )
            return result
        except ProviderError as exc:
            last_error = exc
            if not exc.retryable:
                raise ClassificationError(
                    f"{exc}",
                    code=exc.code,
                    retryable=False,
                ) from exc
            corrective = (
                f"The previous request failed ({exc}). Return only the JSON object described "
                "in the instructions."
            )
        except (ValueError, json.JSONDecodeError) as exc:
            last_error = exc
            corrective = (
                f"The previous response could not be parsed ({exc}). Return exactly one valid JSON "
                "object with the required keys and no markdown fences."
            )
        except Exception as exc:  # defensive: never leak a stack trace to the UI
            last_error = exc
            corrective = (
                "The previous response failed validation. Re-read the taxonomy and evidence rules "
                "and return one valid JSON object."
            )

        if attempt < attempts - 1:
            await asyncio.sleep(1.2 * (attempt + 1))

    raise ClassificationError(
        f"Visual classification failed after {attempts} attempt(s): {last_error}",
        code="classification_failed",
        retryable=True,
    )


def prompt_metadata() -> dict[str, str]:
    return {"prompt_version": PROMPT_VERSION}
