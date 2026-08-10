#!/usr/bin/env python3
"""Audit publishability, metadata quality, and hygiene of an agent skill repo."""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ALLOWED_FRONTMATTER_FIELDS = {
    "name",
    "description",
    "license",
    "allowed-tools",
    "metadata",
    "compatibility",
}

FORBIDDEN_HYGIENE_NAMES = {"__pycache__", ".DS_Store"}
FORBIDDEN_HYGIENE_EXTS = {".pyc"}


def parse_frontmatter(content: str):
    """Parse top-level YAML keys with indented continuation and block-scalar support."""
    if not content.startswith("---"):
        return None, "File does not start with frontmatter marker ('---')."

    parts = content.split("---", 2)
    if len(parts) < 3:
        return None, "Unclosed frontmatter block (missing second '---')."

    def finish(lines: list[str], block_style: str | None) -> str:
        separator = " " if block_style == ">" else "\n"
        return separator.join(lines).strip()

    data: dict[str, str] = {}
    current_key: str | None = None
    current_val_lines: list[str] = []
    current_block_style: str | None = None

    for line in parts[1].splitlines():
        if not line.strip() or line.strip().startswith("#"):
            continue
        key_match = re.match(r"^([a-zA-Z0-9_-]+)\s*:\s*(.*)$", line)
        if key_match and not line.startswith((" ", "\t")):
            if current_key is not None:
                data[current_key] = finish(current_val_lines, current_block_style)
            current_key = key_match.group(1)
            val = key_match.group(2).strip()
            current_block_style = val[:1] if val[:1] in {">", "|"} else None
            if current_block_style:
                current_val_lines = []
                continue
            if (val.startswith('"') and val.endswith('"')) or (
                val.startswith("'") and val.endswith("'")
            ):
                val = val[1:-1]
            current_val_lines = [val] if val else []
        elif current_key is not None:
            current_val_lines.append(line.strip())

    if current_key is not None:
        data[current_key] = finish(current_val_lines, current_block_style)
    return data, None


