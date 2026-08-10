#!/usr/bin/env python3
"""Validate and build a deterministic Agent Skill archive for skill-marketing."""
from __future__ import annotations
import argparse
import hashlib
import stat
import sys
import zipfile
from pathlib import Path
from skills_ref.validator import validate

ZIP_TIME = (1980, 1, 1, 0, 0, 0)
FORBIDDEN_NAMES = {".DS_Store"}
FORBIDDEN_COMPONENTS = {"__pycache__", ".cache", ".pytest_cache", "reports", "build", "dist"}
SCRIPT_PATHS = {
    "scripts/audit_skill.py",
    "scripts/gen_manifests.py",
    "scripts/track_metrics.py"
}

def fail(message: str) -> int:
    print(f"package_skill: {message}", file=sys.stderr)
    return 2

def collect(source: Path) -> list[tuple[str, Path]]:
    if source.is_symlink():
        raise ValueError("source directory may not be a symlink")
    if not source.is_dir():
        raise ValueError(f"source is not a directory: {source}")
    errors = validate(source)
    if errors:
        raise ValueError("skill validation failed: " + "; ".join(errors))
    files = []
    for path in source.rglob("*"):
        rel = path.relative_to(source).as_posix()
        if path.is_symlink():
            raise ValueError(f"symlink is not allowed: {rel}")
        if path.is_dir():
            continue
        parts = Path(rel).parts
        if path.name in FORBIDDEN_NAMES or path.suffix == ".pyc" or any(part in FORBIDDEN_COMPONENTS for part in parts):
            raise ValueError(f"transient or build artifact is not allowed: {rel}")
        files.append((rel, path))
    return sorted(files)

def build(source: Path, output: Path) -> tuple[Path, Path]:
    source = source.expanduser().absolute()
    output = output.expanduser().absolute()
    files = collect(source)
    output.mkdir(parents=True, exist_ok=True)
    archive_path = output / f"{source.name}.skill"
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_STORED) as archive:
        for rel, path in files:
            info = zipfile.ZipInfo(f"{source.name}/{rel}", ZIP_TIME)
            info.create_system = 3
            info.compress_type = zipfile.ZIP_STORED
            mode = 0o755 if rel in SCRIPT_PATHS else 0o644
            info.external_attr = (stat.S_IFREG | mode) << 16
            archive.writestr(info, path.read_bytes())
    digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    checksum = output / f"{source.name}.skill.sha256"
    checksum.write_text(f"{digest}  {source.name}.skill\n", encoding="utf-8")
    return archive_path, checksum

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_dir", type=Path)
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args(argv)
    try:
        archive, checksum = build(args.source_dir, args.output_dir)
    except ValueError as exc:
        return fail(str(exc))
    print(archive)
    print(checksum)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
