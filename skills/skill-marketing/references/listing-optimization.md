# Skill Listing & Surface Optimization (ASO for Skills)

App Store Optimization (ASO) for Agent Skills involves optimizing the discoverability, trigger accuracy, and trust signals across GitHub, scraped indexes, and registry search engines.

---

## 1. Frontmatter Description Optimization (The Trigger Surface)

The `description` field in `SKILL.md` frontmatter serves a dual role:
1. **Search Discovery**: Indexed by search engines on SkillsMP, LobeHub, and skills.sh.
2. **Agent Triggering**: Read by LLMs to decide when to activate the skill.

### Optimization Rules
- **Length Constraint**: MUST be ≤1024 characters (enforced by `skills-ref` spec).
- **Structure**:
  - **Sentence 1**: Precise statement of primary capability.
  - **Sentence 2**: "Use when..." primary triggers.
  - **Sentence 3**: "Also use when..." secondary phrases, synonyms, and keywords.
- **Triggers**: Include direct user intent phrases ("market my skill", "publish skill", "audit skill").
- **Keywords**: Include ecosystem terminology (e.g. `skills.sh`, `LobeHub`, `SkillsMP`, `Claude Code plugin`).

### Example (Good vs Bad)

❌ **Bad**:
```yaml
description: A tool to market skills on marketplaces.
```
*(Too short, lacks trigger phrases, poor search relevance)*

✅ **Good**:
```yaml
description: Audits publishability, optimizes listing metadata, distributes agent skills across supported public surfaces, and tracks adoption metrics. Use when asked to market a skill, publish to skills.sh or LobeHub, prepare Claude plugin or curated-list submissions, optimize SKILL.md metadata, or track skill install stats. Also use when looking for skill ASO, marketplace submission, or skill directory discovery.
```

---

## 2. README.md Install Command Optimization

Class A scrapers surface the target repository's `README.md` as the primary product page.

### Required Install Blocks
The README MUST include copy-pasteable installation commands for all major mechanisms:

```markdown
## Quick Start

Install via `skills.sh`:
```console
npx -y skills@1.5.22 add <owner>/<repo> --agent claude-code --skill <skill-name> --yes
```

Install via Claude Code plugin marketplace:
```console
/plugin marketplace add <owner>/<repo>
```

Install locally for development:
```console
npx -y skills@1.5.22 add . --agent claude-code --skill <skill-name> --yes
```
```

---

## 3. GitHub Repository Metadata

Automated scrapers (SkillsMP, agent-skills.cc) filter GitHub by repository topics and metadata.

### Topic Configuration Command
Execute via `gh` CLI:
```console
gh repo edit --add-topic claude-code \
             --add-topic agent-skills \
             --add-topic skills \
             --add-topic <domain-topic-1> \
             --add-topic <domain-topic-2>
```

### Repo Description Command
Set repository description to match the first sentence of `SKILL.md` frontmatter:
```console
gh repo edit --description "<First sentence of SKILL.md frontmatter description>"
```

---

## 4. Trust Signals & Security Compliance

Security scanners (Palo Alto Unit 42, Alibaba Cloud Security, Palo Alto Unit 42 analysis) flag suspicious repositories. High trust signals improve directory acceptance and search ranking.

### Required Trust Signals
1. **LICENSE File**: Standard open-source license (e.g. MIT, Apache-2.0) present at repo root.
2. **Zero Obfuscated Payloads**: No compiled binaries (`.exe`, `.so`), obfuscated JS/Python, or hidden base64 scripts.
3. **Checksum Sidecars**: Every bundled archive asset (e.g. `assets/tool.zip`) MUST have a `.sha256` sidecar file containing its SHA-256 hash.
4. **Pinned Tool Versions**: Scripts and installation commands must specify pinned tool versions (e.g. `skills@1.5.22`).
5. **No Tracked Junk**: Clean repo hygiene — `.gitignore` excluding `__pycache__`, `.DS_Store`, `*.pyc`, `.env`.
