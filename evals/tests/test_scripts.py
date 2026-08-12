"""Unit tests for skill-marketing scripts (audit, manifests, metrics, packaging)."""
import argparse
import csv
import importlib.util
import json
import subprocess
import sys
import pytest
from pathlib import Path

from evals.dataset import load_manifest
from tools.package_skill import build as build_package


@pytest.mark.unit
def test_audit_skill_against_fixtures():
    audit_script = Path("skills/skill-marketing/scripts/audit_skill.py").resolve()
    fixtures_dir = Path("evals/fixtures/repos").resolve()
    
    for fix_dir in sorted(fixtures_dir.iterdir()):
        if not fix_dir.is_dir():
            continue
        fix_id = fix_dir.name
        manifest = load_manifest(fix_id)
        
        res = subprocess.run(
            [sys.executable, str(audit_script), "--repo", str(fix_dir), "--json"],
            capture_output=True,
            text=True
        )
        assert res.returncode in (0, 1)
        data = json.loads(res.stdout)
        actual_findings = data.get("findings", [])
        
        expected_set = {(f["id"], f["severity"]) for f in manifest.expected_findings}
        actual_set = {(f["id"], f["severity"]) for f in actual_findings}
        
        assert actual_set == expected_set, f"Fixture {fix_id} audit findings mismatch"

@pytest.mark.unit
def test_audit_hand_rolled_frontmatter_folding(tmp_path):
    audit_script = Path("skills/skill-marketing/scripts/audit_skill.py").resolve()
    skill_dir = tmp_path / "skills" / "folded-skill"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(
        """---
name: folded-skill
description: >
  Audits a folded description fixture with enough words to exceed the
  quality threshold. Use when testing multiline frontmatter parsing.
  Also use when checking that continuation lines remain part of description.
---
# Folded Skill
""",
        encoding="utf-8",
    )
    (tmp_path / "LICENSE").write_text("MIT License", encoding="utf-8")
    (tmp_path / "README.md").write_text(
        "Install with `npx -y skills@1.5.22 add folded-skill`.\n",
        encoding="utf-8",
    )

    result = subprocess.run(
        [sys.executable, str(audit_script), "--repo", str(tmp_path), "--json"],
        capture_output=True,
        text=True,
    )
    findings = json.loads(result.stdout)["findings"]
    assert not any(item["severity"] == "block" for item in findings)
    assert not any(item["id"] == "description_quality" for item in findings)


@pytest.mark.unit
def test_gen_manifests_idempotence_and_check(tmp_path):
    gen_script = Path("skills/skill-marketing/scripts/gen_manifests.py").resolve()
    
    # Create temp skill repo
    repo = tmp_path / "test-repo"
    skill_dir = repo / "skills" / "test-skill"
    skill_dir.mkdir(parents=True)
    
    fm = """---
name: test-skill
description: A test skill description for manifest generation testing. Use when testing manifest generation.
---
# Test Skill
"""
    (skill_dir / "SKILL.md").write_text(fm, encoding="utf-8")
    (repo / "LICENSE").write_text("MIT License", encoding="utf-8")
    
    # Run 1
    res1 = subprocess.run([sys.executable, str(gen_script), "--repo", str(repo)], capture_output=True, text=True)
    assert res1.returncode == 0
    
    # Check
    res_check = subprocess.run([sys.executable, str(gen_script), "--repo", str(repo), "--check"], capture_output=True, text=True)
    assert res_check.returncode == 0
    plugin_path = repo / ".claude-plugin" / "plugin.json"
    reordered = {key: value for key, value in reversed(list(json.loads(plugin_path.read_text(encoding="utf-8")).items()))}
    plugin_path.write_text(json.dumps(reordered, indent=2) + "\n", encoding="utf-8")
    res_reordered_check = subprocess.run(
        [sys.executable, str(gen_script), "--repo", str(repo), "--check"],
        capture_output=True,
        text=True,
    )
    assert res_reordered_check.returncode == 0
    lock_path = repo / "skills-lock.json"
    lock_data = json.loads(lock_path.read_text(encoding="utf-8"))
    lock_data["skills"]["test-skill"]["computedHash"] = "0" * 64
    lock_path.write_text(json.dumps(lock_data, indent=2) + "\n", encoding="utf-8")
    res_opaque_hash_check = subprocess.run(
        [sys.executable, str(gen_script), "--repo", str(repo), "--check"],
        capture_output=True,
        text=True,
    )
    assert res_opaque_hash_check.returncode == 0
    
    # Verify file shapes
    pj_path = repo / ".claude-plugin" / "plugin.json"
    mj_path = repo / ".claude-plugin" / "marketplace.json"
    lf_path = repo / "skills-lock.json"
    
    assert pj_path.exists()
    assert mj_path.exists()
    assert lf_path.exists()
    
    pj = json.loads(pj_path.read_text(encoding="utf-8"))
    assert pj["name"] == "test-skill"
    assert pj["version"] == "1.0.0"


