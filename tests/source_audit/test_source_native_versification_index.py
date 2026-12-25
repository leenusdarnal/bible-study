from __future__ import annotations

import copy
import unittest

from tools.build_source_native_versification_index import (
    VersificationIndexError,
    build_source_native_index,
)

HASH_A = "a" * 64
HASH_B = "b" * 64


def make_inputs():
    chapter_index = {
        "schema_version": 1,
        "scheme": {"id": "protestant-66"},
        "expected_totals": {"books": 2, "chapters": 2},
        "books": [
            {"position": 1, "usfm_code": "GEN", "chapter_count": 1},
            {"position": 2, "usfm_code": "EXO", "chapter_count": 1},
        ],
    }

    sources = []
    semantic_files = []
    addresses = {
        "engwebp": [
            {"book_id": "GEN", "chapter_label": "1", "verse_label": "1"},
            {"book_id": "GEN", "chapter_label": "1", "verse_label": "2"},
            {"book_id": "EXO", "chapter_label": "1", "verse_label": "1"},
        ],
        "eng-kjv": [
            {"book_id": "GEN", "chapter_label": "1", "verse_label": "1"},
            {"book_id": "GEN", "chapter_label": "1", "verse_label": "2"},
            {"book_id": "EXO", "chapter_label": "1", "verse_label": "1"},
            {"book_id": "EXO", "chapter_label": "1", "verse_label": "2"},
        ],
    }
    digests = {"engwebp": HASH_A, "eng-kjv": HASH_B}

    for source_id in ("engwebp", "eng-kjv"):
        members = []
        for book in ("GEN", "EXO"):
            name = f"{book}.usfm"
            digest = (HASH_A if book == "GEN" else HASH_B)
            members.append({
                "name": name,
                "sha256_uncompressed": digest,
                "book_ids": [book],
            })
            semantic_files.append({
                "source_id": source_id,
                "member_name": name,
                "source_sha256": digest,
                "status": "passed",
            })
        members.append({
            "name": "LICENSE.txt",
            "compressed_size_bytes": 100,
            "uncompressed_size_bytes": 100,
            "crc32": "01234567",
        })
        sources.append({
            "source_id": source_id,
            "status": "core_66_present",
            "retrieved_at_utc": "2026-12-25T00:00:00Z",
            "archive": {
                "sha256": digests[source_id],
                "zip_crc_test": "passed",
                "member_count": 3,
                "usfm_member_count": 2,
            },
            "member_inventory": members,
            "verse_address_inventory": addresses[source_id],
        })

    manifest = {
        "generated_at_utc": "2026-12-25T00:00:00Z",
        "sources": sources,
        "primary_versification_address_comparison": {
            "scope": "66 Protestant-canon book IDs only; compares primary c/v labels, not verse wording or semantic equivalence",
            "webp_distinct_addresses": 3,
            "kjv_distinct_addresses": 4,
            "common_addresses": 3,
            "webp_only_count": 0,
            "kjv_only_count": 1,
            "webp_only": [],
            "kjv_only": [
                {"book_id": "EXO", "chapter_label": "1", "verse_label": "2"},
            ],
        },
    }
    semantic = {
        "schema_version": 2,
        "parser": {"package": "usfmtc", "version": "0.4.10"},
        "total_files": 4,
        "passed_files": 4,
        "review_required_files": 0,
        "summary_by_source": {
            "engwebp": {"member_count": 2, "passed_count": 2, "review_required_count": 0},
            "eng-kjv": {"member_count": 2, "passed_count": 2, "review_required_count": 0},
        },
        "files": semantic_files,
    }
    return manifest, semantic, chapter_index


