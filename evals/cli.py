"""Run smoke, nightly, or release live evaluations for skill-marketing."""
from __future__ import annotations
import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from evals.config import JUDGE_MODEL, TARGET_MODEL
from evals.dataset import load_records
from evals.runner import CONFIG_HASH
from evals.tiers import select_tier
from evals.live import run_live

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tier", choices=("smoke", "nightly", "release"), required=True)
    parser.add_argument("--report-dir", type=Path, default=Path("evals/reports/raw"))
    args = parser.parse_args(argv)
    try:
        report, status = run_live(args.tier, args.report_dir, os.environ.get("EVAL_BASELINE_REF"))
    except Exception as exc:
        args.report_dir.mkdir(parents=True, exist_ok=True)
        now = datetime.now(timezone.utc)
        failure = {
            "schema_version": 1,
            "tier": args.tier,
            "created_at": now.isoformat(),
            "config_hash": CONFIG_HASH,
            "models": {"target": TARGET_MODEL, "judge": JUDGE_MODEL},
            "selected_record_ids": [r.id for r in select_tier(args.tier, load_records()).records],
            "runs": [],
            "routing": [],
            "metric_results": [],
            "cost_usd": 0.0,
            "baseline_status": "NotStarted",
            "passed": False,
            "error": {"type": type(exc).__name__, "message": str(exc)}
        }
        path = args.report_dir / f"tier-{args.tier}-{now.strftime('%Y%m%dT%H%M%S.%fZ')}.json"
        with path.open("x", encoding="utf-8") as handle:
            json.dump(failure, handle, indent=2)
            handle.write("\n")
        print(f"evals: {exc}; raw failure report: {path}", file=sys.stderr)
        return 2
    print(f"{args.tier}: {'passed' if status == 0 else 'failed'}; cost=${report.get('cost_usd', 0.0):.2f}")
    return status

if __name__ == "__main__":
    raise SystemExit(main())
