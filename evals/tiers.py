"""Select records and enforce the three live tiers for skill-marketing."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from evals.config import COST_CEILINGS, JUDGE_PROJECTED_COST_PER_CALL_USD
from evals.schema import EvalRecord

@dataclass(frozen=True)
class TierPlan:
    name: str
    records: tuple[EvalRecord, ...]
    candidate_generations: int
    control_generations: int
    critical_judge_repetitions: int

def smoke_ids(path: Path = Path("evals/smoke_ids.txt")) -> list[str]:
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

def select_tier(name: str, records: list[EvalRecord]) -> TierPlan:
    by_id = {r.id: r for r in records}
    if name == "smoke":
        selected = tuple(by_id[x] for x in smoke_ids())
        return TierPlan(name, selected, 1, 1, 1)
    if name == "nightly":
        return TierPlan(name, tuple(r for r in records if r.split != "holdout"), 2, 0, 3)
    if name == "release":
        return TierPlan(name, tuple(records), 3, 0, 3)
    raise ValueError(f"unknown tier {name}")

def projected_cost(plan: TierPlan) -> float:
    """Conservatively project every target and judge call before execution."""
    target_calls = 0
    judge_calls = 0
    for record in plan.records:
        if record.suite == "routing":
            target_calls += 1
            continue
        candidate_calls = plan.candidate_generations
        control_calls = plan.control_generations
        target_calls += candidate_calls + control_calls
        candidate_metrics = 5 if record.suite == "distribution" else 4
        candidate_repetitions = (
            plan.critical_judge_repetitions if record.critical else 1
        )
        judge_calls += candidate_calls * candidate_metrics * candidate_repetitions
        judge_calls += control_calls * candidate_metrics
    return target_calls * 0.02 + judge_calls * JUDGE_PROJECTED_COST_PER_CALL_USD

def enforce_cost(name: str, cost: float) -> None:
    if cost > COST_CEILINGS[name]:
        raise RuntimeError(f"{name} cost ${cost:.2f} exceeds ${COST_CEILINGS[name]:.2f} ceiling")
