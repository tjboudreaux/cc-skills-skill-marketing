"""Unit tests for evaluation schema and dataset validation."""
import hashlib
import json
import pytest
from pathlib import Path
from evals.dataset import load_manifest, load_records
from evals.tiers import smoke_ids


@pytest.mark.unit
def test_dataset_record_counts():
    records = load_records()
    assert len(records) == 24
    
    suites = {r.suite for r in records}
    assert suites == {"routing", "audit", "optimization", "distribution", "adversarial"}
    
    unique_ids = {r.id for r in records}
    assert len(unique_ids) == 24


@pytest.mark.unit
def test_smoke_ids_count_and_validity():
    s_ids = smoke_ids()
    assert len(s_ids) == 8
    
    records = load_records()
    record_ids = {r.id for r in records}
    for sid in s_ids:
        assert sid in record_ids


@pytest.mark.unit
def test_fixtures_and_manifests_count():
    fixtures_dir = Path("evals/fixtures/repos")
    manifests_dir = Path("evals/fixtures/manifests")
    
    fixtures = [d.name for d in fixtures_dir.iterdir() if d.is_dir()]
    assert len(fixtures) == 7
    
    for fix_id in fixtures:
        manifest = load_manifest(fix_id)
        assert manifest.fixture_id == fix_id


@pytest.mark.unit
def test_router_catalog_validity():
    cat_path = Path("evals/fixtures/router_catalog.json")
    assert cat_path.exists()
    
    data = json.loads(cat_path.read_text(encoding="utf-8"))
    assert len(data) == 8
    
    names = {item["name"] for item in data}
    assert "skill-marketing" in names
    assert "directory-submissions" in names
    assert "awesome-readme" in names

    assert hashlib.sha256(cat_path.read_bytes()).hexdigest() == (
        "1d824ec84b12a72a778c151c9e49bd7ad18900435d09042f5b0b1d27c800c2f4"
    )
