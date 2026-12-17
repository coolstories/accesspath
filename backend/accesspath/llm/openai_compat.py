"""Local model provider over an OpenAI-compatible chat endpoint (e.g. Ollama at 127.0.0.1:11434/v1).

Intended for free, offline use with locally hosted models. No API key is sent.
"""

from __future__ import annotations

import httpx

from accesspath.llm.base import LLMError, LLMResult


class OpenAICompatibleProvider:
    name = "openai-compatible"

    def __init__(self, model: str, base_url: str) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")

    async def complete(self, system: str, user: str, max_tokens: int = 4000, json_mode: bool = False) -> LLMResult:
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "max_tokens": max_tokens,
            "stream": False,
        }
        try:
            async with httpx.AsyncClient(timeout=300) as client:
                resp = await client.post(f"{self.base_url}/chat/completions", json=payload)
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPError as exc:
            raise LLMError(f"local model request failed: {exc.__class__.__name__}") from exc
        try:
            text = data["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError("unexpected response shape from local model") from exc
        usage = data.get("usage") or {}
        return LLMResult(text=text, provider=self.name, model=self.model,
                         input_tokens=int(usage.get("prompt_tokens") or 0),
                         output_tokens=int(usage.get("completion_tokens") or 0), cost_usd=0.0)
