#!/usr/bin/env python3
"""Shared submission-tracker schema and status validation."""
from __future__ import annotations

from collections.abc import Iterable, Mapping

TRACKER_HEADER = (
    "surface",
    "class",
    "mechanic",
    "action",
    "status",
    "listing_or_pr_url",
    "submitted",
    "verified",
    "last_checked",
    "notes",
)

# ``not-supported`` is distinct from ``failed``: it means the surface or its
# currently available tooling cannot perform the requested operation. A failed
# operation is one that was supported and attempted but did not succeed.
TRACKER_STATUSES = frozenset(
    {
        "verified",
        "submitted",
        "ready",
        "blocked-human",
        "blocked-auth",
        "skipped-fit",
        "not-applicable",
        "not-supported",
        "failed",
        "todo",
    }
)


def validate_rows(
    rows: Iterable[Mapping[str, str]], *, expected_surfaces: int | None = None
) -> list[str]:
    """Return deterministic validation errors for tracker rows."""
    errors: list[str] = []
    seen: set[str] = set()
    row_count = 0

    for row_number, row in enumerate(rows, start=2):
        row_count += 1
        surface = row.get("surface", "").strip()
        status = row.get("status", "").strip()
        if not surface:
            errors.append(f"row {row_number}: surface is empty")
        elif surface in seen:
            errors.append(f"row {row_number}: duplicate surface {surface!r}")
        else:
            seen.add(surface)
        if status not in TRACKER_STATUSES:
            errors.append(
                f"row {row_number}: unsupported status {status!r}; "
                f"expected one of {', '.join(sorted(TRACKER_STATUSES))}"
            )
        if status in {"verified", "submitted"} and not row.get(
            "listing_or_pr_url", ""
        ).strip():
            errors.append(
                f"row {row_number}: {status} requires listing_or_pr_url"
            )

    if expected_surfaces is not None and row_count != expected_surfaces:
        errors.append(
            f"expected {expected_surfaces} tracker rows, found {row_count}"
        )
    return errors
