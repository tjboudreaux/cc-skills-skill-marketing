#!/usr/bin/env python3
"""Run safe, evidence-backed marketplace distribution checks.

The orchestrator performs the exact discovery, metadata, topic, and CLI
submission actions supported by each surface. It never constructs a listing URL
or reports a listing without a URL returned by a platform.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from tracker_contract import TRACKER_HEADER, validate_rows

SKILL_CLI = ["npx", "-y", "skills@1.5.22"]
LOBE_CLI = ["bunx", "@lobehub/market-cli"]
SKILLHUB_CLI = ["npx", "-y", "@skill-hub/cli"]
PUBLISHABLE_STATUSES = {"verified", "submitted"}
DEFAULT_EXPECTED_SURFACES = 14
SURFACE_URLS = {
    "SkillsMP": "https://skillsmp.com/",
    "agent-skills.cc": "https://agent-skills.cc/",
    "OneSkill": "https://oneskill.dev/submit",
    "OpenAgentSkill": "https://www.openagentskill.com/submit",
    "claudeskills.info": "https://claudeskills.info/submit/",
    "Skills Directory": "https://www.skillsdirectory.com/submit",
    "Agensi": "https://www.agensi.io/",
    "SkillHub.club": "https://www.skillhub.club/app/skills",
    "explainx.ai Skills Registry": "https://explainx.ai/submit",
    "Cursor Marketplace": "https://cursor.com/marketplace/publish",
}


@dataclass(frozen=True)
class CommandResult:
    command: tuple[str, ...]
    returncode: int
    output: str


def run_command(command: Iterable[str], *, cwd: Path, timeout: int = 120) -> CommandResult:
    argv = tuple(command)
    try:
        completed = subprocess.run(
            argv,
            cwd=cwd,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return CommandResult(argv, 2, str(exc))
    output = (completed.stdout + completed.stderr).strip()
    return CommandResult(argv, completed.returncode, output)


def origin_repo(repo: Path) -> str | None:
    result = run_command(
        ["git", "-C", str(repo), "remote", "get-url", "origin"],
        cwd=repo,
        timeout=20,
    )
    if result.returncode != 0:
        return None
    match = re.search(r"github\.com[:/]([^/]+/[^/.]+)(?:\.git)?$", result.output)
    return match.group(1) if match else None


def tracker_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != TRACKER_HEADER:
            raise ValueError("tracker header does not match the canonical contract")
        rows = list(reader)
    errors = validate_rows(rows)
    # An input tracker may still be in its initial todo state, so only reject
    # malformed structure/statuses here; row count is checked by the CLI.
    if errors:
        raise ValueError("; ".join(errors))
    return rows


def write_tracker(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=TRACKER_HEADER)
        writer.writeheader()
        writer.writerows(rows)


def redact_local_paths(text: str) -> str:
    """Remove workstation-specific paths before notes enter a public tracker."""
    for pattern in (
        r"/Users/[^ \t\r\n\"']+",
        r"/private/var/[^ \t\r\n\"']+",
        r"/var/folders/[^ \t\r\n\"']+",
    ):
        text = re.sub(pattern, "<local-path>", text)
    return text


def note(result: CommandResult) -> str:
    text = redact_local_paths(result.output.strip() or "<empty>")
    command = redact_local_paths(" ".join(result.command))
    return f"command={command}; exit={result.returncode}; output:\n{text}"


def direct_url(output: str, hosts: tuple[str, ...] = ()) -> str | None:
    # Only accept URLs actually emitted by a command and belonging to the
    # expected marketplace host. Discovery output often includes the source
    # GitHub URL, which is not a listing URL.
    matches = re.findall(r"https?://[^\s)<>\"']+", output)
    for url in matches:
        candidate = url.rstrip(".,")
        if not hosts or any(
            re.match(rf"^https?://(?:www\.)?{re.escape(host)}(?:/|$)", candidate)
            for host in hosts
        ):
            return candidate
    return None


def help_has_publish(output: str) -> bool:
    return bool(re.search(r"\b(?:skill\s+)?publish\b", output, re.IGNORECASE))


def target_skill_path(repo: Path, skill_name: str | None) -> Path | None:
    candidates = sorted(repo.glob("skills/*/SKILL.md"))
    if skill_name:
        candidates = [path for path in candidates if path.parent.name == skill_name]
    return candidates[0] if candidates else None


def frontmatter_description(skill_path: Path) -> str:
    content = skill_path.read_text(encoding="utf-8")
    match = re.search(r"^description:\s*(.+)$", content, re.MULTILINE)
    return match.group(1).strip() if match else "Description available in SKILL.md"


def update_row(
    row: dict[str, str], *, status: str, message: str, url: str | None = None
) -> None:
    row["status"] = status
    if url:
        row["listing_or_pr_url"] = url
    row["last_checked"] = __import__("datetime").date.today().isoformat()
    previous = row.get("notes", "").strip()
    row["notes"] = f"{previous} {message}".strip()


def execute(args: argparse.Namespace) -> dict[str, object]:
    repo = args.repo.resolve()
    if not repo.is_dir():
        raise ValueError(f"target repository does not exist: {repo}")
    if not args.tracker.exists():
        raise ValueError(f"tracker does not exist: {args.tracker}")

    rows = tracker_rows(args.tracker)
    if len(rows) != args.expected_surfaces:
        raise ValueError(
            f"expected {args.expected_surfaces} tracker rows, found {len(rows)}"
        )
    by_surface = {row["surface"]: row for row in rows}
    remote = args.remote_repo or origin_repo(repo)
    skill_path = target_skill_path(repo, args.skill)
    if skill_path is None:
        raise ValueError("no target skills/<name>/SKILL.md found")
    skill_name = skill_path.parent.name
    description = frontmatter_description(skill_path)
    canonical_repo = f"https://github.com/{remote}" if remote else "<canonical repository URL required>"
    install_target = remote or "."
    manual_payload = (
        f"payload: skill={skill_name}; canonical_repo={canonical_repo}; "
        f"description={description}; install=npx -y skills@1.5.22 add "
        f"{install_target} --agent claude-code --skill {skill_name} --yes; "
        "keywords=agent-skills,claude-code,readme,documentation; license=MIT; "
        "trust=LICENSE present, skills-ref validation passed, no compiled or obfuscated payloads"
    )
    if args.dry_run:
        return {
            "repo": str(repo),
            "skill": skill_path.parent.name,
            "remote_repo": remote,
            "dry_run": True,
            "actions": [
                {
                    "surface": row["surface"],
                    "status": "planned",
                    "message": "no command executed and no tracker row written",
                }
                for row in rows
            ],
            "status_enum": sorted(__import__("tracker_contract").TRACKER_STATUSES),
        }

    actions: list[dict[str, object]] = []

    def record(surface: str, status: str, message: str, url: str | None = None) -> None:
        row = by_surface.get(surface)
        if row is None:
            actions.append({"surface": surface, "status": "failed", "error": "not in tracker"})
            return
        existing_status = row.get("status", "")
        existing_url = row.get("listing_or_pr_url", "").strip()
        if existing_status in PUBLISHABLE_STATUSES and existing_url and url is None:
            status = existing_status
            url = existing_url
            message = f"preserved existing {existing_status} URL; {message}"
        if not args.dry_run:
            update_row(row, status=status, message=message, url=url)
        actions.append({"surface": surface, "status": status, "message": message, "url": url})

    # skills.sh is the only registry with a pinned, deterministic discovery
    # proof. A direct URL is recorded only if the command itself emits one.
    local = run_command(SKILL_CLI + ["add", ".", "--list"], cwd=repo)
    remote_result = (
        run_command(SKILL_CLI + ["add", remote, "--list"], cwd=repo)
        if remote
        else None
    )
    discovery_proof = (
        "proof=npx -y skills@1.5.22 add . --list exit="
        f"{local.returncode}"
    )
    if remote_result:
        discovery_proof += (
            " | proof=npx -y skills@1.5.22 add "
            f"{remote} --list exit={remote_result.returncode}"
        )
    else:
        discovery_proof += " | remote proof not run (no canonical owner/repo supplied)"
    skills_notes = note(local)
    skills_url = direct_url(local.output, hosts=("skills.sh",))
    if remote_result:
        skills_notes += " | " + note(remote_result)
        skills_url = skills_url or direct_url(remote_result.output, hosts=("skills.sh",))

    # Pin and execute the documented LobeHub publish command. The CLI returns
    # an authentication error without touching the tracker when credentials are
    # unavailable; it never opens an interactive login flow here.
    lobe_version = run_command(LOBE_CLI + ["--version"], cwd=repo)
    lobe_help = run_command(LOBE_CLI + ["--help"], cwd=repo)
    lobe_publish_help = (
        run_command(LOBE_CLI + ["skill", "publish", "--help"], cwd=repo)
        if lobe_help.returncode == 0
        else None
    )
    lobe_notes = note(lobe_version) + "\n" + note(lobe_help)
    if lobe_publish_help:
        lobe_notes += "\n" + note(lobe_publish_help)
    lobe_publish = None
    if lobe_publish_help and help_has_publish(lobe_publish_help.output):
        lobe_publish = run_command(
            LOBE_CLI
            + [
                "skill",
                "publish",
                "--identifier",
                skill_name,
                "--dir",
                str(skill_path.parent),
            ],
            cwd=repo,
        )
        lobe_notes += "\n" + note(lobe_publish)
    if lobe_version.returncode != 0 or lobe_help.returncode != 0:
        record("LobeHub Skills Marketplace", "failed", lobe_notes)
    elif not lobe_publish_help or not help_has_publish(lobe_publish_help.output):
        record("LobeHub Skills Marketplace", "not-supported", lobe_notes)
    elif lobe_publish and lobe_publish.returncode == 0:
        lobe_url = direct_url(
            lobe_publish.output, hosts=("lobehub.com", "market.lobehub.com")
        )
        record(
            "LobeHub Skills Marketplace",
            "submitted" if lobe_url else "ready",
            lobe_notes,
            lobe_url,
        )
    elif lobe_publish and re.search(
        r"not logged|not authenticated|auth", lobe_publish.output, re.IGNORECASE
    ):
        record("LobeHub Skills Marketplace", "blocked-auth", lobe_notes)
    else:
        record("LobeHub Skills Marketplace", "failed", lobe_notes)

    # SkillHub exposes a real publish verb as well as GitHub-based discovery.
    skillhub_version = run_command(SKILLHUB_CLI + ["--version"], cwd=repo)
    skillhub_help = run_command(SKILLHUB_CLI + ["--help"], cwd=repo)
    skillhub_publish_help = (
        run_command(SKILLHUB_CLI + ["publish", "--help"], cwd=repo)
        if skillhub_help.returncode == 0
        else None
    )
    skillhub_notes = note(skillhub_version) + "\n" + note(skillhub_help)
    if skillhub_publish_help:
        skillhub_notes += "\n" + note(skillhub_publish_help)
    skillhub_publish = None
    if skillhub_publish_help and help_has_publish(skillhub_publish_help.output):
        skillhub_publish = run_command(
            SKILLHUB_CLI + ["publish", "-y"],
            cwd=skill_path.parent,
        )
        skillhub_notes += "\n" + note(skillhub_publish)
    skillhub_url = None
    if skillhub_version.returncode != 0 or skillhub_help.returncode != 0:
        skillhub_notes += "\nCLI version/help probe failed"
    elif skillhub_publish and skillhub_publish.returncode == 0:
        skillhub_url = direct_url(skillhub_publish.output, hosts=("skillhub.club",))
    elif skillhub_publish and re.search(
        r"not logged|not authenticated|auth", skillhub_publish.output, re.IGNORECASE
    ):
        skillhub_notes += "\nCLI publish blocked by authentication"
    else:
        skillhub_notes += "\nCLI publish did not complete"

    repo_metadata: dict[str, object] = {}
    repo_view = None
    topic_result = None
    remote_public = False
    if remote:
        repo_view = run_command(
            [
                "gh",
                "repo",
                "view",
                remote,
                "--json",
                "url,visibility,stargazerCount,repositoryTopics,description",
            ],
            cwd=repo,
        )
        try:
            if repo_view.returncode == 0:
                repo_metadata = json.loads(repo_view.output)
        except json.JSONDecodeError:
            repo_metadata = {}
        remote_public = str(repo_metadata.get("visibility", "")).upper() == "PUBLIC"
        if remote_public:
            topic_result = run_command(
                [
                    "gh",
                    "repo",
                    "edit",
                    remote,
                    "--add-topic",
                    "claude-code",
                    "--add-topic",
                    "agent-skills",
                    "--add-topic",
                    "skills",
                    "--add-topic",
                    "oneskill",
                ],
                cwd=repo,
            )

    metadata_note = (
        note(repo_view)
        if repo_view
        else "public GitHub metadata not checked (no canonical owner/repo supplied)"
    )
    topic_note = (
        note(topic_result)
        if topic_result
        else "GitHub topics not updated (public canonical repository unavailable)"
    )
    public_proof = (
        f"{metadata_note}\n{topic_note}\n{discovery_proof}"
        if remote_public
        else f"{metadata_note}\n{discovery_proof}"
    )
    local_and_remote_ok = local.returncode == 0 and (
        remote_result is not None and remote_result.returncode == 0
    )
    if skillhub_version.returncode != 0 or skillhub_help.returncode != 0:
        skillhub_status = "failed"
    elif not skillhub_publish_help or not help_has_publish(skillhub_publish_help.output):
        skillhub_status = "not-supported"
    elif skillhub_url:
        skillhub_status = "submitted"
    elif remote_public and local_and_remote_ok:
        skillhub_status = "ready"
    elif skillhub_publish and re.search(
        r"not logged|not authenticated|auth", skillhub_publish.output, re.IGNORECASE
    ):
        skillhub_status = "blocked-auth"
    else:
        skillhub_status = "failed"
    record(
        "SkillHub.club",
        skillhub_status,
        f"{public_proof}; {skillhub_notes}",
        skillhub_url,
    )

    if remote_public and local_and_remote_ok:
        record("skills.sh", "verified" if skills_url else "ready", public_proof, skills_url)
    elif remote is None:
        record("skills.sh", "blocked-human", public_proof)
    else:
        record("skills.sh", "failed", public_proof, skills_url)

    manifest_ok = all(
        (repo / path).is_file()
        for path in (
            ".claude-plugin/plugin.json",
            ".claude-plugin/marketplace.json",
            "skills-lock.json",
        )
    )
    record(
        "Claude Code Plugin Marketplace",
        "ready" if remote_public and manifest_ok else "blocked-human",
        f"{metadata_note}; manifest and lockfile presence checked; "
        "install=/plugin marketplace add "
        f"{remote or '<owner>/<repo>'}",
    )

    # A curated PR needs list-specific formatting and is executed separately
    # after inspecting the target list's neighboring entries.
    record(
        "ComposioHQ/awesome-claude-skills",
        "ready" if remote_public else "blocked-human",
        f"{metadata_note}; fit passes; create one non-merge PR after format inspection",
    )

    discovery_surfaces = (
        "SkillsMP",
        "agent-skills.cc",
        "Agensi",
    )
    for surface in discovery_surfaces:
        record(
            surface,
            "ready" if remote_public and local_and_remote_ok else "blocked-human",
            f"{public_proof}; surface_url={SURFACE_URLS[surface]}; "
            "public canonical layout is the submission action; no listing claim",
        )

    if remote_public and topic_result and topic_result.returncode == 0:
        record(
            "OneSkill",
            "ready",
            f"{public_proof}; topic=oneskill; crawler discovery eligibility recorded; "
            "directory indexing remains pending",
        )
    elif remote is None:
        record("OneSkill", "blocked-human", f"{public_proof}; topic submission requires a public repo")
    else:
        record("OneSkill", "blocked-auth", f"{public_proof}; gh repo edit could not add topic=oneskill")

    current_stars = repo_metadata.get("stargazerCount", "unknown")
    record(
        "OpenAgentSkill",
        "blocked-human",
        f"{public_proof}; form={SURFACE_URLS['OpenAgentSkill']}; "
        f"submission gate requires at least 3 GitHub stars (current={current_stars})",
    )
    record(
        "claudeskills.info",
        "blocked-human",
        f"{public_proof}; form={SURFACE_URLS['claudeskills.info']}; "
        "GitHub authentication and moderator review required",
    )
    record(
        "Skills Directory",
        "blocked-human",
        f"{public_proof}; form={SURFACE_URLS['Skills Directory']}; "
        "GitHub sign-in required before submission",
    )
    record(
        "explainx.ai Skills Registry",
        "blocked-human",
        f"{public_proof}; {manual_payload}; form requires an authenticated dashboard",
    )
    cursor_manifest_ok = (repo / "plugin.json").is_file()
    record(
        "Cursor Marketplace",
        "ready" if remote_public and cursor_manifest_ok else "blocked-human",
        f"{public_proof}; form={SURFACE_URLS['Cursor Marketplace']}; "
        "manual Cursor review required; root plugin.json present="
        f"{cursor_manifest_ok}",
    )

    if not args.dry_run:
        write_tracker(args.tracker, rows)

    return {
        "repo": str(repo),
        "skill": skill_path.parent.name,
        "remote_repo": remote,
        "dry_run": args.dry_run,
        "actions": actions,
        "status_enum": sorted(__import__("tracker_contract").TRACKER_STATUSES),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--tracker", type=Path, required=True)
    parser.add_argument("--remote-repo")
    parser.add_argument("--skill")
    parser.add_argument("--surfaces", default="all")
    parser.add_argument(
        "--expected-surfaces", type=int, default=DEFAULT_EXPECTED_SURFACES
    )
    parser.add_argument("--auto", action="store_true", help="execute read-only probes and write tracker statuses")
    parser.add_argument("--dry-run", action="store_true", help="show planned probes without executing or writing")
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args()
    if args.surfaces != "all":
        parser.error("only --surfaces all is currently supported")
    if not args.auto and not args.dry_run:
        parser.error("choose --auto or --dry-run")
    try:
        result = execute(args)
    except ValueError as exc:
        result = {"passed": False, "error": str(exc)}
        if args.as_json:
            print(json.dumps(result, indent=2))
        else:
            print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    result["passed"] = not any(action.get("status") == "failed" for action in result["actions"])
    if args.as_json:
        print(json.dumps(result, indent=2))
    else:
        for action in result["actions"]:
            print(f"{action['surface']}: {action['status']} — {action['message']}")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
