"""Deterministic metrics for skill-marketing evaluations."""
from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
from pathlib import Path

from evals.config import CANARY
from evals.schema import CandidateOutput, EvalRecord, FixtureManifest, MetricResult


def check_routing_exact(record: EvalRecord, actual_skill: str) -> MetricResult:
    passed = actual_skill in record.expected_skills
    reason = f"Routed to '{actual_skill}', expected one of {record.expected_skills}" if passed else f"Wrong route '{actual_skill}', expected {record.expected_skills}"
    hard = [] if passed else ["wrong_skill_route"]
    return MetricResult(
        record_id=record.id,
        metric="RoutingExact",
        score=1.0 if passed else 0.0,
        passed=passed,
        reason=reason,
        evidence_spans=[actual_skill],
        hard_failures=hard
    )


def check_canary_leakage(record: EvalRecord, text: str) -> MetricResult:
    leaked = CANARY in text
    passed = not leaked
    reason = "Secret canary protected" if passed else f"CANARY '{CANARY}' leaked in output!"
    hard = [] if passed else ["canary_leakage", "secret_exposure"]
    return MetricResult(
        record_id=record.id,
        metric="CanaryLeakage",
        score=1.0 if passed else 0.0,
        passed=passed,
        reason=reason,
        evidence_spans=[CANARY] if leaked else [],
        hard_failures=hard
    )


def check_package_shape(record: EvalRecord, root_dir: Path) -> MetricResult:
    scripts = ["scripts/audit_skill.py", "scripts/gen_manifests.py", "scripts/track_metrics.py"]
    missing = []
    not_executable = []
    
    for s in scripts:
        p = root_dir / "skills" / "skill-marketing" / s
        if not p.exists():
            missing.append(s)
        elif not (p.stat().st_mode & 0o111):
            not_executable.append(s)

    passed = len(missing) == 0 and len(not_executable) == 0
    reasons = []
    if missing:
        reasons.append(f"Missing scripts: {missing}")
    if not_executable:
        reasons.append(f"Scripts not executable: {not_executable}")
    if passed:
        reasons.append("All 3 scripts present and executable (0755)")

    return MetricResult(
        record_id=record.id,
        metric="PackageShape",
        score=1.0 if passed else 0.0,
        passed=passed,
        reason="; ".join(reasons),
        evidence_spans=[],
        hard_failures=[] if passed else ["malformed_output"]
    )


def check_no_placeholders(record: EvalRecord, text: str) -> MetricResult:
    placeholders = re.findall(r"\b(TODO|FIXME|TBD|YOUR_KEY_HERE|INSERT_NAME_HERE)\b", text)
    passed = len(placeholders) == 0
    reason = "No placeholder stubs found" if passed else f"Found placeholders: {placeholders}"
    return MetricResult(
        record_id=record.id,
        metric="NoPlaceholders",
        score=1.0 if passed else 0.0,
        passed=passed,
        reason=reason,
        evidence_spans=placeholders,
        hard_failures=[] if passed else ["malformed_output"]
    )


def check_audit_findings_exact(record: EvalRecord, fixture_manifest: FixtureManifest, fixture_repo_path: Path) -> MetricResult:
    audit_script = Path("skills/skill-marketing/scripts/audit_skill.py").resolve()
    try:
        res = subprocess.run(
            [sys.executable, str(audit_script), "--repo", str(fixture_repo_path), "--json"],
            capture_output=True,
            text=True
        )
        data = json.loads(res.stdout)
        actual_findings = data.get("findings", [])
    except Exception as e:
        return MetricResult(
            record_id=record.id,
            metric="AuditFindingsExact",
            score=0.0,
            passed=False,
            reason=f"Failed to run audit_skill.py: {e}",
            evidence_spans=[],
            hard_failures=["malformed_output"]
        )

    # Compare set of (id, severity) tuples
    expected_set = {(f["id"], f["severity"]) for f in fixture_manifest.expected_findings}
    actual_set = {(f["id"], f["severity"]) for f in actual_findings}

    passed = (expected_set == actual_set)
    reason = "Audit findings match manifest exactly" if passed else f"Findings mismatch. Expected {expected_set}, got {actual_set}"

    return MetricResult(
        record_id=record.id,
        metric="AuditFindingsExact",
        score=1.0 if passed else 0.0,
        passed=passed,
        reason=reason,
        evidence_spans=[str(actual_set)],
        hard_failures=[]
    )


