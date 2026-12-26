from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

from usfm_batch_conversion import BatchError, classify_member, is_usfm_member, load_json, run_batch, source_member_name


class BatchOrchestratorTests(unittest.TestCase):
    def test_only_pure_core_members_are_included(self):
        self.assertEqual(classify_member(["GEN"]), ("included", None))
        self.assertEqual(classify_member(["TOB"]), (
            "excluded", "Outside the initial 66-book Protestant canon."
        ))

    def test_front_matter_without_book_id_is_explicitly_excluded(self):
        status, reason = classify_member([])
        self.assertEqual(status, "excluded")
        self.assertIn("Front matter", reason)

    def test_mixed_canon_and_noncanon_member_is_not_silently_split(self):
        status, reason = classify_member(["GEN", "TOB"])
        self.assertEqual(status, "excluded")
        self.assertIn("manual source separation", reason)

    def test_uses_actual_source_audit_inventory_shape(self):
        record = {
            "name": "GEN.usfm",
            "sha256_uncompressed": "a" * 64,
            "uncompressed_size_bytes": 123,
        }
        self.assertEqual(source_member_name(record), "GEN.usfm")
        self.assertTrue(is_usfm_member(record))

    def test_supports_semantic_audit_member_name_alias(self):
        record = {"member_name": "GEN.usfm"}
        self.assertEqual(source_member_name(record), "GEN.usfm")
        self.assertTrue(is_usfm_member(record))

    def test_signed_non_usfm_archive_entries_are_not_sent_to_the_parser(self):
        self.assertFalse(is_usfm_member({"name": "signature.txt.asc"}))
        self.assertFalse(is_usfm_member({"name": "copr.htm"}))
        self.assertFalse(is_usfm_member({"name": "keys.asc"}))

    def test_rejects_inventory_entries_without_a_name(self):
        with self.assertRaises(BatchError):
            source_member_name({"sha256_uncompressed": "a" * 64})

    def test_source_identity_mismatch_fails_before_output_creation(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            output = base / "private-output"
            with self.assertRaises(BatchError):
                run_batch(
                    source_id="engwebp",
                    source_audit={"source_id": "eng-kjv"},
                    semantic_audit={"schema_version": 2, "files": []},
                    source_root=base,
                    registry_path=ROOT / "data/usfm/marker-registry.json",
                    output_root=output,
                    territory="IN",
                )
            self.assertFalse(output.exists())

    def test_bad_semantic_audit_schema_is_rejected(self):
        with self.assertRaises(BatchError):
            from usfm_batch_conversion import _semantic_member_index
            _semantic_member_index({"schema_version": 1, "files": []}, "engwebp")


if __name__ == "__main__":
    unittest.main()
