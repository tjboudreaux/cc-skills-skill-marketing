# Skill Marketplace Catalog & Taxonomy

*Updated mid-2026. Derived from empirical contract checks and ecosystem research.*

This catalog classifies skill distribution surfaces into 5 distinct classes based on submission mechanics, discovery algorithms, and verification gates.

## Catalog Taxonomy & Surface Matrix

| Surface | Class | Mechanic | Submission action | Local proof command | Fit gate |
|---|---|---|---|---|---|
| **skills.sh** (Vercel) | **B** | npm-style CLI registry; leaderboard by installs | `npx -y skills@1.5.22 add . --list` (local); `npx -y skills add <owner>/<repo> --list` (remote) | `npx -y skills@1.5.22 add . --list` | Public repo; standard `skills/<name>/SKILL.md` layout |
| **LobeHub Skills Marketplace** | **B** | CLI registry via `@lobehub/market-cli` + sandbox previews | Run `bunx @lobehub/market-cli --help` to pin verbs before publish | `bunx @lobehub/market-cli --help` | Public repo; valid SKILL.md |
| **agentskill.sh** (`ags`) | **B** | CLI installer + security scoring (0–100) | Run `bunx ags --help` to pin verbs before publish | `bunx ags --help` | Public repo; security scan compliant |
| **ClawHub.ai** (OpenClaw) | **B** | Official OpenClaw CLI registry (`clawhub`) | Run `clawhub --help` to pin verbs before publish | `clawhub --help` | Target explicitly supports OpenClaw framework |
| **localskills.sh** | **B** | Private team skill installer | Team configuration / internal registry upload | Standard skill folder + project-local install | Private / team skill distribution |
| **Claude Code Plugin Marketplace** | **C** | Claude Code native `/plugin marketplace` index | Root `.claude-plugin/plugin.json` + `marketplace.json` in public Git repo | JSON valid + manifests match SKILL.md | Public Git repository with valid manifest pair |
| **ComposioHQ/awesome-claude-skills** | **D** | Curated GitHub awesome list (60k+ stars) | `gh pr create` with standard entry formatting | `gh repo view ComposioHQ/awesome-claude-skills` | High quality skill, clear value proposition, passing audit |
| **VoltAgent/awesome-openclaw-skills** | **D** | Curated GitHub list for OpenClaw | `gh pr create` with standard entry formatting | `gh repo view VoltAgent/awesome-openclaw-skills` | OpenClaw compatible skill |
| **dukelyuu/skills-marketplace** | **D** | Open-source cross-IDE marketplace list | `gh pr create` with standard entry formatting | `gh repo view dukelyuu/skills-marketplace` | Multi-agent / cross-IDE skill |
| **SkillsMP** (skillsmp.com) | **A** | Automated GitHub search scraper (1.2M+ skills) | Public repo + GitHub topics `claude-code`, `agent-skills`, `skills` | `git status` + public origin | Public GitHub repository |
| **agent-skills.cc** | **A** | Automated GitHub index | Public repo + standard skill folder | `npx -y skills@1.5.22 add . --list` | Public GitHub repository |
| **OneSkill** (oneskill.dev) | **A** | Automated GitHub code search | Public repo with standard skill layout | `npx -y skills@1.5.22 add . --list` | Public GitHub repository |
| **OpenAgentSkill** | **A** | Scraped registry match layer | Public repo + standard skill folder | `npx -y skills@1.5.22 add . --list` | Public GitHub repository |
| **claudeskills.info** | **A** | Aggregator and index for Claude skills | Public repo + standard skill folder | `npx -y skills@1.5.22 add . --list` | Public GitHub repository |
| **Skills Directory** | **A** | Catalog index with safety check | Public repo + clean security audit | `npx -y skills@1.5.22 add . --list` | Public GitHub repository |
| **Agensi** (agensi.io) | **A** | `SKILL.md` catalog aggregator | Public repo + standard skill folder | `npx -y skills@1.5.22 add . --list` | Public GitHub repository |
| **SkillHub.club** | **A** | Cross-platform comparator and index | Public repo + multi-agent compatibility | `npx -y skills@1.5.22 add . --list` | Public GitHub repository |
| **explainx.ai Skills Registry** | **E** | Manually vetted/curated registry (10k+ skills) | Manual form submission at explainx.ai | Form payload prepared | Passing full security & spec audit |
| **claudeskillsmarket.com** | **E** | Independent directory | Manual email/form submission | Listing copy prepared | Community skill |
| **Cursor Marketplace** | **E** | IDE-native plugin marketplace (Cursor 2.4+) | Form submission via cursor.com/marketplace | Manifest & listing copy prepared | Cursor plugin / rule / skill |
| **Smithery.ai / Glama MCP** | **E** | MCP Server index | N/A unless target ships an MCP server | `ls src/mcp` or `mcp.json` | MCP server component present |
| **Anthropic Reference Repo** | **E** | Reference implementation collection (`anthropics/skills`) | N/A (Anthropic internal selection) | N/A | Anthropic-curated reference standard |
| **Google Cloud /skills** | **E** | Vendor-official GCP registry (`gcloud skills`) | N/A (Vendor internal / GCP ecosystem) | N/A | GCP / BigQuery / Vertex AI specific |
| **Microsoft Azure /skills** | **E** | Vendor-official Azure registry | N/A (Vendor internal / Azure ecosystem) | N/A | Azure / .NET / M365 specific |
| **iflytek/skillhub** | **E** | Enterprise self-hosted registry | N/A (Self-hosted enterprise deployment) | N/A | On-premise enterprise installation |

