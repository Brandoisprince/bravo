"""Model access. Every agent call goes through `LLM.respond`, which records
token usage and cost and enforces the per-objective spending limit.

`AnthropicLLM` calls the Claude API. `ScriptedLLM` (tests) replays canned
responses so the whole pipeline can be exercised offline and for free.
`local.OllamaLLM` runs the same agents on a free local model (Ollama).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any, Callable

from .config import Settings
from .store import Store

# $ per million tokens: (input, output, cache read)
PRICES = {
    "claude-opus-5-5": (4.0, 20.0, 0.20),
    "claude-sonnet-5-5": (2.0, 10.0, 0.10),
    "claude-haiku-5-5": (0.10, 0.50, 0.01),
    "claude-fable-5-2": (8.0, 40.0, 0.20),
}
DEFAULT_PRICE = PRICES["claude-opus-5-5"]


class BudgetExceeded(RuntimeError):
    pass


def cost_of(model: str, usage: Any) -> tuple[int, int, int, float]:
    inp = int(getattr(usage, "input_tokens", 0) or 0)
    out = int(getattr(usage, "output_tokens", 0) or 0)
    cache_read = int(getattr(usage, "cache_read_input_tokens", 0) or 0)
    cache_write = int(getattr(usage, "cache_creation_input_tokens", 0) or 0)
    if not model.startswith("claude-"):
        return inp + cache_write, out, cache_read, 0.0  # local model: free
    pi, po, pc = PRICES.get(model, DEFAULT_PRICE)
    cost = ((inp + cache_write * 1.25) * pi + out * po + cache_read * pc) / 1e6
    return inp + cache_write, out, cache_read, cost


def text_of(response: Any) -> str:
    return "\n".join(b.text for b in response.content if getattr(b, "type", "") == "text").strip()


class LLM:
    """Base class: spend accounting + budget enforcement around `_call`."""

    server_tools = True  # Claude runs web search/fetch on its side

    def __init__(self, settings: Settings, store: Store):
        self.settings = settings
        self.store = store

    def respond(self, *, agent: str, oid: int | None, system: str, messages: list,
                tools: list | None = None, schema: dict | None = None) -> Any:
        if oid is not None and self.store.spend(oid) >= self.settings.max_usd_per_objective:
            raise BudgetExceeded(
                f"objective #{oid} reached its ${self.settings.max_usd_per_objective:.2f} limit")
        model = self.model_name(agent)
        response = self._call(agent=agent, model=model, system=system, messages=messages,
                              tools=tools or [], schema=schema)
        inp, out, cache_read, cost = cost_of(model, getattr(response, "usage", None))
        self.store.record_usage(oid, agent, model, inp, out, cache_read, cost)
        return response

    def model_name(self, agent: str) -> str:
        return self.settings.model_for(agent)

    def _call(self, **kw: Any) -> Any:  # pragma: no cover - abstract
        raise NotImplementedError


class AnthropicLLM(LLM):
    def __init__(self, settings: Settings, store: Store):
        super().__init__(settings, store)
        import anthropic  # imported lazily so tests never need credentials

        # Credentials: ANTHROPIC_API_KEY, or an `ant auth login` profile.
        self.client = anthropic.Anthropic(max_retries=3)

    def _call(self, *, agent: str, model: str, system: str, messages: list,
              tools: list, schema: dict | None) -> Any:
        output_config: dict[str, Any] = {"effort": self.settings.effort}
        if schema is not None:
            output_config["format"] = {"type": "json_schema", "schema": schema}
        kwargs: dict[str, Any] = dict(
            model=model,
            max_tokens=16000,
            system=system,
            messages=messages,
            thinking={"type": "adaptive"},
            output_config=output_config,
            cache_control={"type": "ephemeral"},
        )
        if tools:
            kwargs["tools"] = tools
        if self.settings.fallbacks.lower() not in ("off", "none", "0", "false"):
            # On a safety-classifier decline, the API re-runs the request on a
            # fallback model inside the same call instead of just stopping.
            return self.client.beta.messages.create(
                betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kwargs)
        return self.client.messages.create(**kwargs)


# ---------------------------------------------------------------- test double ----
def block_text(text: str) -> SimpleNamespace:
    return SimpleNamespace(type="text", text=text)


def block_tool(name: str, input: dict, id: str | None = None) -> SimpleNamespace:
    block_tool.n += 1  # type: ignore[attr-defined]
    return SimpleNamespace(type="tool_use", name=name, input=input, id=id or f"tu_{block_tool.n}")  # type: ignore[attr-defined]


block_tool.n = 0  # type: ignore[attr-defined]


def fake_response(*blocks: Any, stop: str | None = None) -> SimpleNamespace:
    has_tool = any(b.type == "tool_use" for b in blocks)
    return SimpleNamespace(
        content=list(blocks), stop_reason=stop or ("tool_use" if has_tool else "end_turn"),
        usage=SimpleNamespace(input_tokens=1000, output_tokens=200))


@dataclass
class ScriptedLLM(LLM):
    """Answers with a handler(agent, system, messages, tools, schema) -> response."""

    settings: Settings = None  # type: ignore[assignment]
    store: Store = None  # type: ignore[assignment]
    handler: Callable[..., Any] = None  # type: ignore[assignment]
    calls: list = field(default_factory=list)

    def _call(self, *, agent: str, model: str, system: str, messages: list,
              tools: list, schema: dict | None) -> Any:
        self.calls.append({"agent": agent, "messages": list(messages),
                           "tools": [t.get("name") for t in tools]})
        return self.handler(agent=agent, system=system, messages=messages,
                            tools=tools, schema=schema)
