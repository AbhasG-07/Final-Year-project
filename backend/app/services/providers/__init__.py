from __future__ import annotations

from ...config import Settings
from .base import ProviderError, VisionProvider
from .fixture import FixtureProvider
from .openai_compat import OpenAICompatibleProvider, OpenCodeGoProvider


def build_provider(settings: Settings) -> VisionProvider:
    provider = settings.provider.strip().lower()
    if provider == "opencode-go":
        return OpenCodeGoProvider(settings)
    if provider in ("openai", "openai-compatible"):
        return OpenAICompatibleProvider(settings)
    if provider == "fixture":
        if not settings.allow_fixture_mode:
            raise ProviderError(
                "Fixture mode is disabled. Set FABRICSPEC_ALLOW_FIXTURE_MODE=true to use "
                "demonstration fixtures explicitly.",
                code="fixture_disabled",
            )
        return FixtureProvider(settings.model or "fixture/demo")
    raise ProviderError(
        f"Unknown provider {settings.provider!r}. Use 'opencode-go', 'openai-compatible', or 'fixture'.",
        code="unknown_provider",
    )


__all__ = [
    "ProviderError",
    "VisionProvider",
    "FixtureProvider",
    "OpenCodeGoProvider",
    "OpenAICompatibleProvider",
    "build_provider",
]