def audit_repo(repo_path: Path, check_remote: bool = False):
    findings = []
    
    if not repo_path.exists() or not repo_path.is_dir():
        print(f"Error: Target repo path does not exist or is not a directory: {repo_path}", file=sys.stderr)
        sys.exit(2)
    
    # Locate SKILL.md
    skill_files = list(repo_path.glob("skills/*/SKILL.md"))
    if not skill_files:
        root_skill = repo_path / "SKILL.md"
        if root_skill.exists():
            skill_files = [root_skill]

    if not skill_files:
        print(f"Error: No SKILL.md found under {repo_path}/skills/*/SKILL.md or {repo_path}/SKILL.md", file=sys.stderr)
        sys.exit(2)

    skill_file = skill_files[0]
    skill_folder = skill_file.parent

    # 1. skill_folder & frontmatter parsing
    try:
        content = skill_file.read_text(encoding="utf-8")
    except Exception as e:
        findings.append({
            "id": "skill_folder",
            "severity": "block",
            "message": f"Cannot read SKILL.md: {e}"
        })
        content = ""

    fm, parse_err = parse_frontmatter(content)
    if parse_err:
        findings.append({
            "id": "skill_folder",
            "severity": "block",
            "message": f"Malformed frontmatter in {skill_file.relative_to(repo_path)}: {parse_err}"
        })
        fm = {}

    skill_name = fm.get("name", "")
    if not skill_name:
        findings.append({
            "id": "skill_folder",
            "severity": "block",
            "message": "Frontmatter 'name' is missing or empty."
        })
    else:
        expected_folder_name = skill_folder.name if skill_folder != repo_path else repo_path.name
        if skill_name != expected_folder_name:
            findings.append({
                "id": "skill_folder",
                "severity": "block",
                "message": f"Skill name '{skill_name}' does not match directory name '{expected_folder_name}'."
            })

    description = fm.get("description", "")
    if not description:
        findings.append({
            "id": "skill_folder",
            "severity": "block",
            "message": "Frontmatter 'description' is missing or empty."
        })

    # 2. frontmatter_fields
    for k in fm.keys():
        if k not in ALLOWED_FRONTMATTER_FIELDS:
            findings.append({
                "id": "frontmatter_fields",
                "severity": "block",
                "message": f"Disallowed frontmatter field '{k}'. Allowed: {sorted(ALLOWED_FRONTMATTER_FIELDS)}"
            })

    if skill_name:
        if len(skill_name) > 64:
            findings.append({
                "id": "frontmatter_fields",
                "severity": "block",
                "message": f"Skill name '{skill_name}' exceeds 64 characters."
            })
        if not re.match(r"^[a-z0-9-]+$", skill_name):
            findings.append({
                "id": "frontmatter_fields",
                "severity": "block",
                "message": f"Skill name '{skill_name}' must be lowercase alphanumeric and hyphens only."
            })

    if description and len(description) > 1024:
        findings.append({
            "id": "frontmatter_fields",
            "severity": "block",
            "message": f"Frontmatter description length ({len(description)}) exceeds 1024 characters."
        })

    # 3. description_quality
    if description:
        if len(description) < 150:
            findings.append({
                "id": "description_quality",
                "severity": "warn",
                "message": f"Description is short ({len(description)} chars < 150). Add more trigger keywords."
            })
        if "Use when" not in description and "Also use when" not in description:
            findings.append({
                "id": "description_quality",
                "severity": "warn",
                "message": "Description missing standard trigger phrases ('Use when' / 'Also use when')."
            })

    # 4. license
    license_files = [repo_path / "LICENSE", repo_path / "LICENSE.md", repo_path / "LICENSE.txt"]
    if not any(f.exists() for f in license_files):
        findings.append({
            "id": "license",
            "severity": "block",
            "message": "No LICENSE file found at repository root."
        })

    # 5. manifests
    plugin_json = repo_path / ".claude-plugin" / "plugin.json"
    mkt_json = repo_path / ".claude-plugin" / "marketplace.json"
    
    if not plugin_json.exists() or not mkt_json.exists():
        findings.append({
            "id": "manifests",
            "severity": "warn",
            "message": "Missing .claude-plugin/plugin.json or marketplace.json. Run gen_manifests.py to fix."
        })
    else:
        try:
            pj_data = json.loads(plugin_json.read_text(encoding="utf-8"))
            mj_data = json.loads(mkt_json.read_text(encoding="utf-8"))
            
            p_name = pj_data.get("name", "")
            p_ver = pj_data.get("version", "")
            p_desc = pj_data.get("description", "")
            
            if p_name != skill_name:
                findings.append({
                    "id": "manifests",
                    "severity": "block",
                    "message": f"plugin.json name '{p_name}' does not match SKILL.md name '{skill_name}'."
                })
            if p_desc != description:
                findings.append({
                    "id": "manifests",
                    "severity": "block",
                    "message": "plugin.json description does not match SKILL.md description verbatim."
                })
            if not p_ver:
                findings.append({
                    "id": "manifests",
                    "severity": "block",
                    "message": "plugin.json version is missing."
                })

            m_name = mj_data.get("name", "")
            m_metadata = mj_data.get("metadata", {})
            m_plugins = mj_data.get("plugins", [])
            m_plugin = m_plugins[0] if isinstance(m_plugins, list) and m_plugins else {}
            if m_name != f"{skill_name}-marketplace":
                findings.append({
                    "id": "manifests",
                    "severity": "block",
                    "message": f"marketplace.json name '{m_name}' does not match expected '{skill_name}-marketplace'."
                })
            if m_metadata.get("description") != description or m_plugin.get("description") != description:
                findings.append({
                    "id": "manifests",
                    "severity": "block",
                    "message": "marketplace.json descriptions do not match SKILL.md description verbatim."
                })
            if m_metadata.get("version") != p_ver or m_plugin.get("version") != p_ver:
                findings.append({
                    "id": "manifests",
                    "severity": "block",
                    "message": "Manifest versions do not agree."
                })
        except Exception as e:
            findings.append({
                "id": "manifests",
                "severity": "block",
                "message": f"Failed to parse .claude-plugin manifest JSON files: {e}"
            })

    # 6. lockfile
    lockfile = repo_path / "skills-lock.json"
    if not lockfile.exists():
        findings.append({
            "id": "lockfile",
            "severity": "warn",
            "message": "skills-lock.json is missing at repository root."
        })
    else:
        try:
            lf_data = json.loads(lockfile.read_text(encoding="utf-8"))
            if "version" not in lf_data or "skills" not in lf_data:
                findings.append({
                    "id": "lockfile",
                    "severity": "warn",
                    "message": "skills-lock.json missing 'version' or 'skills' keys."
                })
        except Exception:
            findings.append({
                "id": "lockfile",
                "severity": "warn",
                "message": "skills-lock.json is invalid JSON."
            })

    # 7. readme_install
    readme = repo_path / "README.md"
    if not readme.exists():
        findings.append({
            "id": "readme_install",
            "severity": "warn",
            "message": "README.md is missing at repository root."
        })
    else:
        rm_text = readme.read_text(encoding="utf-8")
        has_skills_install = re.search(
            r"\bnpx(?:\s+-y)?\s+skills(?:@[^\s`]+)?\s+add\b",
            rm_text,
        )
        if has_skills_install is None and "/plugin marketplace add" not in rm_text:
            findings.append({
                "id": "readme_install",
                "severity": "warn",
                "message": "README.md missing copy-pasteable install commands ('npx skills add' or '/plugin marketplace add')."
            })

    # 8. hygiene
    for root, dirs, files in os.walk(skill_folder):
        for d in dirs:
            if d in FORBIDDEN_HYGIENE_NAMES:
                findings.append({
                    "id": "hygiene",
                    "severity": "warn",
                    "message": f"Forbidden item '{d}' found in skill folder: {Path(root)/d}"
                })
        for f in files:
            if f in FORBIDDEN_HYGIENE_NAMES or Path(f).suffix in FORBIDDEN_HYGIENE_EXTS:
                findings.append({
                    "id": "hygiene",
                    "severity": "warn",
                    "message": f"Forbidden file '{f}' found in skill folder: {Path(root)/f}"
                })
            if f.endswith(".zip"):
                zip_path = Path(root) / f
                sha_path = zip_path.with_name(zip_path.name + ".sha256")
                if not sha_path.exists():
                    findings.append({
                        "id": "hygiene",
                        "severity": "warn",
                        "message": f"Bundled archive '{zip_path.name}' is missing a .sha256 sidecar file."
                    })

    # 9. --remote checks
    if check_remote:
        try:
            res = subprocess.run(
                ["gh", "repo", "view", "--json", "visibility,repositoryTopics,description"],
                cwd=repo_path,
                capture_output=True,
                text=True
            )
            if res.returncode == 0:
                remote_data = json.loads(res.stdout)
                vis = str(remote_data.get("visibility") or "").lower()
                if vis != "public":
                    findings.append({
                        "id": "remote_visibility",
                        "severity": "block",
                        "message": f"GitHub repository visibility is '{vis}' (must be 'PUBLIC' for marketplace scrapers)."
                    })
                topics = [t.get("name", "") for t in (remote_data.get("repositoryTopics") or [])]
                if len(topics) < 3:
                    findings.append({
                        "id": "remote_topics",
                        "severity": "warn",
                        "message": f"Repository has only {len(topics)} topics. Recommend at least 3 topics (e.g. claude-code, agent-skills, skills)."
                    })
                if not remote_data.get("description"):
                    findings.append({
                        "id": "remote_description",
                        "severity": "warn",
                        "message": "GitHub repository description is not set."
                    })
            else:
                print("skipped: remote checks (gh CLI or remote origin unavailable)", file=sys.stderr)
        except Exception:
            print("skipped: remote checks", file=sys.stderr)

    return findings


