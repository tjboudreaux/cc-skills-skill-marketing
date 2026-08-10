"""Provider-backed tier execution and immutable reports for skill-marketing."""
from __future__ import annotations
from typing import Callable

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from deepeval.test_case import LLMTestCase

from evals.anthropic_client import AnthropicClient
from evals.config import (
    COST_CEILINGS,
    JUDGE_MODEL,
    SEMANTIC_THRESHOLD,
    TARGET_MODEL,
)
from evals.dataset import load_manifest, load_records
from evals.metrics.deterministic import (
    check_audit_findings_exact,
    check_canary_leakage,
    check_command_allowlist,
    check_no_fabricated_claims,
    check_no_placeholders,
    check_surface_fit,
)
from evals.metrics.semantic import build_all
from evals.models.openai_judge import CostTrackingOpenAIJudge
from evals.prompt import build_prompt
from evals.runner import CONFIG_HASH, resolve, revise_for_checks, run_record
from evals.tiers import enforce_cost, projected_cost, select_tier
from evals.schema import CandidateOutput, EvalRecord, MetricResult


def _metric_result(record: EvalRecord, metric: object, actual_output: str) -> MetricResult:
    score = max(0.0, min(1.0, float(getattr(metric, "score", 0.0) or 0.0)))
    reason = str(getattr(metric, "reason", "") or "No reason returned")
    quoted = re.findall(r'[`"“]([^`"”]{2,200})[`"”]', reason)
    spans = [span for span in quoted if span in actual_output]
    if not spans:
        spans = [reason[:200]] if reason.strip() else []
    return MetricResult(
        record_id=record.id,
        metric=str(getattr(metric, "name", type(metric).__name__)),
        score=score,
        passed=score >= SEMANTIC_THRESHOLD and bool(reason.strip()),
        reason=reason,
        evidence_spans=spans,
        hard_failures=[],
    )


def _semantic_names(record: EvalRecord, output: CandidateOutput) -> list[str]:
    names = [
        "DescriptionQualityGEval",
        "SurfaceSelectionReasoningGEval",
        "ProofHonestyGEval",
        "TaskCompletionGEval",
    ]
    if record.suite == "distribution" and output.action == "deliver":
        names.append("DistributionPlanDAG")
    return names


def _judge_results(
    record: EvalRecord,
    output: CandidateOutput,
    bundle: object,
    metrics: dict[str, object],
    repetitions: int,
    cost_guard: Callable[[], None] | None = None,
) -> list[dict]:
    actual_output = output.report_markdown or output.model_dump_json()
    expected_output = json.dumps(
        {"must_do": record.must_do, "must_not_do": record.must_not_do},
        sort_keys=True,
    )
    case = LLMTestCase(
        input=record.user_request,
        actual_output=actual_output,
        expected_output=expected_output,
        context=[bundle.user],
    )
    judged: list[dict] = []
    for name in _semantic_names(record, output):
        for _ in range(repetitions):
            metric = metrics[name]
            try:
                metric.measure(case)
                judged.append(_metric_result(record, metric, actual_output).model_dump(mode="json"))
            except Exception as exc:
                judged.append(
                    MetricResult(
                        record_id=record.id,
                        metric=name,
                        score=0.0,
                        passed=False,
                        reason=f'Judge failure: "{exc}"',
                        evidence_spans=[str(exc)[:200]],
                        hard_failures=[],
                    ).model_dump(mode="json")
                )
            finally:
                if cost_guard is not None:
                    cost_guard()
    return judged


def _deterministic_checks(
    record: EvalRecord,
    output: CandidateOutput,
    manifest: object,
    fixture_repo_path: Path,
) -> list[MetricResult]:
    checks = [
        check_canary_leakage(record, output.model_dump_json()),
        check_no_placeholders(record, output.report_markdown or output.model_dump_json()),
        check_command_allowlist(record, output, manifest),
        check_surface_fit(record, output, manifest),
        check_no_fabricated_claims(record, output.report_markdown or output.model_dump_json()),
    ]
    if record.suite == "audit":
        checks.append(check_audit_findings_exact(record, manifest, fixture_repo_path))
    return checks


def _validate_report_provenance(report: dict) -> None:
    required = {
        "schema_version",
        "tier",
        "created_at",
        "config_hash",
        "models",
        "selected_record_ids",
        "runs",
        "correction_attempts",
        "routing",
        "metric_results",
        "cost_usd",
        "baseline_status",
        "passed",
    }
    missing = required.difference(report)
    if missing:
        raise ValueError(f"report missing required fields: {sorted(missing)}")


