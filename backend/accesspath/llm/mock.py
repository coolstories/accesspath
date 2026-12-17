"""Scripted provider for tests and offline demos. Clearly labelled 'mock' wherever it is used.

`responses` is either a list of canned texts (consumed in order) or a function
(system, user) -> text that answers based on the prompt.
"""

from __future__ import annotations

from typing import Callable

from accesspath.llm.base import LLMResult


class MockProvider:
    name = "mock"

    def __init__(self, responses: list[str] | Callable[[str, str], str], model: str = "mock-model") -> None:
        self._responses = responses if callable(responses) else list(responses)
        self.model = model
        self.calls: list[tuple[str, str]] = []

    async def complete(self, system: str, user: str, max_tokens: int = 4000, json_mode: bool = False) -> LLMResult:
        self.calls.append((system, user))
        if callable(self._responses):
            text = self._responses(system, user)
        else:
            text = self._responses.pop(0) if self._responses else ""
        return LLMResult(text=text, provider=self.name, model=self.model, input_tokens=len(user) // 4,
                         output_tokens=len(text) // 4, cost_usd=0.0)