---

## Marketplace Distribution Classes

### Class A — GitHub-Scraped Indexes
- **Mechanics**: Automated scrapers crawl GitHub for `SKILL.md` files, repository topics (`claude-code`, `agent-skills`), and frontmatter metadata. No direct submission flow exists.
- **Action**: Ensure repository is public on GitHub, has topics (`claude-code`, `agent-skills`, `skills`), and places skills in `skills/<name>/SKILL.md` or root `SKILL.md`.
- **Proof Command**: Local recursive Git search check: `npx -y skills@1.5.22 add . --list`.

### Class B — CLI Registries
- **Mechanics**: Package-manager style registries with CLI tools (`skills.sh`, `@lobehub/market-cli`, `ags`, `clawhub`).
- **Action**:
  - `skills.sh`: verified local proof (`npx -y skills@1.5.22 add . --list`) and remote proof (`npx -y skills add <owner>/<repo> --list`).
  - LobeHub, ags, ClawHub: mandatory first step is running `<cli> --help` to pin CLI version and verbs before publishing.
- **Proof Command**: Executing the pinned CLI list/verify command.

### Class C — Claude Code Plugin Marketplace
- **Mechanics**: Manifest-based plugin discovery built into Claude Code (`/plugin marketplace add <owner>/<repo>`).
- **Action**: Generate `.claude-plugin/plugin.json` and `marketplace.json` at root matching `SKILL.md` frontmatter.
- **Proof Command**: JSON syntax and manifest field consistency validation.

### Class D — Curated Awesome Lists via `gh` PR
- **Mechanics**: High-star GitHub repositories maintained via Pull Requests.
- **Action**: Fork target repo, format entry matching existing patterns, submit PR via `gh pr create`.
- **Proof Command**: `gh pr view <pr-url>` returning active open status.

### Class E — Manual / Form / Vendor N/A
- **Mechanics**: Web forms, manual reviews, or specialized platform ecosystem requirements.
- **Action**: Prepare structured submission payload for manual operator paste or form upload. Skip N/A vendor platforms with explicit reasoning.
- **Proof Command**: Verified submission copy payload output.

---

## Proof Limits & Verification Rules

Every proof command is a deterministic local or CLI check proving source, package, discovery, or installer compatibility.

- **Proof ≠ Remote Listing**: A passing local proof command demonstrates package and spec compliance. It does NOT claim that a remote marketplace has indexed, ranked, or approved the skill.
- **One Canonical Repo**: Always maintain one canonical source repo per skill (e.g. `skills/<name>/SKILL.md`). Never create separate forks or branches for individual marketplaces.
- **CLI Safety Rule**: Never hardcode unverified CLI publish verbs as facts. Always run `<cli> --help` to verify supported verbs and arguments first.