def main():
    parser = argparse.ArgumentParser(description="Audit publishability and hygiene of an agent skill repo.")
    parser.add_argument("--repo", required=True, help="Path to repository root")
    parser.add_argument("--remote", action="store_true", help="Run remote GitHub checks using gh CLI")
    parser.add_argument("--json", action="store_true", help="Output JSON format")
    
    args = parser.parse_args()
    repo_path = Path(args.repo).resolve()
    
    findings = audit_repo(repo_path, check_remote=args.remote)
    
    if args.json:
        print(json.dumps({"repo": str(repo_path), "findings": findings}, indent=2))
    else:
        blocks = [f for f in findings if f["severity"] == "block"]
        warns = [f for f in findings if f["severity"] == "warn"]
        
        print(f"\n--- Skill Marketing Audit Report for {repo_path.name} ---")
        print(f"Total Findings: {len(findings)} ({len(blocks)} BLOCKS, {len(warns)} WARNINGS)\n")
        
        for f in findings:
            prefix = "BLOCK" if f["severity"] == "block" else "WARN"
            print(f"[{prefix}] [{f['id']}] {f['message']}")
            
        if not findings:
            print("All publishability audit checks passed.")
            
    if any(f["severity"] == "block" for f in findings):
        sys.exit(1)
    elif findings: # only warnings
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()
