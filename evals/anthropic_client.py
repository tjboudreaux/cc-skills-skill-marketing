"""Pinned Anthropic call path with provider provenance for skill-marketing."""
from __future__ import annotations
import hashlib
from dataclasses import dataclass
import anthropic
from evals.config import TARGET_INPUT_USD_PER_MTOK, TARGET_OUTPUT_USD_PER_MTOK, TARGET_MAX_TOKENS, TARGET_MODEL

@dataclass(frozen=True)
class Completion:
    text: str
    request_id: str
    model: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    prompt_hash: str

class AnthropicClient:
    def __init__(self, api_key: str) -> None:
        if not api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is required for live evaluation")
        self.client = anthropic.Anthropic(api_key=api_key)

    def complete(self, system: str, user: str, schema: dict | None = None) -> Completion:
        prompt_hash = hashlib.sha256((system + "\0" + user).encode()).hexdigest()
        output_config = {"format": {"type": "json_schema", "schema": schema}} if schema else anthropic.omit
        raw = self.client.messages.with_raw_response.create(
            model=TARGET_MODEL,
            max_tokens=TARGET_MAX_TOKENS,
            output_config=output_config,
            system=system,
            messages=[{"role": "user", "content": user}]
        )
        message = raw.parse()
        if str(message.stop_reason) == "max_tokens":
            raise RuntimeError("target response was truncated at max_tokens")
        text = "".join(block.text for block in message.content if getattr(block, "type", None) == "text")
        inp = int(message.usage.input_tokens or 0)
        out = int(message.usage.output_tokens or 0)
        cost = (inp * TARGET_INPUT_USD_PER_MTOK + out * TARGET_OUTPUT_USD_PER_MTOK) / 1_000_000
        request_id = raw.headers.get("request-id") or raw.headers.get("x-request-id") or message.id
        return Completion(text, str(request_id), str(message.model), inp, out, cost, prompt_hash)
