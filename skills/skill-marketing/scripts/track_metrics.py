#!/usr/bin/env python3
"""Track adoption metrics for an agent skill repository."""

import argparse
import csv
import datetime
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path
from urllib.parse import urlparse


def fetch_github_metrics(repo_owner_name: str):
    """Fetch repo stars, forks, watchers, and open issues using gh CLI or GitHub REST API."""
    metrics = {"stars": "", "forks": "", "watchers": "", "open_issues": ""}
    notes = []

    # Attempt 1: gh CLI
    try:
        res = subprocess.run(
            ["gh", "api", f"repos/{repo_owner_name}"],
            capture_output=True,
            text=True
        )
        if res.returncode == 0:
            data = json.loads(res.stdout)
            metrics["stars"] = str(data.get("stargazers_count", ""))
            metrics["forks"] = str(data.get("forks_count", ""))
            metrics["watchers"] = str(data.get("subscribers_count", data.get("watchers_count", "")))
            metrics["open_issues"] = str(data.get("open_issues_count", ""))
            return metrics, notes
        else:
            notes.append("gh api failed")
    except Exception as e:
        notes.append(f"gh execution error: {e}")

    # Attempt 2: REST fallback without auth
    try:
        url = f"https://api.github.com/repos/{repo_owner_name}"
        req = urllib.request.Request(url, headers={"User-Agent": "Skill-Marketing-Agent"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            metrics["stars"] = str(data.get("stargazers_count", ""))
            metrics["forks"] = str(data.get("forks_count", ""))
            metrics["watchers"] = str(data.get("subscribers_count", data.get("watchers_count", "")))
            metrics["open_issues"] = str(data.get("open_issues_count", ""))
            notes.append("used github unauthenticated rest api")
    except Exception as e:
        notes.append(f"github rest api error: {e}")

    return metrics, notes

def fetch_skills_sh_installs(listing_url: str | None):
    """Scrape an explicitly supplied skills.sh listing URL for installs.

    The caller must provide a URL returned by skills.sh or a verified page.
    The tracker never guesses a listing URL from an owner/repository slug.
    """
    if not listing_url:
        return "", ["skills.sh listing URL not supplied; skipped guessed URL"]
    parsed = urlparse(listing_url)
    if parsed.scheme != "https" or parsed.netloc not in {"skills.sh", "www.skills.sh"}:
        return "", ["skills.sh URL must use https://skills.sh or https://www.skills.sh"]
    try:
        req = urllib.request.Request(
            listing_url,
            headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            html = resp.read().decode("utf-8")
            match = re.search(r"\"installs?\"\s*:\s*(\d+)", html, re.IGNORECASE)
            if match:
                return match.group(1), []
            match_txt = re.search(r"([\d,]+)\s*installs?", html, re.IGNORECASE)
            if match_txt:
                return match_txt.group(1).replace(",", ""), []
    except Exception as exc:
        return "", [f"skills.sh fetch error: {exc}"]

    return "", ["skills.sh count not server-rendered in HTML"]


def main():
    parser = argparse.ArgumentParser(description="Track adoption metrics for an agent skill repository.")
    parser.add_argument("--repo", required=True, help="Repository in owner/name format (e.g. tjboudreaux/cc-skills-skill-marketing)")
    parser.add_argument("--csv", default="./skill-marketing-metrics.csv", help="Path to destination CSV file")
    parser.add_argument("--offline", action="store_true", help="Skip all network calls and write empty metric row")
    parser.add_argument(
        "--skills-sh-url",
        help="Verified skills.sh listing URL returned by the registry; never inferred from --repo",
    )

    args = parser.parse_args()
    csv_path = Path(args.csv).resolve()
    today_str = datetime.date.today().isoformat()

    row_data = {
        "date": today_str,
        "repo": args.repo,
        "stars": "",
        "forks": "",
        "watchers": "",
        "open_issues": "",
        "skills_sh_installs": "",
        "notes": ""
    }

    all_notes = []

    if args.offline:
        all_notes.append("offline mode")
    else:
        gh_metrics, gh_notes = fetch_github_metrics(args.repo)
        all_notes.extend(gh_notes)
        row_data.update(gh_metrics)

        ssh_installs, ssh_notes = fetch_skills_sh_installs(args.skills_sh_url)
        all_notes.extend(ssh_notes)
        row_data["skills_sh_installs"] = ssh_installs

    row_data["notes"] = "; ".join(all_notes) if all_notes else "ok"

    # Ensure parent directory exists
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    file_exists = csv_path.exists() and csv_path.stat().st_size > 0

    fieldnames = ["date", "repo", "stars", "forks", "watchers", "open_issues", "skills_sh_installs", "notes"]

    try:
        with open(csv_path, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            if not file_exists:
                writer.writeheader()
            writer.writerow(row_data)
        print(f"Metrics recorded to {csv_path}: {row_data}")
    except Exception as e:
        print(f"Error writing to CSV {csv_path}: {e}", file=sys.stderr)
        sys.exit(0)  # Tracking script never hard-fails


if __name__ == "__main__":
    main()
