# Skill Marketplace Catalog & Taxonomy

*Contracts checked 2026-08-11.*

This catalog tracks 14 surfaces with a documented public discovery, CLI, plugin, curated-PR, or manual submission path. Private, vendor-only, and framework-specific registries are intentionally outside the tracker.

## Catalog Taxonomy & Surface Matrix

| Surface | Class | Mechanic | Submission action | Local proof command | Fit gate |
|---|---|---|---|---|---|
| **skills.sh** (Vercel) | **B** | npm-style CLI registry and install leaderboard | Verify local discovery, then verify the canonical public repository | `npx -y skills@1.5.22 add . --list` | Public repository with `skills/<name>/SKILL.md` |
| **LobeHub Skills Marketplace** | **B** | CLI registry with marketplace previews | Run version/help probes; publish only arguments shown by `skill publish --help` | `bunx @lobehub/market-cli --help` | Public repository with valid `SKILL.md` |
| **Claude Code Plugin Marketplace** | **C** | Claude Code native `/plugin marketplace` discovery | Generate and validate `.claude-plugin/plugin.json`, `marketplace.json`, and `skills-lock.json` | `python3 scripts/gen_manifests.py --repo <repo> --check` | Public repository with matching manifests |
| **ComposioHQ/awesome-claude-skills** | **D** | Curated GitHub list | Inspect neighboring entries and create one non-merge PR with `gh` | `gh repo view ComposioHQ/awesome-claude-skills` | Public repository, passing audit, maintainer review |
| **SkillsMP** (skillsmp.com) | **A** | Automated GitHub search scraper | Keep the canonical repository public and add relevant GitHub topics | `gh repo view <owner>/<repo> --json visibility,repositoryTopics` | Public GitHub repository |
| **agent-skills.cc** | **A** | Automated GitHub index | Maintain the standard skill layout in the public repository | `npx -y skills@1.5.22 add . --list` | Public GitHub repository |
| **OneSkill** (oneskill.dev) | **A** | Automated GitHub code search | Maintain the standard skill layout and the `oneskill` topic | `npx -y skills@1.5.22 add . --list` | Public GitHub repository |
| **OpenAgentSkill** | **A** | Scraped registry match layer | Prepare the public repository and use the documented submission form when available | `npx -y skills@1.5.22 add . --list` | Public GitHub repository |
| **claudeskills.info** | **A** | Claude skill aggregator | Prepare the public repository and use the documented submission form | `npx -y skills@1.5.22 add . --list` | Public GitHub repository |
| **Skills Directory** | **A** | Catalog index with a safety check | Prepare the public repository and complete the authenticated submission form | `npx -y skills@1.5.22 add . --list` | Public repository and clean audit |
| **Agensi** (agensi.io) | **A** | `SKILL.md` catalog aggregator | Maintain a public canonical repository for crawler discovery | `npx -y skills@1.5.22 add . --list` | Public GitHub repository |
| **SkillHub.club** | **A** | Cross-platform comparator and index | Use the CLI publish flow when authenticated; otherwise rely on public discovery | `npx -y skills@1.5.22 add . --list` | Public repository with compatible skill metadata |
| **explainx.ai Skills Registry** | **E** | Manually reviewed registry | Prepare the structured payload and submit it through the authenticated form | Form payload emitted by `distribute_skill.py` | Passing audit and manual review |
| **Cursor Marketplace** | **E** | IDE-native plugin marketplace | Prepare the root plugin manifest and submit through the publisher form | Root `plugin.json` plus generated manifests | Cursor-compatible plugin metadata |

## Marketplace Distribution Classes

### Class A — GitHub-Scraped Indexes
- **Mechanics**: Automated services crawl public GitHub repositories for `SKILL.md`, topics, and frontmatter metadata. They do not return a verified listing during a local run.
- **Action**: Keep one canonical repository public, use `skills/<name>/SKILL.md`, and add only evidence-backed topics.
- **Proof**: `npx -y skills@1.5.22 add . --list` proves the local source layout. `gh repo view` proves public metadata when a canonical owner/repo is supplied.

### Class B — CLI Registries
- **Mechanics**: Package-manager style registries expose CLI commands for discovery or publication.
- **Action**:
  - `skills.sh`: run the pinned local and remote discovery commands.
  - LobeHub: run `--version`, `--help`, and `skill publish --help`; execute publication only when the help output documents the arguments and authentication is available.
- **Proof**: Record the exact command, exit code, and any URL returned by the CLI. A successful help probe is not a listing.

### Class C — Claude Code Plugin Marketplace
- **Mechanics**: Manifest-based discovery built into Claude Code (`/plugin marketplace add <owner>/<repo>`).
- **Action**: Generate `.claude-plugin/plugin.json`, `marketplace.json`, and `skills-lock.json` from the canonical skill source, then validate byte-for-byte consistency.
- **Proof**: JSON syntax, manifest consistency, and the pinned install command. None proves maintainer approval or ranking.

### Class D — Curated GitHub Lists via `gh` PR
- **Mechanics**: A human-maintained GitHub repository accepts formatted pull requests.
- **Action**: Inspect the target list, prepare one entry matching local conventions, create one non-merge PR, and record the exact PR URL.
- **Proof**: `gh pr view <pr-url>` returning the current PR state. A submitted PR is not acceptance.

### Class E — Manual / Form Submission
- **Mechanics**: Authenticated forms and human review.
- **Action**: Emit a copy-paste payload containing the canonical URL, description, install command, license, and audit evidence. Do not claim submission until a human or platform returns a URL.
- **Proof**: The payload and any exact returned URL recorded in the tracker.

## Proof Limits & Verification Rules

Every proof command is a deterministic local or CLI check proving source, package, discovery, or installer compatibility.

- **Proof is not a remote listing**: A passing local proof does not claim that a marketplace indexed, ranked, approved, or reviewed the skill.
- **One canonical repository**: Maintain one source repo per skill (`skills/<name>/SKILL.md`). Never fork or split the skill for a marketplace.
- **CLI safety**: Never hardcode an unverified publish verb. Run the pinned CLI's help command first and execute only documented arguments.
- **Exact URLs only**: Store a listing or PR URL only when the platform or `gh` returns that URL directly. Never derive one from a guessed slug.
