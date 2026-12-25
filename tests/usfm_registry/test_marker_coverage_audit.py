from __future__ import annotations

import unittest

from tools.audit_usfm_marker_coverage import (
    MarkerCoverageError,
    build_coverage_report,
)


def make_registry(*, reviewed: bool = False, complete: bool = False) -> dict:
    status = "reviewed" if reviewed else "pending_review"
    return {
        "schema_version": 1,
        "markers": [
            {
                "marker": "p",
                "category": "paragraph",
                "semantic": "prose_paragraph",
                "node_type": "paragraph",
                "review_status": status,
            },
            {
                "marker": "f",
                "category": "annotation",
                "semantic": "footnote_container",
                "node_type": "other",
                "review_status": status,
            },
            {
                "marker": "unused",
                "category": "paragraph",
                "semantic": "unused_fixture_marker",
                "node_type": "paragraph",
                "review_status": status,
            },
        ],
        "unknown_marker_policy": {
            "node_type": "unknown_marker",
            "preserve_original_marker": True,
            "preserve_all_attributes": True,
            "preserve_text": True,
            "preserve_children": True,
            "preserve_source_order": True,
            "render_as_scripture_text": False,
            "requires_review": True,
        },
        "coverage": {
            "status": "complete" if complete else "initial_partial",
            "review_status": "reviewed" if complete and reviewed else "pending_editorial_review",
        },
    }


def make_semantic_audit() -> dict:
    return {
        "schema_version": 2,
        "total_files": 3,
        "passed_files": 3,
        "review_required_files": 0,
        "summary_by_source": {
            "engwebp": {
                "member_count": 2,
                "passed_count": 2,
                "review_required_count": 0,
                "aggregate_style_counts": {"p": 12, "f": 4, "unknown": 3},
            },
            "eng-kjv": {
                "member_count": 1,
                "passed_count": 1,
                "review_required_count": 0,
                "aggregate_style_counts": {"p": 8, "f": 2},
            },
        },
    }


class MarkerCoverageAuditTests(unittest.TestCase):
    def test_reports_unregistered_markers_and_per_source_counts(self) -> None:
        report = build_coverage_report(make_semantic_audit(), make_registry())
        self.assertEqual(report["summary"]["coverage_status"], "incomplete")
        self.assertEqual(report["summary"]["unregistered_observed_marker_count"], 1)
        self.assertEqual(report["unregistered_markers"][0]["marker"], "unknown")
        self.assertEqual(report["unregistered_markers"][0]["source_counts"], {"engwebp": 3})

    def test_pending_registered_markers_are_not_reported_as_approved(self) -> None:
        report = build_coverage_report(make_semantic_audit(), make_registry())
        observed = {row["marker"]: row for row in report["markers"]}
        self.assertEqual(observed["p"]["registry_status"], "pending_review")
        self.assertTrue(observed["p"]["requires_review"])
        self.assertFalse(report["summary"]["marker_registry_ready"])

    def test_reports_unused_registry_entries_without_treating_them_as_errors(self) -> None:
        report = build_coverage_report(make_semantic_audit(), make_registry())
        self.assertEqual(report["unused_registered_markers"], ["unused"])

    def test_complete_reviewed_fixture_can_pass_marker_readiness(self) -> None:
        registry = make_registry(reviewed=True, complete=True)
        registry["markers"] = registry["markers"][:2]
        semantic = make_semantic_audit()
        semantic["summary_by_source"]["engwebp"]["aggregate_style_counts"].pop("unknown")
        report = build_coverage_report(semantic, registry)
        self.assertEqual(report["summary"]["coverage_status"], "complete")
        self.assertEqual(report["summary"]["editorial_review_status"], "reviewed")
        self.assertTrue(report["summary"]["marker_registry_ready"])
        self.assertFalse(report["import_authorized"])

    def test_unused_pending_registry_entries_do_not_block_source_readiness(self) -> None:
        registry = make_registry(reviewed=True, complete=True)
        registry["markers"][2]["review_status"] = "pending_review"
        semantic = make_semantic_audit()
        semantic["summary_by_source"]["engwebp"]["aggregate_style_counts"].pop("unknown")
        report = build_coverage_report(semantic, registry)
        self.assertEqual(report["summary"]["editorial_review_status"], "reviewed")
        self.assertTrue(report["summary"]["marker_registry_ready"])
        self.assertEqual(report["summary"]["pending_review_observed_marker_count"], 0)
        self.assertEqual(report["summary"]["unused_registered_marker_count"], 1)

    def test_complete_source_inventory_does_not_imply_editorial_approval(self) -> None:
        registry = make_registry()
        registry["markers"] = registry["markers"][:2]
        registry["coverage"]["status"] = "initial_partial"
        semantic = make_semantic_audit()
        semantic["summary_by_source"]["engwebp"]["aggregate_style_counts"].pop("unknown")
        report = build_coverage_report(semantic, registry)
        self.assertEqual(report["summary"]["coverage_status"], "complete")
        self.assertEqual(report["summary"]["editorial_review_status"], "pending_review")
        self.assertFalse(report["summary"]["marker_registry_ready"])
        self.assertFalse(report["import_authorized"])

    def test_rejects_incomplete_semantic_source_audit(self) -> None:
        semantic = make_semantic_audit()
        semantic["summary_by_source"]["engwebp"]["review_required_count"] = 1
        with self.assertRaises(MarkerCoverageError):
            build_coverage_report(semantic, make_registry())

    def test_rejects_boolean_occurrence_counts(self) -> None:
        semantic = make_semantic_audit()
        semantic["summary_by_source"]["engwebp"]["aggregate_style_counts"]["p"] = True
        with self.assertRaises(MarkerCoverageError):
            build_coverage_report(semantic, make_registry())

    def test_rejects_inconsistent_archive_totals(self) -> None:
        semantic = make_semantic_audit()
        semantic["total_files"] = 4
        with self.assertRaises(MarkerCoverageError):
            build_coverage_report(semantic, make_registry())


if __name__ == "__main__":
    unittest.main()