@pytest.mark.unit
def test_track_metrics_offline_csv_shape(tmp_path):
    track_script = Path("skills/skill-marketing/scripts/track_metrics.py").resolve()
    csv_file = tmp_path / "metrics.csv"
    
    res = subprocess.run(
        [sys.executable, str(track_script), "--repo", "tjboudreaux/cc-skills-skill-marketing", "--csv", str(csv_file), "--offline"],
        capture_output=True,
        text=True
    )
    assert res.returncode == 0
    assert csv_file.exists()
    
    with open(csv_file, encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader)
        row = next(reader)
        
    expected_header = ["date", "repo", "stars", "forks", "watchers", "open_issues", "skills_sh_installs", "notes"]
    assert header == expected_header
    assert row[1] == "tjboudreaux/cc-skills-skill-marketing"
    assert "offline mode" in row[7]

    empty_csv = tmp_path / "empty.csv"
    empty_csv.touch()
    res = subprocess.run(
        [sys.executable, str(track_script), "--repo", "tjboudreaux/cc-skills-skill-marketing", "--csv", str(empty_csv), "--offline"],
        capture_output=True,
        text=True
    )
    assert res.returncode == 0
    with open(empty_csv, encoding="utf-8") as f:
        reader = csv.reader(f)
        assert next(reader) == expected_header
        assert next(reader)[1] == "tjboudreaux/cc-skills-skill-marketing"


