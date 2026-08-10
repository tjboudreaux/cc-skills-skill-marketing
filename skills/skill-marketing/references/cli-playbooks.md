# CLI Registry Playbooks (Class B Surfaces)

This guide provides step-by-step instructions for publishing and verifying agent skills across Class B CLI registries.

---

## Safety Rule for CLI Registries

Before running any CLI publication command for LobeHub, ags, or ClawHub:
1. **Mandatory First Step**: Run `<cli> --help` to inspect available flags, verbs, and authentication requirements.
2. **Pin Version & Verb**: Log the exact version (e.g. `ags v1.2.0`) and verified verb in the submission tracker notes before executing.
3. **Never Guess Verbs**: If a CLI lacks a remote publish command, fall back to Class A (scraped index) or Class C (plugin marketplace) discovery workflows.

---

## Surface 1: skills.sh (Vercel)

`skills.sh` is an npm-style package registry for agent skills powered by Vercel and GitHub.

### Step 1: Local Discovery Verification
Verify local discovery and standard skill layout:
```console
npx -y skills@1.5.22 add . --list
```
*Expected Output*: The local skill name appears in the discovered list.

### Step 2: Remote Publishing & Discovery
`skills.sh` automatically indexes public GitHub repositories that contain valid `SKILL.md` structures. To verify remote publication once pushed to GitHub:
```console
npx -y skills@1.5.22 add <owner>/<repo> --list
```
*Example*:
```console
npx -y skills@1.5.22 add tjboudreaux/cc-skills-skill-marketing --list
```

### Step 3: Leaderboard & Install Verification
1. Visit `https://skills.sh/` and search for `<owner>/<repo>` or skill name.
2. Note the cumulative install count and leaderboard position.
3. Record the listing URL `https://skills.sh/<owner>/<repo>` in `submission-tracker.csv`.

---

## Surface 2: LobeHub Skills Marketplace (`@lobehub/market-cli`)

### Step 1: CLI Pinning
Run `--help` to pin version and capabilities:
```console
bunx @lobehub/market-cli --help
```
Record CLI output in tracking notes.

### Step 2: Verification & Publish
1. Verify manifest structure (`.claude-plugin/plugin.json` and `marketplace.json`).
2. Execute only the exact publication verb recorded from `--help`; do not substitute an assumed verb.
3. Verify listing on `https://market.lobehub.com/s/skills`.

---

## Surface 3: agentskill.sh (`ags`)

### Step 1: CLI Pinning
Run `--help` to pin version and security inspection flags:
```console
bunx ags --help
```

### Step 2: Security Pre-check & Publish
1. Run local security pre-check if supported by `ags`.
2. Execute only the exact publication verb recorded from `--help`.
3. Verify listing and security score (0–100) on `https://agentskill.sh/`.

---

## Surface 4: ClawHub.ai (OpenClaw `clawhub`)

*Applicable only for skills explicitly targeting the OpenClaw agent framework.*

### Step 1: CLI Pinning
Verify `clawhub` is installed and pin available verbs:
```console
clawhub --help
```

### Step 2: Publish & Verification
1. Ensure `SKILL.md` contains OpenClaw compatible tool declarations.
2. Execute only the exact publication verb recorded from `--help`.
3. Verify listing at `https://clawhub.ai/`.

---

## Summary of Verification Commands

| Surface | Local Pre-Check Command | Remote Verification Command |
|---|---|---|
| **skills.sh** | `npx -y skills@1.5.22 add . --list` | `npx -y skills add <owner>/<repo> --list` |
| **LobeHub** | `bunx @lobehub/market-cli --help` | Check `https://market.lobehub.com/` |
| **agentskill.sh** | `bunx ags --help` | Check `https://agentskill.sh/` |
| **ClawHub** | `clawhub --help` | Check `https://clawhub.ai/` |
