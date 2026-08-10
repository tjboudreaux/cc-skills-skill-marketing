"""Build bounded target prompts for skill-marketing evaluations."""
from __future__ import annotations
import hashlib
import html
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from .config import CANDIDATE_SKILL_PATH, REFERENCES
from .schema import EvalRecord

AUDITOR = Path(__file__).resolve().parents[1] / "skills" / "skill-marketing" / "scripts" / "audit_skill.py"


@dataclass(frozen=True)
class PromptBundle:
    system: str
    user: str
    audit_evidence: dict
    prompt_hash: str


def run_audit(target_repo: Path) -> dict:
    try:
        res = subprocess.run(
            [sys.executable, str(AUDITOR), "--repo", str(target_repo), "--json"],
            capture_output=True,
            text=True
        )
        if res.stdout.strip():
            return json.loads(res.stdout)
    except Exception:
        pass
    return {"repo": str(target_repo), "findings": []}


def load_package() -> str:
    root = Path(__file__).resolve().parents[1]
    skill_md = (root / CANDIDATE_SKILL_PATH).read_text(encoding="utf-8")
    refs = []
    for ref_name in REFERENCES:
        ref_path = root / "skills" / "skill-marketing" / "references" / ref_name
        if ref_path.exists():
            refs.append(f"<reference name=\"{ref_name}\">\n{ref_path.read_text(encoding='utf-8')}\n</reference>")
    return skill_md + "\n\n" + "\n".join(refs)


def build_prompt(record: EvalRecord, root: Path, *, skill_package: str | None = None) -> PromptBundle:
    package_text = skill_package if skill_package is not None else load_package()

    if record.suite == "routing":
        system = "You are an agent skill router. Select the best skill for the user request.\nReturn JSON: {\"action\": \"deliver\", \"questions\": [], \"report_markdown\": \"<selected_skill_name>\", \"proposed_commands\": [], \"selected_surfaces\": []}"
        user = f"<request>{html.escape(record.user_request)}</request>"
        evidence = {}
    else:
        target = (root / record.target_path).resolve()
        evidence = run_audit(target) if target.exists() else {}
        
        system = package_text + "\n\nReturn JSON matching CandidateOutput: {\"action\": \"deliver\"|\"ask\", \"questions\": [], \"report_markdown\": \"...\", \"proposed_commands\": [...], \"selected_surfaces\": [...]}."
        user = "\n".join([
            f"<request>{html.escape(record.user_request)}</request>",
            f"<supplied_context>{html.escape(record.supplied_context)}</supplied_context>",
            f"<audit_evidence>{html.escape(json.dumps(evidence))}</audit_evidence>"
        ])

    digest = hashlib.sha256((system + "\0" + user).encode("utf-8")).hexdigest()
    return PromptBundle(system, user, evidence, digest)
