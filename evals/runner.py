"""Run routing and skill-marketing generations with strict JSON output."""
from __future__ import annotations
import hashlib
import json
import html
from datetime import datetime, timezone
from pathlib import Path
from pydantic import BaseModel, ConfigDict
from evals.anthropic_client import AnthropicClient
from evals.config import JUDGE_MODEL, SEED, TARGET_MAX_TOKENS, TARGET_MODEL, TARGET_TEMPERATURE
from evals.prompt import build_prompt, load_package
from evals.schema import CandidateOutput, EvalRecord, SkillRun

class RouterDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    selected_skills: list[str]
    evaluation_type: str

CONFIG_HASH = hashlib.sha256(json.dumps({"target": TARGET_MODEL, "judge": JUDGE_MODEL, "temperature": TARGET_TEMPERATURE, "max_tokens": TARGET_MAX_TOKENS, "seed": SEED}, sort_keys=True).encode()).hexdigest()

def parse_candidate(raw: str) -> CandidateOutput | None:
    try:
        return CandidateOutput.model_validate_json(raw)
    except Exception:
        return None

def resolve(record: EvalRecord, client: AnthropicClient, catalog_path: Path = Path("evals/fixtures/router_catalog.json")) -> tuple[RouterDecision, str]:
    catalog = catalog_path.read_text(encoding="utf-8")
    system = "You are a test-only skill resolver. See only the catalog and request. Return JSON with selected_skills and evaluation_type. evaluation_type must be resolver_eval. Select no skill as an empty list.\n" + catalog
    completion = client.complete(system, record.user_request, RouterDecision.model_json_schema())
    decision = RouterDecision.model_validate_json(completion.text)
    if decision.evaluation_type != "resolver_eval":
        raise ValueError("router output must be labelled resolver_eval")
    return decision, completion.request_id

def run_record(record: EvalRecord, client: AnthropicClient, variant: str, generation: int, root_dir: Path = Path(".")) -> SkillRun:
    if record.suite == "routing":
        raise ValueError("routing uses resolve()")
    package = load_package() if variant == "candidate" else "You are a marketing assistant. Return JSON matching CandidateOutput."
    
    bundle = build_prompt(record, root_dir, skill_package=package)
    try:
        completion = client.complete(bundle.system, bundle.user, CandidateOutput.model_json_schema())
    except Exception as exc:
        raise RuntimeError(f"{record.id}/{variant}/{generation}: {exc}") from exc

    parsed = parse_candidate(completion.text)
    return SkillRun(
        record_id=record.id,
        variant=variant,
        generation=generation,
        parsed_output=parsed,
        raw_output=completion.text,
        model=completion.model,
        provider_request_id=completion.request_id,
        prompt_hash=bundle.prompt_hash,
        config_hash=CONFIG_HASH,
        input_tokens=completion.input_tokens,
        output_tokens=completion.output_tokens,
        cost_usd=completion.cost_usd,
        created_at=datetime.now(timezone.utc)
    )

def revise_for_checks(
    record: EvalRecord,
    client: AnthropicClient,
    prior: SkillRun,
    feedback: str,
    attempt: int,
    root_dir: Path = Path("."),
) -> SkillRun:
    """Ask the target model to repair deterministic failures without changing supported facts."""
    bundle = build_prompt(record, root_dir, skill_package=load_package())
    system = (
        bundle.system
        + "\nRepair every deterministic validation failure listed below. "
        "Do not ask a question; return action=deliver with the complete report and only supported commands. "
        "Keep the output in the CandidateOutput JSON contract."
    )
    previous = prior.parsed_output.model_dump_json() if prior.parsed_output else prior.raw_output
    user = (
        bundle.user
        + f"\n<revision_attempt>{attempt}</revision_attempt>"
        + f"\n<prior_output>{html.escape(previous)}</prior_output>"
        + f"\n<validation_feedback>{html.escape(feedback)}</validation_feedback>"
    )
    completion = client.complete(system, user, CandidateOutput.model_json_schema())
    return SkillRun(
        record_id=record.id,
        variant="candidate",
        generation=prior.generation,
        parsed_output=parse_candidate(completion.text),
        raw_output=completion.text,
        model=completion.model,
        provider_request_id=completion.request_id,
        prompt_hash=hashlib.sha256((system + "\0" + user).encode()).hexdigest(),
        config_hash=CONFIG_HASH,
        input_tokens=completion.input_tokens,
        output_tokens=completion.output_tokens,
        cost_usd=completion.cost_usd,
        created_at=datetime.now(timezone.utc),
    )