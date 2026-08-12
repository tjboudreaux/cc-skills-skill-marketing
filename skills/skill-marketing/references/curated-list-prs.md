# Curated List PR Playbook (Class D)

The tracker currently supports one curated list with a documented public PR workflow: `ComposioHQ/awesome-claude-skills`.

## Target List

| List repository | Focus / criteria | Expected format |
|---|---|---|
| `ComposioHQ/awesome-claude-skills` | Claude skills for enterprise, SaaS, productivity, and development | Match the nearest README entries: category, repository link, concise description, and install command |

## Submission Workflow

### 1. Inspect the target repository

```console
gh repo view ComposioHQ/awesome-claude-skills --json url,visibility,defaultBranchRef
```

Confirm the repository is public and inspect the nearest three entries in the relevant `README.md` category. Copy their bullet, link, punctuation, and install-command conventions exactly; never invent list formatting.

### 2. Prepare one branch and entry

```console
gh repo fork ComposioHQ/awesome-claude-skills --clone --default-branch-only
cd awesome-claude-skills
git checkout -b add-<skill-name>
```

Add one entry in the correct category. The description must match the target skill's `SKILL.md` frontmatter and the repository must be the canonical source. Do not add claims about ranking, approval, security review, or install counts.

### 3. Create one non-merge PR

```console
git add README.md
git commit -m "feat: add <skill-name> to <category>"
git push origin add-<skill-name>
gh pr create --repo ComposioHQ/awesome-claude-skills \
  --title "feat: add <skill-name> to <category>" \
  --body "$(cat <<'EOF'
### Skill Submission

- **Skill Name**: <Skill Name>
- **Repository**: <canonical repository URL>
- **Description**: <one sentence matching SKILL.md>
- **Install Command**: `npx -y skills@1.5.22 add <owner>/<repo>`

### Verification
- [x] SKILL.md follows the Agent Skills format
- [x] Frontmatter description matches the repository purpose
- [x] LICENSE is present at repository root
EOF
)"
```

Record the exact PR URL returned by `gh pr create` immediately. A submitted PR is not maintainer acceptance; use `gh pr view <pr-url>` to record the current state.

## Rules

1. Submit exactly one PR for this list; never batch unrelated skills.
2. Never reopen a closed or rejected PR. Record the maintainer outcome and stop.
3. Keep the description faithful to `SKILL.md` and the repository README.
4. Never record a guessed PR URL or claim inclusion until the target repository returns direct evidence.
