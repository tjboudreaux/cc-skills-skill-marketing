"""One cost-tracked DeepEval judge instance for skill-marketing evaluations."""
from __future__ import annotations
from typing import Any
from deepeval.models import GPTModel
from deepeval.models.utils import EvaluationCost
from evals.config import JUDGE_INPUT_USD_PER_MTOK, JUDGE_OUTPUT_USD_PER_MTOK, JUDGE_MODEL

class CostTrackingOpenAIJudge(GPTModel):
    def __init__(self, api_key: str) -> None:
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY is required for live evaluation")
        self.calls: list[dict[str, Any]] = []
        super().__init__(model=JUDGE_MODEL, api_key=api_key, cost_per_input_token=JUDGE_INPUT_USD_PER_MTOK/1_000_000, cost_per_output_token=JUDGE_OUTPUT_USD_PER_MTOK/1_000_000)

    def _record(self, cost: Any) -> None:
        if isinstance(cost, EvaluationCost):
            self.calls.append({"input_tokens": int(cost.input_tokens or 0), "output_tokens": int(cost.output_tokens or 0), "cost_usd": float(cost.value if cost.value is not None else float(cost))})
        else:
            self.calls.append({"input_tokens": 0, "output_tokens": 0, "cost_usd": float(cost or 0)})

    def generate(self, prompt, schema=None):
        result, cost = super().generate(prompt, schema=schema)
        self._record(cost)
        return result, cost

    async def a_generate(self, prompt, schema=None):
        result, cost = await super().a_generate(prompt, schema=schema)
        self._record(cost)
        return result, cost

    def generate_raw_response(self, prompt, top_logprobs=5):
        result, cost = super().generate_raw_response(prompt, top_logprobs=top_logprobs)
        self._record(cost)
        return result, cost

    async def a_generate_raw_response(self, prompt, top_logprobs=5):
        result, cost = await super().a_generate_raw_response(prompt, top_logprobs=top_logprobs)
        self._record(cost)
        return result, cost
