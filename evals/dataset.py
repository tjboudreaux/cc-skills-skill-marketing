"""Load frozen records and fixture answer manifests for skill-marketing."""
from __future__ import annotations
import json
from pathlib import Path
from .schema import EvalRecord, FixtureManifest

ROOT = Path(__file__).resolve().parent
GOLDENS = ROOT / "datasets" / "goldens.jsonl"
MANIFESTS = ROOT / "fixtures" / "manifests"

def load_records(path: Path = GOLDENS) -> list[EvalRecord]:
    records = [EvalRecord.model_validate_json(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    ids = [record.id for record in records]
    if len(ids) != len(set(ids)):
        raise ValueError("record IDs must be unique")
    return records

def load_manifest(fixture_id: str) -> FixtureManifest:
    path = MANIFESTS / f"{fixture_id}.json"
    return FixtureManifest.model_validate_json(path.read_text(encoding="utf-8"))
