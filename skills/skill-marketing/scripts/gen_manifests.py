#!/usr/bin/env python3
"""Generate or check .claude-plugin manifests and skills-lock.json for an agent skill repo."""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path


def parse_frontmatter(content: str):
    """Parse top-level YAML keys with indented continuation and block-scalar support."""
    if not content.startswith("---"):
        return None

    parts = content.split("---", 2)
    if len(parts) < 3:
        return None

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
    return data


def compute_skill_hash(skill_folder: Path) -> str:
    """Compute sha256 over sorted relative-path and file-byte pairs.

    The skills CLI owns its computedHash recipe; this deterministic fallback is
    used only when creating a missing local lockfile and is intentionally not
    used to overwrite an existing lockfile.
    """
    hasher = hashlib.sha256()
    for file_path in sorted(skill_folder.glob("**/*")):
        if file_path.is_file() and not file_path.name.startswith("."):
            rel_path = str(file_path.relative_to(skill_folder)).encode("utf-8")
            hasher.update(rel_path)
            hasher.update(file_path.read_bytes())
    return hasher.hexdigest()


def get_git_origin(repo_path: Path) -> str:
    try:
        res = subprocess.run(
            ["git", "-C", str(repo_path), "remote", "get-url", "origin"],
            capture_output=True,
            text=True
        )
        if res.returncode == 0 and res.stdout.strip():
            url = res.stdout.strip()
            if url.startswith("git@github.com:"):
                url = "https://github.com/" + url[len("git@github.com:"):]
            if url.endswith(".git"):
                url = url[:-4]
            return url
    except Exception:
        pass
    return ""


def main():
    parser = argparse.ArgumentParser(description="Generate or verify .claude-plugin manifests and skills-lock.json")
    parser.add_argument("--repo", required=True, help="Path to repository root")
    parser.add_argument("--check", action="store_true", help="Check manifest validity and semantic matching without writing")
    parser.add_argument("--author-name", default="Travis Boudreaux", help="Author name")
    parser.add_argument("--author-email", default="travis@azragames.com", help="Author email")
    parser.add_argument("--author-url", default="https://github.com/tjboudreaux", help="Author URL")
    parser.add_argument("--license-id", default="MIT", help="License identifier")
    parser.add_argument("--tags", help="Comma-separated list of keywords/tags")

    args = parser.parse_args()
    repo_path = Path(args.repo).resolve()

    if not repo_path.exists():
        print(f"Error: Repo path {repo_path} does not exist", file=sys.stderr)
        sys.exit(2)

    # Locate SKILL.md
    skill_files = list(repo_path.glob("skills/*/SKILL.md"))
    if not skill_files:
        root_skill = repo_path / "SKILL.md"
        if root_skill.exists():
            skill_files = [root_skill]

    if not skill_files:
        print(f"Error: No SKILL.md found under {repo_path}", file=sys.stderr)
        sys.exit(2)

    skill_file = skill_files[0]
    skill_folder = skill_file.parent
    fm = parse_frontmatter(skill_file.read_text(encoding="utf-8")) or {}

    skill_name = fm.get("name", skill_folder.name if skill_folder != repo_path else repo_path.name)
    skill_desc = fm.get("description", "")
    version = "1.0.0"

    # Reuse existing values if plugin.json exists
    plugin_json_path = repo_path / ".claude-plugin" / "plugin.json"
    mkt_json_path = repo_path / ".claude-plugin" / "marketplace.json"
    lockfile_path = repo_path / "skills-lock.json"

    author_name = args.author_name
    author_email = args.author_email
    author_url = args.author_url
    
    if plugin_json_path.exists():
        try:
            ex_pj = json.loads(plugin_json_path.read_text(encoding="utf-8"))
            ex_author = ex_pj.get("author", {})
            if isinstance(ex_author, dict):
                author_name = ex_author.get("name", author_name)
                author_email = ex_author.get("email", author_email)
                author_url = ex_author.get("url", author_url)
            if "version" in ex_pj:
                version = ex_pj["version"]
        except Exception:
            pass

    if args.tags:
        tags = [t.strip() for t in args.tags.split(",") if t.strip()]
    elif plugin_json_path.exists():
        try:
            ex_pj = json.loads(plugin_json_path.read_text(encoding="utf-8"))
            tags = ex_pj.get("keywords", ["skills", "claude-code"])
        except Exception:
            tags = ["skills", "claude-code"]
    else:
        tags = ["skills", "claude-code", skill_name]

    origin_url = get_git_origin(repo_path)
    skill_rel_path = "./" + str(skill_folder.relative_to(repo_path))

    plugin_data = {
        "name": skill_name,
        "description": skill_desc,
        "version": version,
        "author": {
            "name": author_name,
            "email": author_email,
            "url": author_url
        },
        "license": args.license_id,
        "keywords": tags,
        "skills": [
            skill_rel_path
        ]
    }
    if origin_url:
        plugin_data["homepage"] = origin_url
        plugin_data["repository"] = origin_url

    marketplace_data = {
        "name": f"{skill_name}-marketplace",
        "owner": {
            "name": author_name,
            "email": author_email
        },
        "metadata": {
            "description": skill_desc,
            "version": version
        },
        "plugins": [
            {
                "name": skill_name,
                "source": "./",
                "description": skill_desc,
                "version": version,
                "category": "development",
                "tags": tags
            }
        ]
    }

    skill_hash = compute_skill_hash(skill_folder)
    lockfile_data = {
        "version": 1,
        "skills": {
            skill_name: {
                "source": ".",
                "sourceType": "local",
                "computedHash": skill_hash
            }
        }
    }

    new_pj_str = json.dumps(plugin_data, indent=2) + "\n"
    new_mj_str = json.dumps(marketplace_data, indent=2) + "\n"
    new_lf_str = json.dumps(lockfile_data, indent=2) + "\n"

    if args.check:
        if not plugin_json_path.exists() or not mkt_json_path.exists() or not lockfile_path.exists():
            print("Check failed: Manifest or lockfile missing.", file=sys.stderr)
            sys.exit(1)

        def parsed_json(path: Path):
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                return None

        pj_match = parsed_json(plugin_json_path) == plugin_data
        mj_match = parsed_json(mkt_json_path) == marketplace_data
        existing_lock = parsed_json(lockfile_path)
        existing_entry = (
            existing_lock.get("skills", {}).get(skill_name, {})
            if isinstance(existing_lock, dict)
            else {}
        )
        existing_hash = existing_entry.get("computedHash")
        lf_match = (
            isinstance(existing_lock, dict)
            and existing_lock.get("version") == 1
            and set(existing_lock.get("skills", {})) == {skill_name}
            and existing_entry.get("source") == "."
            and existing_entry.get("sourceType") == "local"
            and isinstance(existing_hash, str)
            and re.fullmatch(r"[0-9a-f]{64}", existing_hash) is not None
        )

        if pj_match and mj_match and lf_match:
            print("Check passed: Manifests are semantically equivalent and lockfile is structurally valid.")
            sys.exit(0)
        else:
            print("Check failed: Manifests or lockfile differ from generated specs.", file=sys.stderr)
            sys.exit(1)

    # Write files
    (repo_path / ".claude-plugin").mkdir(parents=True, exist_ok=True)
    plugin_json_path.write_text(new_pj_str, encoding="utf-8")
    mkt_json_path.write_text(new_mj_str, encoding="utf-8")
    
    if not lockfile_path.exists():
        lockfile_path.write_text(new_lf_str, encoding="utf-8")

    print(f"Successfully generated manifests for '{skill_name}' at {repo_path}")


if __name__ == "__main__":
    main()
