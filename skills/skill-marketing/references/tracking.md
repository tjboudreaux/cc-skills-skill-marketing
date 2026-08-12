# Skill Adoption & Metrics Tracking

This reference defines the metrics tracking model, measurement methods, and KPI benchmarks for agent skills.

---

## 1. Tracking Cadence & Workflow

- **Initial Baseline (Day 0)**: Run `scripts/track_metrics.py --repo <owner/repo>` immediately following launch or distribution setup.
- **Weekly Review (Day 7, 14, 21, 28)**: Run tracking script weekly to append snapshot rows to `skill-marketing-metrics.csv`.
- **Monthly Analysis (Day 30, 60, 90)**: Evaluate adoption velocity against KPI benchmarks.

---

## 2. Core Metrics & Measurement Methods

| Metric | Source / Method | Access Requirement | Meaning |
|---|---|---|---|
| **Stars** | `gh api repos/{owner}/{repo}` | Public | Developer interest & bookmarking |
| **Forks** | `gh api repos/{owner}/{repo}` | Public | Ecosystem reuse / adaptation |
| **Watchers** | `gh api repos/{owner}/{repo}` | Public | Active followers |
| **Open Issues** | `gh api repos/{owner}/{repo}` | Public | User feedback & bug volume |
| **Repo Views / Traffic** | `gh api repos/{owner}/{repo}/traffic/views` | Push access required | Total page views & unique visitors |
| **skills.sh Installs** | Explicit `--skills-sh-url` returned by skills.sh or a verified page | Public web scrape / HTML inspect | Cumulative CLI installs via `npx skills add`; skip when no direct URL is available |
| **Directory Listings Live** | `submission-tracker.csv` manual audit | Public | Number of verified live marketplace listings |
| **Curated List PRs Merged** | GitHub PR status check | Public | Inclusion in awesome-lists |

*Note on Traffic API*: `gh api repos/{owner}/{repo}/traffic/views` requires push/write permissions on the repository. If run without push access, the API call will fail gracefully, and traffic view fields will remain empty.

---

## 3. skills.sh Leaderboard Spot Checks

Because `skills.sh` surfaces a public leaderboard of top-installed skills, track relative category positioning only when a direct result is returned:
1. Search `https://skills.sh/` for the skill name.
2. Record the direct result URL and category rank if the platform returns them.
3. If no direct result is returned, record the check as unavailable; do not derive a URL or rank from the repository slug.

---

## 4. KPI Benchmarks Matrix (Day 0 / 30 / 90)

Modeled on standard directory submission growth curves:

| Metric | Day 0 (Launch) | Day 30 (Growth) | Day 90 (Maturity) |
|---|---|---|---|
| **GitHub Stars** | 5 – 25 | 50 – 250 | 250 – 1,000+ |
| **skills.sh Installs** | 10 – 100 | 1,000 – 10,000 | 10,000 – 100,000+ |
| **Live Listings (Class A & B)** | 5 – 10 | 12 – 18 | 20+ |
| **Curated Lists (Class D)** | 1 submitted | 2–3 merged | 3+ active |
| **Submission Tracker Status** | `submitted` | `verified` | Fully maintained |
