from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from tools.validate_forgekit_adoption import validate_repository

REPO_ROOT = Path(__file__).resolve().parents[1]


class ForgeKitAdoptionValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        shutil.copytree(REPO_ROOT / "tools", self.root / "tools")
        manifest = json.loads((self.root / "tools/forgekit-skills.json").read_text(encoding="utf-8"))
        for item in manifest["skills"]:
            name = item["name"]
            for source in (
                REPO_ROOT / "skills" / name / "SKILL.md",
                REPO_ROOT / ".agents/skills" / name / "SKILL.md",
                REPO_ROOT / ".github/skills" / name / "SKILL.md",
            ):
                destination = self.root / source.relative_to(REPO_ROOT)
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, destination)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_valid_pinned_skills_and_mirrors_pass(self) -> None:
        self.assertEqual(validate_repository(self.root), [])

    def test_mirror_drift_is_detected(self) -> None:
        path = self.root / ".agents/skills/debug-and-verify/SKILL.md"
        path.write_text(path.read_text(encoding="utf-8") + "\nlocal drift\n", encoding="utf-8")
        self.assertTrue(any("Skill mirror drift" in error for error in validate_repository(self.root)))

    def test_canonical_skill_drift_is_detected(self) -> None:
        path = self.root / "skills/threat-modeling/SKILL.md"
        path.write_text(path.read_text(encoding="utf-8") + "\nlocal drift\n", encoding="utf-8")
        errors = validate_repository(self.root)
        self.assertTrue(any("pinned ForgeKit source" in error for error in errors))
        self.assertTrue(any("Skill mirror drift" in error for error in errors))

    def test_missing_mirror_is_detected(self) -> None:
        (self.root / ".github/skills/spec-driven-development/SKILL.md").unlink()
        self.assertTrue(any("Missing skill mirror" in error for error in validate_repository(self.root)))


if __name__ == "__main__":
    unittest.main()
