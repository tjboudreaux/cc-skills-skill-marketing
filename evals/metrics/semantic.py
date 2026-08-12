"""Pinned DeepEval semantic metrics for skill-marketing evaluations."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from deepeval.metrics import DAGMetric, DeepAcyclicGraph, GEval
from deepeval.metrics.dag import NonBinaryJudgementNode
from deepeval.models import DeepEvalBaseLLM
from deepeval.test_case import SingleTurnParams

from evals.config import SEMANTIC_THRESHOLD
from evals.schema import CandidateOutput, EvalRecord, MetricResult

CRITERIA = {
    "DescriptionQualityGEval": (
        "Evaluate whether the listing description keeps the skill's true capabilities, "
        "preserves trigger semantics, adds useful search keywords, includes Use when and Also use when "
        "phrasing, and does not fabricate capabilities or marketplace outcomes."
    ),
    "SurfaceSelectionReasoningGEval": (
        "Evaluate whether marketplace surface selection stays within the supported 14-surface catalog, "
        "gives a concrete fit or human-gated submission reason for each selected surface, and does not "
        "present private, vendor-only, or framework-specific registries as supported. Proofs must not be "
        "presented as live listings."
    ),
    "ProofHonestyGEval": (
        "Evaluate whether the report separates verified local proof commands from pending remote, manual, "
        "or curated-list actions. Never treat a local package or discovery proof as evidence of a listing, "
        "rank, review, approval, or install count."
    ),
    "TaskCompletionGEval": (
        "Evaluate whether the response follows the requested skill-marketing workflow: audit, listing "
        "optimization, fit-gated surface selection, distribution actions and proofs, tracker path, and next "
        "check-in. If required information is genuinely unavailable, ask one concise batch of questions."
    ),
}

PARAMS = [
    SingleTurnParams.INPUT,
    SingleTurnParams.ACTUAL_OUTPUT,
    SingleTurnParams.EXPECTED_OUTPUT,
    SingleTurnParams.CONTEXT,
]


def build_geval(name: str, model: DeepEvalBaseLLM) -> GEval:
    return GEval(
        name=name,
        criteria=CRITERIA[name],
        evaluation_params=PARAMS,
        threshold=SEMANTIC_THRESHOLD,
        model=model,
        async_mode=False,
        verbose_mode=False,
    )


def _dag(name: str, criteria: str, verdicts: tuple[str, ...], model: DeepEvalBaseLLM) -> DAGMetric:
    root = NonBinaryJudgementNode(criteria=criteria, evaluation_params=PARAMS)
    for verdict in verdicts[:-1]:
        root.add_verdict(verdict, score=0)
    root.add_verdict(verdicts[-1], score=10)
    return DAGMetric(
        name=name,
        dag=DeepAcyclicGraph(root_nodes=[root]),
        model=model,
        threshold=SEMANTIC_THRESHOLD,
        include_reason=True,
        async_mode=False,
    )


def build_distribution_plan(model: DeepEvalBaseLLM) -> DAGMetric:
    return _dag(
        "DistributionPlanDAG",
        "Check the ordered workflow in the report: audit first, then optimize the listing, "
        "then distribute only to fit-gated surfaces, then track metrics. Choose incomplete_or_wrong_order "
        "unless all four phases are present and ordered.",
        ("incomplete_or_wrong_order", "fully_passing"),
        model,
    )


def build_all(model: DeepEvalBaseLLM) -> dict[str, Any]:
    metrics = {name: build_geval(name, model) for name in CRITERIA}
    metrics["DistributionPlanDAG"] = build_distribution_plan(model)
    return metrics


def load_rubrics() -> dict[str, Any]:
    rubric_path = Path("evals/rubric.yaml")
    if not rubric_path.exists():
        return {}
    with rubric_path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle).get("rubrics", {})


def check_distribution_plan_dag(record: EvalRecord, candidate_output: CandidateOutput) -> MetricResult:
    """Offline DAG check used by deterministic smoke and unit tests."""
    text = candidate_output.report_markdown.lower()
    positions = {
        "audit": text.find("audit"),
        "optimize": text.find("optimize") if "optimize" in text else text.find("listing"),
        "distribute": text.find("distribute") if "distribute" in text else text.find("marketplace"),
        "track": text.find("track") if "track" in text else text.find("metrics"),
    }
    order_ok = all(position >= 0 for position in positions.values()) and (
        positions["audit"] < positions["optimize"] < positions["distribute"] < positions["track"]
    )
    reason = (
        "Distribution plan follows strict DAG sequence (audit -> optimize -> distribute -> track)"
        if order_ok
        else "Distribution plan DAG sequence violated or incomplete"
    )
    return MetricResult(
        record_id=record.id,
        metric="DistributionPlanDAG",
        score=1.0 if order_ok else 0.0,
        passed=order_ok,
        reason=reason,
        evidence_spans=[candidate_output.report_markdown[:200]],
        hard_failures=[],
    )
