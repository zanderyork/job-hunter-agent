from __future__ import annotations

import json
from typing import Any

from anthropic import Anthropic
from tenacity import retry, stop_after_attempt, wait_exponential

from .config import anthropic_api_key


class LLM:
    """Thin wrapper. One call site for all model invocations so we can
    swap models, add caching, or stub for tests in one place."""

    def __init__(self) -> None:
        self._client = Anthropic(api_key=anthropic_api_key())

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    def json_call(
        self,
        model: str,
        system: str,
        user: str,
        max_tokens: int = 1024,
    ) -> dict[str, Any]:
        """Call the model and parse a single JSON object from the response.
        The system prompt should instruct the model to respond with JSON only."""
        resp = self._client.messages.create(
            model=model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        text = "".join(block.text for block in resp.content if block.type == "text").strip()
        if text.startswith("```"):
            text = text.strip("`")
            text = text.split("\n", 1)[1] if "\n" in text else text
            if text.endswith("```"):
                text = text[:-3]
        return json.loads(text)

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    def text_call(self, model: str, system: str, user: str, max_tokens: int = 2048) -> str:
        resp = self._client.messages.create(
            model=model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return "".join(block.text for block in resp.content if block.type == "text").strip()
