import json
import tempfile
import unittest
from pathlib import Path

from tools.validate_chapter_index import DEFAULT_PATH, validate


class ChapterIndexTests(unittest.TestCase):
    def test_committed_index_has_expected_canonical_totals(self):
        self.assertEqual(validate(), [])

    def test_rejects_duplicate_or_missing_chapter_identity(self):
        data = json.loads(DEFAULT_PATH.read_text(encoding="utf-8"))
        data["chapters"][1]["id"] = data["chapters"][0]["id"]
        self.assertTrue(any("duplicate chapter id" in item for item in self.validate_data(data)))

    def test_rejects_incomplete_chapter_sequence(self):
        data = json.loads(DEFAULT_PATH.read_text(encoding="utf-8"))
        data["chapters"] = data["chapters"][1:]
        self.assertTrue(any("expected 1189 chapters" in item for item in self.validate_data(data)))

    def test_refuses_promotion_without_review(self):
        data = json.loads(DEFAULT_PATH.read_text(encoding="utf-8"))
        data["scheme"]["status"] = "verified"
        self.assertTrue(any("must remain proposed_not_verified" in item for item in self.validate_data(data)))

    @staticmethod
    def validate_data(data):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "index.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            return validate(path)


if __name__ == "__main__":
    unittest.main()