@pytest.mark.unit
def test_metrics_requires_explicit_skills_url():
    script_path = Path("skills/skill-marketing/scripts/track_metrics.py").resolve()
    spec = importlib.util.spec_from_file_location("metrics_under_test", script_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    old_write_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = old_write_bytecode
    installs, notes = module.fetch_skills_sh_installs(None)
    assert installs == ""
    assert "skipped guessed URL" in notes[0]
    installs, notes = module.fetch_skills_sh_installs("https://example.com/not-skills")
    assert installs == ""
    assert "must use https://skills.sh" in notes[0]


@pytest.mark.unit
def test_package_byte_stability(tmp_path):
    source = Path("skills/skill-marketing").resolve()
    out1 = tmp_path / "out1"
    out2 = tmp_path / "out2"
    
    archive1, checksum1 = build_package(source, out1)
    archive2, checksum2 = build_package(source, out2)
    
    assert archive1.read_bytes() == archive2.read_bytes()
    assert checksum1.read_text(encoding="utf-8") == checksum2.read_text(encoding="utf-8")


@pytest.mark.unit
def test_tracker_validator_enforces_statuses_and_urls(tmp_path):
    validator = Path("skills/skill-marketing/scripts/validate_tracker.py").resolve()
    tracker = tmp_path / "tracker.csv"
    tracker.write_text(
        Path("skills/skill-marketing/assets/submission-tracker.csv").read_text(
            encoding="utf-8"
        ),
        encoding="utf-8",
    )
    rows = tracker.read_text(encoding="utf-8").splitlines()
    rows[1] = rows[1].replace(",todo,", ",verified,", 1)
    tracker.write_text("\n".join(rows) + "\n", encoding="utf-8")
    result = subprocess.run(
        [
            sys.executable,
            str(validator),
            "--tracker",
            str(tracker),
            "--expected-surfaces",
            "14",
            "--json",
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
    data = json.loads(result.stdout)
    assert any("verified requires listing_or_pr_url" in item for item in data["errors"])


@pytest.mark.unit
def test_distribution_dry_run_does_not_execute_or_write():
    orchestrator = Path("skills/skill-marketing/scripts/distribute_skill.py").resolve()
    tracker = Path("skills/skill-marketing/assets/submission-tracker.csv").resolve()
    before = tracker.read_bytes()
    result = subprocess.run(
        [
            sys.executable,
            str(orchestrator),
            "--repo",
            str(Path(".").resolve()),
            "--tracker",
            str(tracker),
            "--dry-run",
            "--json",
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    data = json.loads(result.stdout)
    assert data["dry_run"] is True
    assert len(data["actions"]) == 14
    assert all(item["status"] == "planned" for item in data["actions"])
    assert tracker.read_bytes() == before


@pytest.mark.unit
def test_distribution_auto_routes_each_surface_once(tmp_path, monkeypatch):
    script_path = Path("skills/skill-marketing/scripts/distribute_skill.py").resolve()
    script_dir = str(script_path.parent)
    sys.path.insert(0, script_dir)
    try:
        spec = importlib.util.spec_from_file_location("distribution_contract_under_test", script_path)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)

        tracker = tmp_path / "tracker.csv"
        tracker.write_text(
            Path("skills/skill-marketing/assets/submission-tracker.csv").read_text(
                encoding="utf-8"
            ),
            encoding="utf-8",
        )

        def fake_run(command, cwd, timeout=120):
            if command[:3] == ["gh", "repo", "view"]:
                output = json.dumps(
                    {
                        "url": "https://github.com/example/repo",
                        "visibility": "PUBLIC",
                        "stargazerCount": 4,
                        "repositoryTopics": [],
                    }
                )
            else:
                output = ""
            return module.CommandResult(tuple(command), 0, output)

        monkeypatch.setattr(module, "run_command", fake_run)
        result = module.execute(
            argparse.Namespace(
                repo=Path(".").resolve(),
                tracker=tracker,
                remote_repo="example/repo",
                skill=None,
                expected_surfaces=14,
                dry_run=False,
            )
        )

        actions = result["actions"]
        action_surfaces = [item["surface"] for item in actions]
        tracker_surfaces = [row["surface"] for row in module.tracker_rows(tracker)]
        assert len(actions) == 14
        assert len(set(action_surfaces)) == 14
        assert set(action_surfaces) == set(tracker_surfaces)
        oneskill = next(item for item in actions if item["surface"] == "OneSkill")
        assert oneskill["status"] == "ready"
        assert oneskill["url"] is None
    finally:
        sys.path.remove(script_dir)


@pytest.mark.unit
def test_distribution_never_records_source_url_as_listing():
    script_path = Path("skills/skill-marketing/scripts/distribute_skill.py").resolve()
    script_dir = str(script_path.parent)
    sys.path.insert(0, script_dir)
    try:
        spec = importlib.util.spec_from_file_location("distribution_under_test", script_path)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(script_dir)
    assert module.SKILL_CLI == ["npx", "-y", "skills@1.5.22"]
    assert module.direct_url("https://github.com/tjboudreaux/example.git", hosts=("skills.sh",)) is None
    assert module.direct_url("found at https://skills.sh/foo", hosts=("skills.sh",)) == "https://skills.sh/foo"


@pytest.mark.unit
def test_distribution_redacts_local_paths_from_tracker_notes():
    script_path = Path("skills/skill-marketing/scripts/distribute_skill.py").resolve()
    script_dir = str(script_path.parent)
    sys.path.insert(0, script_dir)
    try:
        spec = importlib.util.spec_from_file_location("distribution_note_under_test", script_path)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(script_dir)

    result = module.CommandResult(
        ("/Users/tjboudreaux/bin/tool", "--dir", "/private/var/folders/example"),
        0,
        "Source: /Users/tjboudreaux/Sandbox/repo\ncache=/var/folders/example",
    )
    note = module.note(result)
    assert "/Users/" not in note
    assert "/private/var/" not in note
    assert "/var/folders/" not in note
    assert "<local-path>" in note