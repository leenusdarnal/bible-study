#!/usr/bin/env python3
"""Validate the pinned ForgeKit skills and their native discovery mirrors."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "tools" / "forgekit-skills.json"
MIRRORS = (".agents/skills/{name}/SKILL.md", ".github/skills/{name}/SKILL.md")


def git_blob_sha256(content: bytes) -> str:
    """Return the Git SHA-256 object ID for a blob in a SHA-256 repository."""
    header = b"blob " + str(len(content)).encode("ascii") + b"\0"
    return hashlib.sha256(header + content).hexdigest()


def validate_repository(root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    manifest_path = root / "tools" / "forgekit-skills.json"
    try:
        manifest: dict[str, Any] = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"Cannot read ForgeKit manifest: {exc}"]

    if manifest.get("schema_version") != 1:
        errors.append("Unsupported ForgeKit manifest schema_version.")
    if manifest.get("license") != "MIT":
        errors.append("Expected the upstream ForgeKit skill licence to be MIT.")
    commit = manifest.get("source_commit")
    if not isinstance(commit, str) or len(commit) not in (40, 64):
        errors.append("Manifest must pin a full upstream commit SHA.")

    skills = manifest.get("skills")
    if not isinstance(skills, list) or not skills:
        return errors + ["Manifest contains no skills."]

    names: set[str] = set()
    for item in skills:
        if not isinstance(item, dict):
            errors.append("Each skill manifest entry must be an object.")
            continue
        name = item.get("name")
        expected = item.get("git_blob_sha256")
        if not isinstance(name, str) or not name or name in names:
            errors.append(f"Invalid or duplicate skill name: {name!r}.")
            continue
        names.add(name)
        canonical_path = root / "skills" / name / "SKILL.md"
        try:
            canonical = canonical_path.read_bytes()
        except OSError:
            errors.append(f"Missing canonical skill: {canonical_path.relative_to(root)}")
            continue

        if not isinstance(expected, str) or git_blob_sha256(canonical) != expected:
            errors.append(f"Canonical skill differs from pinned ForgeKit source: skills/{name}/SKILL.md")
        if not canonical.startswith(b"---\n") or b"\n---\n" not in canonical[4:]:
            errors.append(f"Invalid or missing skill frontmatter: skills/{name}/SKILL.md")
        elif f"name: {name}\n".encode() not in canonical.split(b"\n---\n", 1)[0]:
            errors.append(f"Frontmatter name does not match directory: skills/{name}/SKILL.md")

        for pattern in MIRRORS:
            mirror_path = root / pattern.format(name=name)
            try:
                mirror = mirror_path.read_bytes()
            except OSError:
                errors.append(f"Missing skill mirror: {mirror_path.relative_to(root)}")
                continue
            if mirror != canonical:
                errors.append(f"Skill mirror drift: {mirror_path.relative_to(root)}")

    return errors


def main() -> int:
    errors = validate_repository()
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    print(
        "ForgeKit adoption validation passed: "
        f"{len(manifest['skills'])} pinned skills; canonical sources and both mirrors match."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
