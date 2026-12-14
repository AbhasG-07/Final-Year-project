"""OpenAI-compatible chat-completions provider implementations."""

from __future__ import annotations

import base64
import time
from typing import Any

import httpx

from ...config import Settings
from .base import ProviderError, VisionProvider, VisionRequest, VisionResponse


class _OpenAICompatibleProvider(VisionProvider):
    """Shared transport for Chat Completions APIs that accept image parts."""

    def __init__(self, settings: Settings, *, base_url: str, api_key: str, model_id: str) -> None:
        self.settings = settings
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model_id = model_id
        self._client: httpx.AsyncClient | None = None

    def _headers(self, session_id: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.api_key}"}

    def _url(self) -> str:
        return f"{self.base_url}/chat/completions"

    async def _client_or_create(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(self.settings.request_timeout_s, connect=20.0),
                follow_redirects=True,
            )
        return self._client

    def _messages(self, request: VisionRequest) -> list[dict[str, Any]]:
        content: list[dict[str, Any]] = [{"type": "text", "text": request.user_prompt}]
        for image in request.images:
            encoded = base64.b64encode(image.data).decode("ascii")
            content.append(
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:{image.mime_type};base64,{encoded}"},
                }
            )
        return [
            {"role": "system", "content": request.system_prompt},
            {"role": "user", "content": content},
        ]

    async def _post(self, payload: dict[str, Any], session_id: str) -> dict[str, Any]:
        client = await self._client_or_create()
        started = time.perf_counter()
        try:
            response = await client.post(self._url(), headers=self._headers(session_id), json=payload)
        except httpx.TimeoutException as exc:
            raise ProviderError(
                f"{self.name} timed out after {self.settings.request_timeout_s}s.",
                retryable=True,
                code="timeout",
            ) from exc
        except httpx.HTTPError as exc:
            raise ProviderError(
                f"{self.name} could not be reached: {exc}",
                retryable=True,
                code="network_error",
            ) from exc

        elapsed_ms = int((time.perf_counter() - started) * 1000)
        if response.status_code >= 400:
            detail = self._error_detail(response)
            retryable = response.status_code == 429 or response.status_code >= 500
            code = {
                401: "invalid_credentials",
                402: "insufficient_balance",
                403: "forbidden",
                404: "model_not_found",
                429: "rate_limited",
            }.get(response.status_code, "provider_http_error")
            raise ProviderError(
                f"{self.name} returned HTTP {response.status_code}: {detail}",
                retryable=retryable,
                status_code=response.status_code,
                code=code,
            )
        try:
            body = response.json()
        except ValueError as exc:
            raise ProviderError(
                f"{self.name} returned a non-JSON response.",
                retryable=True,
                code="invalid_response",
            ) from exc
        body.setdefault("_fabric_spec_latency_ms", elapsed_ms)
        return body

    @staticmethod
    def _error_detail(response: httpx.Response) -> str:
        try:
            data = response.json()
        except ValueError:
            return response.text[:400] or "no response body"
        if isinstance(data, dict):
            error = data.get("error")
            if isinstance(error, dict) and error.get("message"):
                return str(error["message"])[:500]
            if isinstance(error, str):
                return error[:500]
            if data.get("message"):
                return str(data["message"])[:500]
        return str(data)[:500]

    @staticmethod
    def _content_text(body: dict[str, Any]) -> str:
        try:
            choice = body["choices"][0]
            message = choice.get("message", {})
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError(
                "Provider response did not contain a chat completion.",
                retryable=True,
                code="invalid_response",
            ) from exc
        content = message.get("content")
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts = [
                part.get("text", "")
                for part in content
                if isinstance(part, dict) and part.get("type") in ("text", "output_text")
            ]
            text = "\n".join(p for p in parts if p)
            if text:
                return text
        refusal = message.get("refusal")
        if refusal:
            raise ProviderError(f"The model refused the request: {refusal}", code="refusal")
        raise ProviderError(
            "The model returned an empty response.",
            retryable=True,
            code="empty_response",
        )

    @staticmethod
    def _usage(body: dict[str, Any]) -> dict[str, Any]:
        usage = body.get("usage") or {}
        result: dict[str, Any] = {
            "input_tokens": usage.get("prompt_tokens"),
            "output_tokens": usage.get("completion_tokens"),
            "total_tokens": usage.get("total_tokens"),
        }
        opencode = usage.get("opencode") if isinstance(usage, dict) else None
        if isinstance(opencode, dict):
            result["cost_usd"] = opencode.get("list_cost", usage.get("cost"))
            result["billing_source"] = opencode.get("billing_source")
            result["allowance_usd"] = opencode.get("allowance")
        return {k: v for k, v in result.items() if v is not None}

    async def complete_json(self, request: VisionRequest) -> VisionResponse:
        payload: dict[str, Any] = {
            "model": self.model_id,
            "messages": self._messages(request),
            "max_tokens": request.max_output_tokens,
            "temperature": 0.1,
        }
        if request.json_object:
            payload["response_format"] = {"type": "json_object"}
        started = time.perf_counter()
        body = await self._post(payload, request.session_id)
        text = self._content_text(body)
        return VisionResponse(
            text=text,
            provider=self.name,
            model_id=self.model_id,
            latency_ms=int((time.perf_counter() - started) * 1000),
            usage=self._usage(body),
        )

    async def complete_text(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        session_id: str,
        max_output_tokens: int = 700,
    ) -> VisionResponse:
        payload = {
            "model": self.model_id,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "max_tokens": max_output_tokens,
            "temperature": 0.2,
        }
        started = time.perf_counter()
        body = await self._post(payload, session_id)
        return VisionResponse(
            text=self._content_text(body),
            provider=self.name,
            model_id=self.model_id,
            latency_ms=int((time.perf_counter() - started) * 1000),
            usage=self._usage(body),
        )

    async def aclose(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None


class OpenCodeGoProvider(_OpenAICompatibleProvider):
    """OpenCode Go inference endpoint.

    Go expects a stable conversation identifier and a truthful client user
    agent. The endpoint is documented for coding-agent traffic; using it from a
    non-coding application is a deployment consideration, not a technical
    guarantee. See docs/ARCHITECTURE.md.
    """

    name = "opencode-go"

    def __init__(self, settings: Settings) -> None:
        super().__init__(
            settings,
            base_url=f"{settings.opencode_base_url.rstrip('/')}/openai/v1",
            api_key=settings.opencode_api_key,
            model_id=settings.model,
        )

    def _headers(self, session_id: str) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "User-Agent": "FabricSpec/0.1 (textile-specification-demo)",
            "x-opencode-session": session_id,
        }


class OpenAICompatibleProvider(_OpenAICompatibleProvider):
    name = "openai-compatible"

    def __init__(self, settings: Settings) -> None:
        super().__init__(
            settings,
            base_url=f"{settings.openai_base_url.rstrip('/')}",
            api_key=settings.openai_api_key,
            model_id=settings.model,
        )