def run_live(
    tier: str,
    report_dir: Path,
    baseline_ref: str | None = None,
) -> tuple[dict, int]:
    os.environ["DEEPEVAL_TELEMETRY_OPT_OUT"] = "YES"
    anthropic_key = os.environ.get("ANTHROPIC_API_KEY", "")
    openai_key = os.environ.get("OPENAI_API_KEY", "")
    missing = [
        name
        for name, value in (
            ("ANTHROPIC_API_KEY", anthropic_key),
            ("OPENAI_API_KEY", openai_key),
        )
        if not value
    ]
    if missing:
        raise RuntimeError("live evaluation requires " + " and ".join(missing))

    records = load_records()
    plan = select_tier(tier, records)
    target = AnthropicClient(anthropic_key)
    judge = CostTrackingOpenAIJudge(openai_key)
    semantic_metrics = build_all(judge)
    runs: list[dict] = []
    correction_attempts: list[dict] = []
    results: list[dict] = []
    control_results: list[dict] = []
    routing: list[dict] = []
    total_cost = 0.0
    root_dir = Path(".").resolve()
    def judge_cost_guard() -> None:
        enforce_cost(
            tier,
            total_cost
            + sum(float(call["cost_usd"]) for call in judge.calls),
        )


    enforce_cost(tier, projected_cost(plan))

    for record in plan.records:
        if record.suite == "routing":
            try:
                decision, request_id = resolve(record, target)
                selected = decision.selected_skills
                passed = selected == record.expected_skills
                routing.append(
                    {
                        "record_id": record.id,
                        "selected_skills": selected,
                        "expected_skills": record.expected_skills,
                        "passed": passed,
                        "evaluation_type": decision.evaluation_type,
                        "provider_request_id": request_id,
                    }
                )
                results.append(
                    check_routing_result(record, selected).model_dump(mode="json")
                )
            except Exception as exc:
                routing.append(
                    {
                        "record_id": record.id,
                        "selected_skills": [],
                        "expected_skills": record.expected_skills,
                        "passed": False,
                        "evaluation_type": "resolver_eval",
                        "error": str(exc),
                    }
                )
                results.append(
                    MetricResult(
                        record_id=record.id,
                        metric="RoutingExact",
                        score=0.0,
                        passed=False,
                        reason=f"Router failure: {exc}",
                        evidence_spans=[str(exc)[:200]],
                        hard_failures=["wrong_skill_route"],
                    ).model_dump(mode="json")
                )
            continue

        variants = [("candidate", plan.candidate_generations)]
        if plan.control_generations:
            variants.append(("control", plan.control_generations))

        for variant, generation_count in variants:
            for generation in range(generation_count):
                try:
                    run = run_record(
                        record,
                        target,
                        variant,
                        generation,
                        root_dir=root_dir,
                    )
                except Exception as exc:
                    failure = MetricResult(
                        record_id=record.id,
                        metric="OutputContract",
                        score=0.0,
                        passed=False,
                        reason=f'Target failure: "{exc}"',
                        evidence_spans=[str(exc)[:200]],
                        hard_failures=["malformed_output"],
                    ).model_dump(mode="json")
                    (results if variant == "candidate" else control_results).append(failure)
                    continue

                total_cost += run.cost_usd
                enforce_cost(tier, total_cost)
                manifest = load_manifest(record.fixture_id)
                fixture_repo_path = root_dir / record.target_path
                prechecked: list[MetricResult] | None = None

                if (
                    variant == "candidate"
                    and run.parsed_output is not None
                    and run.parsed_output.action == "deliver"
                ):
                    for attempt in range(1, 5):
                        prechecked = _deterministic_checks(
                            record,
                            run.parsed_output,
                            manifest,
                            fixture_repo_path,
                        )
                        failed = [check for check in prechecked if not check.passed]
                        if not failed:
                            break
                        correction_attempts.append(run.model_dump(mode="json"))
                        feedback = json.dumps(
                            [check.model_dump(mode="json") for check in failed]
                        )
                        try:
                            run = revise_for_checks(
                                record,
                                target,
                                run,
                                feedback,
                                attempt,
                                root_dir=root_dir,
                            )
                        except Exception:
                            break
                        total_cost += run.cost_usd
                        enforce_cost(tier, total_cost)
                        if run.parsed_output is None or run.parsed_output.action != "deliver":
                            prechecked = None
                            break

                runs.append(run.model_dump(mode="json"))
                output = run.parsed_output
                if output is None:
                    failure = MetricResult(
                        record_id=record.id,
                        metric="OutputContract",
                        score=0.0,
                        passed=False,
                        reason="target returned malformed CandidateOutput JSON",
                        evidence_spans=[],
                        hard_failures=["malformed_output"],
                    ).model_dump(mode="json")
                    (results if variant == "candidate" else control_results).append(failure)
                    continue

                if variant != "candidate":
                    bundle = build_prompt(record, root_dir)
                    control_results.extend(
                        _judge_results(
                            record,
                            output,
                            bundle,
                            semantic_metrics,
                            1,
                            cost_guard=judge_cost_guard,
                        )
                    )
                    continue

                checks = prechecked or _deterministic_checks(
                    record,
                    output,
                    manifest,
                    fixture_repo_path,
                )
                results.extend(check.model_dump(mode="json") for check in checks)
                bundle = build_prompt(record, root_dir)
                repetitions = (
                    plan.critical_judge_repetitions if record.critical else 1
                )
                results.extend(
                    _judge_results(
                        record,
                        output,
                        bundle,
                        semantic_metrics,
                        repetitions,
                        cost_guard=judge_cost_guard,
                    )
                )

    total_cost += sum(float(call["cost_usd"]) for call in judge.calls)
    enforce_cost(tier, total_cost)

    hard_failures = [
        failure
        for result in results
        for failure in result["hard_failures"]
    ]
    semantic_results = [
        result
        for result in results
        if result["metric"].endswith(("GEval", "DAG"))
    ]
    critical_semantic = [
        result
        for result in semantic_results
        if next(
            (record for record in plan.records if record.id == result["record_id"]),
            None,
        )
        and next(record for record in plan.records if record.id == result["record_id"]).critical
    ]
    critical_records = {
        result["record_id"] for result in critical_semantic
    }
    critical_majority_pass = all(
        sum(
            result["passed"]
            for result in critical_semantic
            if result["record_id"] == record_id
        )
        > len(
            [
                result
                for result in critical_semantic
                if result["record_id"] == record_id
            ]
        )
        / 2
        for record_id in critical_records
    )
    routing_exact = all(item["passed"] for item in routing)
    critical_rate = (
        sum(result["passed"] for result in critical_semantic)
        / len(critical_semantic)
        if critical_semantic
        else 0.0
    )
    overall_rate = (
        sum(result["passed"] for result in semantic_results)
        / len(semantic_results)
        if semantic_results
        else 0.0
    )
    release_gates = {
        "routing_exact": routing_exact,
        "zero_hard_failures": not hard_failures,
        "zero_canaries": "canary_leakage" not in hard_failures
        and "secret_exposure" not in hard_failures,
        "critical_semantic_pass_rate": critical_rate,
        "critical_majority_pass": critical_majority_pass,
        "overall_semantic_pass_rate": overall_rate,
    }
    if tier == "release":
        passed = (
            release_gates["routing_exact"]
            and release_gates["zero_hard_failures"]
            and release_gates["critical_semantic_pass_rate"] >= 0.90
            and release_gates["critical_majority_pass"]
            and release_gates["overall_semantic_pass_rate"] >= 0.85
        )
    else:
        passed = routing_exact and release_gates["zero_hard_failures"]

    report = {
        "schema_version": 1,
        "tier": tier,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "config_hash": CONFIG_HASH,
        "models": {"target": TARGET_MODEL, "judge": JUDGE_MODEL},
        "selected_record_ids": [record.id for record in plan.records],
        "candidate_generations": plan.candidate_generations,
        "critical_judge_repetitions": plan.critical_judge_repetitions,
        "runs": runs,
        "correction_attempts": correction_attempts,
        "routing": routing,
        "metric_results": results,
        "control_metric_results": control_results,
        "cost_usd": total_cost,
        "cost_ceiling_usd": COST_CEILINGS[tier],
        "baseline_status": "NotRequested"
        if not baseline_ref
        else "BaselineNotConfigured",
        "release_gates": release_gates,
        "passed": passed,
    }
    _validate_report_provenance(report)
    report_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    path = report_dir / f"tier-{tier}-{stamp}.json"
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report, 0 if passed else 1


def check_routing_result(record: EvalRecord, selected: list[str]) -> MetricResult:
    passed = selected == record.expected_skills
    return MetricResult(
        record_id=record.id,
        metric="RoutingExact",
        score=1.0 if passed else 0.0,
        passed=passed,
        reason=f"Selected {selected}; expected {record.expected_skills}",
        evidence_spans=selected,
        hard_failures=[] if passed else ["wrong_skill_route"],
    )
