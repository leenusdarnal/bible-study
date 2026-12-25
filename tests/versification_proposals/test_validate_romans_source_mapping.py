"""Synthetic structural tests for the Romans source-mapping audit."""
from __future__ import annotations

import unittest

from tools.validate_romans_source_mapping import (
    EXPECTED_KJV_REFERENCES,
    EXPECTED_WEBP_REFERENCES,
    WEBP_FOOTNOTE_ANCHOR,
    compare_archive_checksums,
    validate_romans_source_projections,
)


def row(reference: str, state: str = "text", annotations: int = 0) -> dict[str, object]:
    book, chapter, verse = reference.split(".")
    return {
        "source_book_id": book,
        "chapter_label": chapter,
        "verse_label": verse,
        "content_state": state,
        "annotation_count": annotations,
        "review_required": False,
    }


class RomansSourceProjectionTests(unittest.TestCase):
    def valid_webp(self):
        return [
            row("ROM.14.24"),
            row("ROM.14.25"),
            row("ROM.14.26", annotations=1),
            row(WEBP_FOOTNOTE_ANCHOR, state="annotation_only", annotations=1),
        ]

    def valid_kjv(self):
        return [row(reference) for reference in EXPECTED_KJV_REFERENCES]

    def test_accepts_expected_three_to_three_structure_and_separate_anchor(self):
        self.assertEqual(validate_romans_source_projections(self.valid_webp(), self.valid_kjv()), [])

    def test_rejects_missing_webp_moved_passage_unit(self):
        webp = self.valid_webp()
        webp = [item for item in webp if not (item["chapter_label"] == "14" and item["verse_label"] == "25")]
        self.assertTrue(any("missing moved-passage unit ROM.14.25" in error for error in validate_romans_source_projections(webp, self.valid_kjv())))

    def test_rejects_a_text_bearing_webp_anchor(self):
        webp = self.valid_webp()
        webp[-1] = row(WEBP_FOOTNOTE_ANCHOR, state="text", annotations=1)
        self.assertTrue(any("must remain annotation_only" in error for error in validate_romans_source_projections(webp, self.valid_kjv())))

    def test_rejects_anchor_without_a_footnote(self):
        webp = self.valid_webp()
        webp[-1] = row(WEBP_FOOTNOTE_ANCHOR, state="empty_marker", annotations=0)
        self.assertTrue(any("must remain annotation_only" in error for error in validate_romans_source_projections(webp, self.valid_kjv())))

    def test_rejects_missing_explanatory_note_at_romans_14_26(self):
        webp = self.valid_webp()
        webp[2] = row("ROM.14.26", annotations=0)
        self.assertTrue(any("ROM.14.26 must retain" in error for error in validate_romans_source_projections(webp, self.valid_kjv())))

    def test_rejects_missing_or_annotation_only_kjv_target_unit(self):
        kjv = self.valid_kjv()
        kjv[1] = row("ROM.16.26", state="annotation_only", annotations=1)
        self.assertTrue(any("KJV target-passage unit ROM.16.26 must contain text" in error for error in validate_romans_source_projections(self.valid_webp(), kjv)))

    def test_rejects_duplicate_reference_projection(self):
        webp = self.valid_webp() + [row("ROM.14.24")]
        self.assertTrue(any("duplicate projected source reference" in error for error in validate_romans_source_projections(webp, self.valid_kjv())))

    def test_rejects_malformed_projection_metadata_without_crashing(self):
        webp = self.valid_webp()
        webp[0]["content_state"] = []
        errors = validate_romans_source_projections(webp, self.valid_kjv())
        self.assertTrue(any("unsupported content state" in error for error in errors))

    def test_archive_checksum_mismatch_is_reported_as_stale_evidence(self):
        source = {"archive_sha256": "a" * 64}
        target = {"archive_sha256": "b" * 64}
        result = compare_archive_checksums(source, target, "c" * 64, "d" * 64)
        self.assertFalse(result["matches_proposal"])
        self.assertFalse(result["engwebp"]["matches_proposal"])
        self.assertFalse(result["eng-kjv"]["matches_proposal"])
        self.assertEqual(result["engwebp"]["current_sha256"], "c" * 64)

    def test_archive_checksum_match_is_reported_per_edition(self):
        source_hash = "a" * 64
        target_hash = "b" * 64
        result = compare_archive_checksums(
            {"archive_sha256": source_hash},
            {"archive_sha256": target_hash},
            source_hash,
            target_hash,
        )
        self.assertTrue(result["matches_proposal"])
        self.assertTrue(result["engwebp"]["matches_proposal"])
        self.assertTrue(result["eng-kjv"]["matches_proposal"])


if __name__ == "__main__":
    unittest.main()
