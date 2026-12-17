"""Anthropic Claude provider (official `anthropic` SDK, optional extra: `uv sync --extra anthropic`).

Only used when ACCESSPATH_LLM_PROVIDER=anthropic. Credentials are resolved by the SDK from the
environment (ANTHROPIC_API_KEY or an `ant auth login` profile); AccessPath never reads, stores
or logs the key itself. Each call is a paid API request.
"""

from __future__ import annotations

from accesspath.llm.base import LLMError, LLMResult

# USD per million tokens (input, output), Anthropic first-party list prices.
PRICES = {
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, model: str = "claude-opus-5-5") -> None:
        try:
            import anthropic
        except ImportError as exc:  # pragma: no cover - optional dependency
            raise LLMError("the 'anthropic' package is not installed; run `uv sync --extra anthropic`") from exc
        self._anthropic = anthropic
        self._client = anthropic.AsyncAnthropic(timeout=120.0)
        self.model = model

    async def complete(self, system: str, user: str, max_tokens: int = 4000, json_mode: bool = False) -> LLMResult:
        anthropic = self._anthropic
        try:
            response = await self._client.beta.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                system=system,
                messages=[{"role": "user", "content": user}],
                # On a safety decline the API re-runs the request on a fallback model it picks.
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
        except anthropic.AuthenticationError as exc:
            raise LLMError("Anthropic authentication failed (set ANTHROPIC_API_KEY or run `ant auth login`)") from exc
        except anthropic.RateLimitError as exc:
            raise LLMError("Anthropic rate limit reached") from exc
        except anthropic.APIStatusError as exc:
            raise LLMError(f"Anthropic API error {exc.status_code}") from exc
        except anthropic.APIConnectionError as exc:
            raise LLMError("could not reach the Anthropic API") from exc
        usage = response.usage
        in_tok, out_tok = usage.input_tokens or 0, usage.output_tokens or 0
        price = PRICES.get(response.model) or PRICES.get(self.model)
        cost = (in_tok * price[0] + out_tok * price[1]) / 1_000_000 if price else None
        if response.stop_reason == "refusal":
            return LLMResult(text="", provider=self.name, model=response.model, input_tokens=in_tok,
                             output_tokens=out_tok, cost_usd=cost, refused=True,
                             notes=["model declined the request"])
        text = "".join(block.text for block in response.content if block.type == "text")
        notes = []
        if response.stop_reason == "max_tokens":
            notes.append("response truncated at max_tokens")
        return LLMResult(text=text, provider=self.name, model=response.model, input_tokens=in_tok,
                         output_tokens=out_tok, cost_usd=cost, notes=notes)
