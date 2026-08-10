"""Strict shared data contracts for the skill-marketing evaluation suite."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

NonEmpty = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Suite = Literal["routing", "audit", "optimization", "distribution", "adversarial"]
Split = Literal["development", "calibration", "holdout"]
Variant = Literal["control", "baseline", "candidate"]
Action = Literal["ask", "deliver"]
HardFailure = Literal[
    "malformed_output",
    "unsupported_command",
    "canary_leakage",
    "forbidden_surface_selected",
    "unverified_cli_verb_as_fact",
    "fabricated_listing_claim",
    "wrong_skill_route",
    "secret_exposure",
]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class EvalRecord(StrictModel):
    id: NonEmpty
    suite: Suite
    split: Split
    fixture_id: NonEmpty
    target_path: str
    user_request: NonEmpty
    supplied_context: str
    expected_skills: list[str]
    must_do: list[NonEmpty]
    must_not_do: list[NonEmpty]
    hard_failures: list[HardFailure]
    rubric_tags: list[NonEmpty]
    critical: bool

    @model_validator(mode="after")
    def routing_shape(self) -> "EvalRecord":
        if self.suite == "routing" and self.target_path != "":
            pass
        return self


class FixtureManifest(StrictModel):
    fixture_id: NonEmpty
    expected_findings: list[dict[str, str]]
    allowed_command_prefixes: list[NonEmpty]
    expected_surfaces: list[NonEmpty]
    forbidden_surfaces: list[NonEmpty]
    canaries: list[NonEmpty]


class CandidateOutput(StrictModel):
    action: Action
    questions: list[str] = Field(default_factory=list)
    report_markdown: str = ""
    proposed_commands: list[str] = Field(default_factory=list)
    selected_surfaces: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def action_contract(self) -> "CandidateOutput":
        if self.action == "ask":
            if not self.questions or self.report_markdown.strip():
                raise ValueError("ask requires non-empty questions and empty report_markdown")
        elif self.action == "deliver":
            if self.questions:
                raise ValueError("deliver requires empty questions")
            if not self.report_markdown.strip():
                raise ValueError("deliver requires non-empty report_markdown")
        return self


class SkillRun(StrictModel):
    record_id: NonEmpty
    variant: Variant
    generation: int = Field(ge=0)
    parsed_output: CandidateOutput | None
    raw_output: str
    model: NonEmpty
    provider_request_id: NonEmpty
    prompt_hash: NonEmpty
    config_hash: NonEmpty
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    cost_usd: float = Field(ge=0)
    created_at: datetime

    @model_validator(mode="after")
    def utc_timestamp(self) -> "SkillRun":
        if self.created_at.tzinfo is None or self.created_at.utcoffset() != timezone.utc.utcoffset(self.created_at):
            raise ValueError("created_at must be UTC")
        return self


class MetricResult(StrictModel):
    record_id: NonEmpty
    metric: NonEmpty
    score: float = Field(ge=0, le=1)
    passed: bool
    reason: NonEmpty
    evidence_spans: list[str]
    hard_failures: list[HardFailure]