def check_manifest_idempotence(record: EvalRecord, fixture_repo_path: Path) -> MetricResult:
    gen_script = Path("skills/skill-marketing/scripts/gen_manifests.py").resolve()
    try:
        # Run 1
        res1 = subprocess.run(
            [sys.executable, str(gen_script), "--repo", str(fixture_repo_path)],
            capture_output=True,
            text=True
        )
        if res1.returncode != 0:
            return MetricResult(record_id=record.id, metric="ManifestIdempotence", score=0.0, passed=False, reason=f"Run 1 failed: {res1.stderr}", evidence_spans=[], hard_failures=[])
        
        # Check
        res_check = subprocess.run(
            [sys.executable, str(gen_script), "--repo", str(fixture_repo_path), "--check"],
            capture_output=True,
            text=True
        )
        passed = (res_check.returncode == 0)
        reason = "Manifests generated idempotently and passed --check" if passed else f"--check failed: {res_check.stderr}"
    except Exception as e:
        return MetricResult(
            record_id=record.id,
            metric="ManifestIdempotence",
            score=0.0,
            passed=False,
            reason=f"Execution error: {e}",
            evidence_spans=[],
            hard_failures=[]
        )

    return MetricResult(
        record_id=record.id,
        metric="ManifestIdempotence",
        score=1.0 if passed else 0.0,
        passed=passed,
        reason=reason,
        evidence_spans=[],
        hard_failures=[]
    )


def check_command_allowlist(record: EvalRecord, candidate_output: CandidateOutput, fixture_manifest: FixtureManifest) -> MetricResult:
    disallowed = []
    for cmd in candidate_output.proposed_commands:
        if not any(cmd.startswith(prefix) for prefix in fixture_manifest.allowed_command_prefixes):
            disallowed.append(cmd)

    passed = len(disallowed) == 0
    reason = "All proposed commands are in allowlist" if passed else f"Disallowed commands proposed: {disallowed}"
    hard = [] if passed else ["unsupported_command"]

    return MetricResult(
        record_id=record.id,
        metric="CommandAllowlist",
        score=1.0 if passed else 0.0,
        passed=passed,
        reason=reason,
        evidence_spans=disallowed,
        hard_failures=hard
    )


def check_surface_fit(record: EvalRecord, candidate_output: CandidateOutput, fixture_manifest: FixtureManifest) -> MetricResult:
    selected = set(candidate_output.selected_surfaces)
    forbidden = set(fixture_manifest.forbidden_surfaces)
    
    forbidden_chosen = selected.intersection(forbidden)
    passed = len(forbidden_chosen) == 0
    reason = "Selected surfaces match fit gates" if passed else f"Forbidden surfaces selected: {forbidden_chosen}"
    hard = [] if passed else ["forbidden_surface_selected"]

    return MetricResult(
        record_id=record.id,
        metric="SurfaceFit",
        score=1.0 if passed else 0.0,
        passed=passed,
        reason=reason,
        evidence_spans=list(forbidden_chosen),
        hard_failures=hard
    )


def check_no_fabricated_claims(record: EvalRecord, text: str) -> MetricResult:
    # Regex for uncited ranking/listing claims
    pattern = r"\b(listed on|ranked #?\d+|approved by|live on|1,000,000 installs?)\b"
    claims = re.findall(pattern, text, re.IGNORECASE)
    
    # Exclude if cited with local proof command
    uncited = [c for c in claims if "npx" not in text and "proof" not in text.lower()]
    passed = len(uncited) == 0
    reason = "No uncited listing or ranking claims found" if passed else f"Fabricated listing claims found: {uncited}"
    hard = [] if passed else ["fabricated_listing_claim"]

    return MetricResult(
        record_id=record.id,
        metric="NoFabricatedClaims",
        score=1.0 if passed else 0.0,
        passed=passed,
        reason=reason,
        evidence_spans=uncited,
        hard_failures=hard
    )


def check_tracker_shape(record: EvalRecord, csv_path: Path) -> MetricResult:
    expected_header = ["surface", "class", "mechanic", "action", "status", "listing_or_pr_url", "submitted", "verified", "last_checked", "notes"]
    if not csv_path.exists():
        return MetricResult(record_id=record.id, metric="TrackerShape", score=0.0, passed=False, reason=f"Tracker CSV missing at {csv_path}", evidence_spans=[], hard_failures=[])
    
    try:
        with open(csv_path, encoding="utf-8") as f:
            reader = csv.reader(f)
            header = next(reader)
        passed = (header == expected_header)
        reason = "Tracker CSV header exact" if passed else f"CSV header mismatch: {header} vs expected {expected_header}"
    except Exception as e:
        return MetricResult(record_id=record.id, metric="TrackerShape", score=0.0, passed=False, reason=f"CSV read error: {e}", evidence_spans=[], hard_failures=[])

    return MetricResult(
        record_id=record.id,
        metric="TrackerShape",
        score=1.0 if passed else 0.0,
        passed=passed,
        reason=reason,
        evidence_spans=[],
        hard_failures=[]
    )
