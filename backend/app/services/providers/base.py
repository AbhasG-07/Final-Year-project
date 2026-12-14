"""Provider abstraction.

The application talks to a *vision-language provider*, not directly to a
vendor. Swapping OpenCode Go for the OpenAI API, a local vLLM server, or a
future fine-tuned model means implementing this protocol only.
"""

from __future__ import annotations

import abc
import json
from dataclasses import dataclass, field
from typing import Any


class ProviderError(RuntimeError):
    def __init__(
        self,
        message: str,
        *,
        retryable: bool = False,
        status_code: int | None = None,
        code: str = "provider_error",
    ) -> None:
        super().__init__(message)
        self.retryable = retryable
        self.status_code = status_code
        self.code = code


@dataclass
class ProviderImage:
    label: str
    data: bytes
    mime_type: str = "image/jpeg"


@dataclass
class VisionRequest:
    system_prompt: str
    user_prompt: str
    images: list[ProviderImage]
    session_id: str
    json_object: bool = True
    max_output_tokens: int = 6000


@dataclass
class VisionResponse:
    text: str
    provider: str
    model_id: str
    latency_ms: int
    retries: int = 0
    usage: dict[str, Any] = field(default_factory=dict)


class VisionProvider(abc.ABC):
    name: str
    model_id: str
    is_fixture: bool = False

    @abc.abstractmethod
    async def complete_json(self, request: VisionRequest) -> VisionResponse:
        """Return a JSON object encoded as text."""

    @abc.abstractmethod
    async def complete_text(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        session_id: str,
        max_output_tokens: int = 700,
    ) -> VisionResponse:
        """Return free prose. Used only for report narrative, never for rules."""

    async def health(self) -> tuple[bool, str]:
        return True, "Provider is configured. A model call is attempted only during analysis."


def extract_json_object(text: str) -> dict[str, Any]:
    """Parse a JSON object from a model response, tolerating code fences."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:]
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end < start:
        raise ValueError("No JSON object found in the model response.")
    candidate = cleaned[start : end + 1]
    value = json.loads(candidate)
    if not isinstance(value, dict):
        raise ValueError("The model returned JSON that is not an object.")
    return value
