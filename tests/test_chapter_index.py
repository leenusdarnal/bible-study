import json
import tempfile
import unittest
from pathlib import Path

from tools.validate_chapter_index import DEFAULT_PATH, chapter_id, validate


class ChapterIndexTests(unittest.TestCase):
    def test_committed_index_has_expected_canonical_totals(self):
        self.assertEqual(validate(), [])

    def test_stable_ids_are_deterministic(self):
        self.assertEqual(chapter_id("GEN", 1), "chapter-protestant-66-gen-001")
        self.assertEqual(chapter_id("REV", 22), "chapter-protestant-66-rev-022")

    def test_rejects_missing_or_reordered_book(self):
        data = json.loads(DEFAULT_PATH.read_text(encoding="utf-8"))
        data["books"][0], data["books"][1] = data["books"][1], data["books"][0]
        self.assertTrue(any("USFM code" in item for item in self.validate_data(data)))

    def test_rejects_invalid_chapter_count(self):
        data = json.loads(DEFAULT_PATH.read_text(encoding="utf-8"))
        data["books"][0]["chapter_count"] = 0
        self.assertTrue(any("positive integer" in item for item in self.validate_data(data)))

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
