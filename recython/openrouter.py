"""A small OpenRouter client that cannot spend more than it was told to.

Before each request the worst possible price is reserved. If that would cross the limit,
the request is never sent. Afterwards the reservation is replaced by the billed cost.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Protocol

BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "openai/gpt-6-luna"
RETRYABLE = {408, 429, 500, 502, 503, 529}


class OpenRouterError(Exception):
    """The request failed in a way that retrying will not fix."""


class BudgetExceeded(Exception):
    """Sending the next request could cross the spending limit."""


@dataclass(frozen=True, slots=True)
class Price:
    """US dollars per token."""

    prompt: float
    completion: float


@dataclass(slots=True)
class Budget:
    """A hard spending limit in US dollars."""

    limit: float
    spent: float = 0.0

    def reserve(self, worst_case: float) -> None:
        """Refuse a request that might not fit, otherwise assume it costs the maximum."""
        if self.spent + worst_case > self.limit:
            raise BudgetExceeded(
                f"next request could cost ${worst_case:.4f}, but only ${self.limit - self.spent:.4f} is left"
            )
        self.spent += worst_case

    def settle(self, reserved: float, actual: float) -> None:
        """Swap a reservation for what was really billed."""
        self.spent += actual - reserved


@dataclass(frozen=True, slots=True)
class Reply:
    """What the model said and what it cost."""

    text: str
    cost: float
    prompt_tokens: int
    completion_tokens: int


class Bot(Protocol):
    """Anything that can answer a prompt. Tests use a scripted one."""

    def ask(self, system: str, user: str) -> Reply:
        """Answer one self-contained request."""


@dataclass(slots=True)
class OpenRouterBot:
    """Talks to one model on OpenRouter, within a budget."""

    model: str
    budget: Budget
    effort: str = "medium"
    max_tokens: int = 24_000
    api_key: str = field(default_factory=lambda: os.environ.get("OPENROUTER_API_KEY", ""), repr=False)
    _price: Price | None = None

    def ask(self, system: str, user: str) -> Reply:
        """Send one request, retrying failures that are likely to be temporary."""
        if not self.api_key:
            raise OpenRouterError("OPENROUTER_API_KEY is not set")
        self._price = self._price or fetch_price(self.model)
        # A token is at least one byte, so the byte count is a safe upper bound.
        most_prompt_tokens = len((system + user).encode()) + 100
        worst_case = most_prompt_tokens * self._price.prompt + self.max_tokens * self._price.completion
        body = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "max_tokens": self.max_tokens,
            "reasoning": {"effort": self.effort},
            "usage": {"include": True},
            # Without this, routing could pick a provider that costs more than we reserved.
            "provider": {"max_price": {"prompt": self._price.prompt * 1e6, "completion": self._price.completion * 1e6}},
        }
        self.budget.reserve(worst_case)
        data = self._post(body, worst_case)
        usage = data.get("usage") or {}
        cost = float(usage.get("cost", worst_case))
        self.budget.settle(worst_case, cost)
        choice = data["choices"][0]
        return Reply(
            text=choice["message"].get("content") or "",
            cost=cost,
            prompt_tokens=int(usage.get("prompt_tokens", 0)),
            completion_tokens=int(usage.get("completion_tokens", 0)),
        )

    def _post(self, body: dict[str, Any], reserved: float, attempts: int = 3) -> dict[str, Any]:
        request = urllib.request.Request(
            f"{BASE_URL}/chat/completions",
            data=json.dumps(body).encode(),
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
        )
        for attempt in range(1, attempts + 1):
            try:
                with urllib.request.urlopen(request, timeout=600) as response:
                    data: dict[str, Any] = json.load(response)
                if "choices" in data:
                    return data
                error = data.get("error") or {}
                status, message = int(error.get("code") or 0), str(error.get("message"))
            except urllib.error.HTTPError as failure:
                status, message = failure.code, failure.read().decode(errors="replace")[:500]
            except (OSError, ValueError) as failure:
                # The connection died after sending, so we may have been billed. Keep the reservation.
                raise OpenRouterError(f"no usable answer: {failure}") from failure
            if status not in RETRYABLE or attempt == attempts:
                self.budget.settle(reserved, 0.0)
                raise OpenRouterError(f"HTTP {status}: {message}")
            time.sleep(2**attempt)
        raise AssertionError("unreachable")


def fetch_price(model: str) -> Price:
    """Look up the current price; the model list needs no API key."""
    try:
        with urllib.request.urlopen(f"{BASE_URL}/models", timeout=60) as response:
            models = json.load(response)["data"]
    except (OSError, ValueError, KeyError) as failure:
        raise OpenRouterError(f"cannot fetch the price list: {failure}") from failure
    for entry in models:
        if entry["id"] == model:
            pricing = entry["pricing"]
            prompt = max(float(pricing["prompt"]), float(pricing.get("input_cache_write") or 0))
            return Price(prompt, float(pricing["completion"]))
    raise OpenRouterError(f"OpenRouter has no model called {model!r}")
