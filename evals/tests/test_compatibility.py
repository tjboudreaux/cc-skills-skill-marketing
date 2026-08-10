"""Compatibility tests verifying skills.sh discovery and skills-ref validation."""
import subprocess
import pytest
from pathlib import Path
from skills_ref.validator import validate


@pytest.mark.compatibility
def test_skills_ref_validation():
    skill_dir = Path("skills/skill-marketing").resolve()
    errors = validate(skill_dir)
    assert errors == [], f"skills-ref validation failed: {errors}"


@pytest.mark.compatibility
def test_npx_skills_local_discovery():
    res = subprocess.run(
        ["npx", "-y", "skills@1.5.22", "add", ".", "--list"],
        cwd=Path(".").resolve(),
        capture_output=True,
        text=True
    )
    assert res.returncode == 0
    assert "skill-marketing" in res.stdout
