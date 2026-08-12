# Skill Marketing

Skill Marketing is an Agent Skill that audits publishability, optimizes listing surfaces, distributes to skill marketplaces across all distribution classes (discoverability scrapers, CLI registries, Claude Code plugin marketplace, curated list PRs, manual submissions), and tracks adoption metrics for agent skills.

## Quick start

Install the skill from GitHub or local source:

```console
npx -y skills@1.5.22 add tjboudreaux/cc-skills-skill-marketing --agent claude-code --skill skill-marketing --yes
```

Or install via Claude Code plugin marketplace:

```console
/plugin marketplace add tjboudreaux/cc-skills-skill-marketing
```

Or install locally for development:

```console
npx -y skills@1.5.22 add . --agent claude-code --skill skill-marketing --yes
```

Ask to market a skill:

> Audit and market my skill repo at ./my-skill-repo for maximum distribution and discoverability.

Ask to audit publishability:

> Audit ./my-skill-repo for marketplace readiness and fix any blocking findings.

Ask to track adoption:

> Track adoption metrics and install stats for tjboudreaux/my-skill-repo.

## What it does

1. **Publishability Audit**: `scripts/audit_skill.py` scans frontmatter, allowed fields, description triggers, license, plugin manifests, lockfile, README install commands, and file hygiene for standard skill conventions.
2. **Listing Optimization**: Rewrites SKILL.md frontmatter description for trigger discovery and ASO; updates GitHub topics and repo description for scraper visibility; ensures trust signals (.sha256 sidecars, zero binary blobs).
3. **Supported Distribution**: Maps targets across 5 marketplace classes and 14 tracked public surfaces (A: Scraped indexes, B: CLI registries, C: Claude Code plugin marketplace, D: the Composio curated-list PR, E: explainx.ai and Cursor form flows).
4. **Adoption Tracking**: `scripts/track_metrics.py` logs GitHub stars, forks, watchers, open issues, and registry install metrics to a CSV tracker with weekly review cadences.

## Package layout

- [`SKILL.md`](skills/skill-marketing/SKILL.md) defines the workflow, trigger boundaries, and execution steps.
- [`audit_skill.py`](skills/skill-marketing/scripts/audit_skill.py) audits skill publishability and standards compliance.
- [`gen_manifests.py`](skills/skill-marketing/scripts/gen_manifests.py) generates `.claude-plugin/*.json` manifests and `skills-lock.json`.
- [`track_metrics.py`](skills/skill-marketing/scripts/track_metrics.py) tracks stars, forks, issues, and install metrics.
- [`references/`](skills/skill-marketing/references/) contains catalog, playbooks, ASO, PR, and metric tracking guidance.
- [`assets/submission-tracker.csv`](skills/skill-marketing/assets/submission-tracker.csv) is the 14-surface tracking template.

Plugin metadata lists Skill Marketing as version `1.0.0`.

## Validate and evaluate

Use Python 3.12, [uv](https://docs.astral.sh/uv/), and Node.js with `npx`.

Install dependencies and run offline checks:

```console
uv sync --frozen
uv run skills-ref validate skills/skill-marketing
uv run pytest -m unit -q
uv run pytest -m compatibility -q
```

The live evaluation suite requires `ANTHROPIC_API_KEY` and `OPENAI_API_KEY`:

```console
uv run python -m evals.cli --tier smoke --report-dir evals/reports/raw
uv run python -m evals.cli --tier nightly --report-dir evals/reports/raw
uv run python -m evals.cli --tier release --report-dir evals/reports/raw
```

## Package and compatibility

Build the deterministic distribution:

```console
uv run python tools/package_skill.py skills/skill-marketing dist
```

The command writes `dist/skill-marketing.skill` and its SHA-256 checksum.

Read [`marketplace-catalog.md`](skills/skill-marketing/references/marketplace-catalog.md) for surface specifications and local proof commands.

## Support, security, and license

Send support requests and private security reports to `travis@azragames.com`.

Skill Marketing is licensed under the [MIT License](LICENSE).
