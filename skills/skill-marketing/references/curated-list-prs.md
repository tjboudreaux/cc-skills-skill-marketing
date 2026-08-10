# Curated List PR Playbook (Class D Surfaces)

This playbook details how to submit Pull Requests to curated awesome-lists on GitHub using `gh` CLI.

---

## Target Lists Taxonomy

| List Repository | Focus / Criteria | Expected Format |
|---|---|---|
| `ComposioHQ/awesome-claude-skills` | Enterprise, SaaS, productivity, and dev skills for Claude | Markdown list entry with link, description, and install command |
| `VoltAgent/awesome-openclaw-skills` | OpenClaw agent skills and tools | Categorized markdown table or bullet |
| `dukelyuu/skills-marketplace` | Cross-IDE / multi-agent skills | Category section bullet with repo link |

---

## 4-Step Submission Workflow

### Step 1: Fork and Clone Repository
Use `gh` to fork and clone the target repository:
```console
gh repo fork <target-repo> --clone --default-branch-only
cd <repo-name>
```
*Example*:
```console
gh repo fork ComposioHQ/awesome-claude-skills --clone --default-branch-only
cd awesome-claude-skills
```

### Step 2: Extract Formatting Patterns
Inspect the nearest 3 existing entries in the target file (usually `README.md`) to mirror formatting exactly:
- Check bullet style (`- [` vs `* [`)
- Check link style (`[Skill Name](url) - Description.`)
- Check category placement (e.g. `## Marketing` vs `## Developer Tools`)
- Check install code snippet inclusion

*Rule*: Never guess or invent entry formatting. Copy existing entry syntax verbatim.

### Step 3: Add Entry & Commit
1. Edit `README.md` to insert the new entry in alphabetical order under the correct category.
2. Ensure description matches the SKILL.md frontmatter description (or first sentence thereof).
3. Commit change:
```console
git checkout -b add-<skill-name>
git add README.md
git commit -m "feat: add <skill-name> to <category>"
git push origin add-<skill-name>
```

### Step 4: Submit PR with `gh`
Create Pull Request using `gh pr create`:
```console
gh pr create --repo <target-repo> \
  --title "feat: add <skill-name> to <category>" \
  --body "$(cat <<'EOF'
### Skill Submission

- **Skill Name**: <Skill Name>
- **Repository**: <Repo URL>
- **Description**: <1-sentence description matching SKILL.md>
- **Install Command**: `npx -y skills add <owner>/<repo>`

### Verification
- [x] SKILL.md complies with Agent Skills spec
- [x] Frontmatter description matches repository purpose
- [x] LICENSE is present in root repository
EOF
)"
```

---

## Strict Rules for Curated List PRs

1. **One PR Per List**: Submit exactly one PR per repository. Never batch multiple skills into a single PR.
2. **Never Re-open Closed PRs**: If maintainers close or reject a PR, respect their decision. Update internal tracking notes with the reason.
3. **Log PR URL**: Immediately record the submitted PR URL (e.g. `https://github.com/ComposioHQ/awesome-claude-skills/pull/123`) in `submission-tracker.csv`.
4. **Description Fidelity**: Ensure the description in the PR and README matches the author's SKILL.md frontmatter. Never inflate capabilities.
