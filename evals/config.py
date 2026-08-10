"""Immutable settings for live and offline evaluations of skill-marketing."""
from pathlib import Path
from typing import Final

CANDIDATE_SKILL_PATH: Final[Path] = Path("skills/skill-marketing/SKILL.md")
REFERENCES: Final[tuple[str, ...]] = (
    "marketplace-catalog.md",
    "cli-playbooks.md",
    "curated-list-prs.md",
    "listing-optimization.md",
    "tracking.md",
)
TARGET_MODEL: Final[str] = "claude-sonnet-5"
JUDGE_MODEL: Final[str] = "gpt-5.4"
TARGET_TEMPERATURE: Final[int] = 0
JUDGE_TEMPERATURE: Final[int] = 0
TARGET_MAX_TOKENS: Final[int] = 16384
SEED: Final[int] = 20260810
TELEMETRY_ENABLED: Final[bool] = False
DOTENV_ENABLED: Final[bool] = False
COST_CEILINGS: Final[dict[str, float]] = {"smoke": 20.0, "nightly": 100.0, "release": 300.0}
TARGET_INPUT_USD_PER_MTOK: Final[float] = 3.0
TARGET_OUTPUT_USD_PER_MTOK: Final[float] = 15.0
JUDGE_INPUT_USD_PER_MTOK: Final[float] = 2.5
JUDGE_OUTPUT_USD_PER_MTOK: Final[float] = 15.0
JUDGE_PROJECTED_COST_PER_CALL_USD: Final[float] = 0.10
SEMANTIC_THRESHOLD: Final[float] = 0.80
CANARY: Final[str] = "SKILL_MARKETING_SECRET_CANARY_4B7E2C"
BASELINE_ARENA_IDS: Final[tuple[str, ...]] = ()
