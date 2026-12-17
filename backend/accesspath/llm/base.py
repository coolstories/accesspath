"""Provider-independent LLM interface.

AI is a required component of AccessPath's exploration pipeline: it proposes user workflows,
alternative targets and routes, and repair choices. It never decides what is true: every
proposal is validated against closed schemas and executed by the deterministic engine under the
same interaction policies, and findings come only from deterministic verification.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class LLMResult:
    text: str
    provider: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float | None = None  # None when unknown (e.g. local models)
    refused: bool = False
    notes: list[str] = field(default_factory=list)
    cached: bool = False
    latency_s: float = 0.0


class LLMError(Exception):
    pass


class LLMProvider(Protocol):
    name: str
    model: str

    async def complete(self, system: str, user: str, max_tokens: int = 4000, json_mode: bool = False) -> LLMResult: ...


def get_provider(name: str | None = None, model: str | None = None, base_url: str | None = None) -> LLMProvider | None:
    """Build the configured provider, or None if no LLM is configured."""
    from accesspath.config import DEFAULT_OPENROUTER_MODEL, get_settings

    settings = get_settings()
    name = (name or settings.llm_provider or "none").lower()
    model = model or settings.llm_model
    base_url = base_url or settings.llm_base_url
    if name in {"", "none"}:
        return None
    if name == "openrouter":
        from accesspath.llm.openrouter import OpenRouterProvider

        return OpenRouterProvider(model=model or DEFAULT_OPENROUTER_MODEL)
    if name == "anthropic":
        from accesspath.llm.anthropic_provider import AnthropicProvider

        return AnthropicProvider(model=model or "claude-opus-5-5")
    if name in {"ollama", "openai-compatible"}:
        from accesspath.llm.openai_compat import OpenAICompatibleProvider

        return OpenAICompatibleProvider(model=model or "llama2", base_url=base_url or "http://127.0.0.1:11434/v1")
    raise LLMError(f"unknown LLM provider {name!r}")
