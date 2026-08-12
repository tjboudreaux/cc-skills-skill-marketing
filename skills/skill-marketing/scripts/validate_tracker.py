#!/usr/bin/env python3
"""Validate submission-tracker.csv shape, row count, and status values."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from tracker_contract import TRACKER_HEADER, validate_rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tracker", type=Path, required=True)
    parser.add_argument("--expected-surfaces", type=int, default=14)
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args()

    if not args.tracker.exists():
        result = {"tracker": str(args.tracker), "errors": ["file does not exist"]}
        _print(result, args.as_json)
        return 2

    try:
        with args.tracker.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            header = tuple(reader.fieldnames or ())
            rows = list(reader)
    except (OSError, csv.Error) as exc:
        result = {"tracker": str(args.tracker), "errors": [str(exc)]}
        _print(result, args.as_json)
        return 2

    errors: list[str] = []
    if header != TRACKER_HEADER:
        errors.append(
            "header mismatch: expected "
            + ",".join(TRACKER_HEADER)
            + "; found "
            + ",".join(header)
        )
    errors.extend(validate_rows(rows, expected_surfaces=args.expected_surfaces))
    result = {
        "tracker": str(args.tracker),
        "rows": len(rows),
        "errors": errors,
        "passed": not errors,
    }
    _print(result, args.as_json)
    if errors:
        return 1
    return 0


def _print(result: dict[str, object], as_json: bool) -> None:
    if as_json:
        print(json.dumps(result, indent=2))
        return
    if result.get("passed"):
        print(
            f"Tracker valid: {result['rows']} rows, "
            f"status enum and header passed."
        )
    else:
        for error in result.get("errors", []):
            print(f"ERROR: {error}", file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())