class SourceNativeVersificationIndexTests(unittest.TestCase):
    def test_builds_separate_native_counts_and_exact_address_differences(self):
        manifest, semantic, chapter_index = make_inputs()
        report = build_source_native_index(
            manifest, semantic, chapter_index, audit_run_id=12345
        )
        self.assertEqual(report["source_snapshot"]["audit_run_id"], "12345")
        self.assertEqual(report["totals"]["WEBP"]["verse_address_count"], 3)
        self.assertEqual(report["totals"]["KJV"]["verse_address_count"], 4)
        self.assertEqual(report["editions"]["WEBP"]["books"][0]["chapters"], [
            {"chapter_label": "1", "verse_count": 2},
        ])
        self.assertEqual(report["editions"]["KJV"]["books"][1]["chapters"], [
            {"chapter_label": "1", "verse_count": 2},
        ])
        self.assertEqual(report["address_comparison"]["kjv_only"], [
            {"book_id": "EXO", "chapter_label": "1", "verse_label": "2"},
        ])
        self.assertEqual(report["address_comparison"]["webp_only"], [])
        self.assertFalse(report["import_authorized"])
        self.assertFalse(report["scripture_wording_included"])

    def test_rejects_non_contiguous_verse_labels(self):
        manifest, semantic, chapter_index = make_inputs()
        manifest["sources"][0]["verse_address_inventory"] = [
            row for row in manifest["sources"][0]["verse_address_inventory"]
            if not (row["book_id"] == "GEN" and row["verse_label"] == "1")
        ]
        with self.assertRaises(VersificationIndexError):
            build_source_native_index(manifest, semantic, chapter_index)

    def test_rejects_duplicate_source_addresses(self):
        manifest, semantic, chapter_index = make_inputs()
        manifest["sources"][0]["verse_address_inventory"].append(
            copy.deepcopy(manifest["sources"][0]["verse_address_inventory"][0])
        )
        with self.assertRaises(VersificationIndexError):
            build_source_native_index(manifest, semantic, chapter_index)

    def test_rejects_missing_or_extra_chapter_labels(self):
        manifest, semantic, chapter_index = make_inputs()
        manifest["sources"][1]["verse_address_inventory"].append({
            "book_id": "GEN", "chapter_label": "2", "verse_label": "1",
        })
        with self.assertRaises(VersificationIndexError):
            build_source_native_index(manifest, semantic, chapter_index)

    def test_reconciles_all_zip_members_separately_from_usfm_members(self):
        manifest, semantic, chapter_index = make_inputs()
        report = build_source_native_index(manifest, semantic, chapter_index)
        self.assertEqual(report["totals"]["WEBP"]["verse_address_count"], 3)
        self.assertEqual(manifest["sources"][0]["archive"]["member_count"], 3)
        self.assertEqual(manifest["sources"][0]["archive"]["usfm_member_count"], 2)

    def test_non_usfm_archive_members_do_not_require_parser_hashes(self):
        manifest, semantic, chapter_index = make_inputs()
        license_member = manifest["sources"][0]["member_inventory"][-1]
        self.assertEqual(license_member["name"], "LICENSE.txt")
        self.assertNotIn("sha256_uncompressed", license_member)
        build_source_native_index(manifest, semantic, chapter_index)

    def test_rejects_incomplete_full_archive_member_inventory(self):
        manifest, semantic, chapter_index = make_inputs()
        manifest["sources"][0]["member_inventory"].pop()
        with self.assertRaises(VersificationIndexError):
            build_source_native_index(manifest, semantic, chapter_index)

    def test_rejects_source_member_hash_mismatch(self):
        manifest, semantic, chapter_index = make_inputs()
        semantic["files"][0]["source_sha256"] = "c" * 64
        with self.assertRaises(VersificationIndexError):
            build_source_native_index(manifest, semantic, chapter_index)

    def test_rejects_incomplete_semantic_round_trip(self):
        manifest, semantic, chapter_index = make_inputs()
        semantic["review_required_files"] = 1
        with self.assertRaises(VersificationIndexError):
            build_source_native_index(manifest, semantic, chapter_index)

    def test_rejects_address_comparison_that_does_not_reconcile(self):
        manifest, semantic, chapter_index = make_inputs()
        manifest["primary_versification_address_comparison"]["kjv_only_count"] = 0
        with self.assertRaises(VersificationIndexError):
            build_source_native_index(manifest, semantic, chapter_index)

    def test_rejects_chapter_index_total_mismatch(self):
        manifest, semantic, chapter_index = make_inputs()
        chapter_index["expected_totals"]["chapters"] = 3
        with self.assertRaises(VersificationIndexError):
            build_source_native_index(manifest, semantic, chapter_index)


if __name__ == "__main__":
    unittest.main()
