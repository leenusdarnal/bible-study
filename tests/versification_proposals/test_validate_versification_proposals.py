"""Regression tests for fail-closed versification proposal validation."""
from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

from validate_versification_proposals import validate_proposal  # noqa: E402

PROPOSAL_PATH = ROOT / "data/versification/proposals/romans-14-24-26-to-16-25-27.json"


class VersificationProposalValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.valid_proposal = json.loads(PROPOSAL_PATH.read_text(encoding="utf-8"))

    def test_current_romans_proposal_is_valid_but_remains_pending(self) -> None:
        proposal = copy.deepcopy(self.valid_proposal)
        self.assertEqual(validate_proposal(proposal), [])
        self.assertEqual(proposal["status"], "pending_human_review")
        self.assertTrue(proposal["review"]["do_not_publish_or_seed_as_approved"])

    def test_rejects_a_three_to_two_mapping_for_the_moved_passage(self) -> None:
        proposal = copy.deepcopy(self.valid_proposal)
        proposal["ordered_correspondence"].pop()
        errors = validate_proposal(proposal)
        self.assertTrue(any("equal source and target member counts" in error or "3-to-3" in error for error in errors))

    def test_rejects_non_contiguous_mapping_order(self) -> None:
        proposal = copy.deepcopy(self.valid_proposal)
        proposal["ordered_correspondence"][1]["order"] = 3
        errors = validate_proposal(proposal)
        self.assertTrue(any("contiguous" in error for error in errors))

    def test_rejects_invalid_source_archive_checksum(self) -> None:
        proposal = copy.deepcopy(self.valid_proposal)
        proposal["from_edition"]["archive_sha256"] = "not-a-checksum"
        errors = validate_proposal(proposal)
        self.assertTrue(any("archive_sha256" in error for error in errors))

    def test_rejects_a_footnote_anchor_counted_as_a_mapped_unit(self) -> None:
        proposal = copy.deepcopy(self.valid_proposal)
        proposal["ordered_correspondence"][0]["from"] = "ROM.16.25"
        errors = validate_proposal(proposal)
        self.assertTrue(any("3-to-3" in error or "unique" in error or "anchor" in error for error in errors))

    def test_rejects_pending_proposal_marked_approved_for_publication(self) -> None:
        proposal = copy.deepcopy(self.valid_proposal)
        proposal["review"]["do_not_publish_or_seed_as_approved"] = False
        errors = validate_proposal(proposal)
        self.assertTrue(any("prohibit approved publication/seeding" in error for error in errors))

    def test_rejects_approval_without_a_human_decision_record(self) -> None:
        proposal = copy.deepcopy(self.valid_proposal)
        proposal["status"] = "approved"
        proposal["review"]["review_status"] = "approved"
        proposal["review"]["do_not_publish_or_seed_as_approved"] = False
        errors = validate_proposal(proposal)
        self.assertTrue(any("reviewer and decision_reference" in error for error in errors))

    def test_rejects_target_evidence_that_does_not_match_ordered_members(self) -> None:
        proposal = copy.deepcopy(self.valid_proposal)
        target = next(item for item in proposal["evidence"] if item["kind"] == "target_source_structure")
        target["references"].reverse()
        errors = validate_proposal(proposal)
        self.assertTrue(any("ordered target references" in error for error in errors))

    def test_rejects_anchor_evidence_missing_from_the_separate_source_marker(self) -> None:
        proposal = copy.deepcopy(self.valid_proposal)
        anchor = next(item for item in proposal["evidence"] if item["kind"] == "primary_source_anchor")
        anchor["reference"] = "ROM.16.24"
        errors = validate_proposal(proposal)
        self.assertTrue(any("additional source anchor" in error for error in errors))

    def test_rejects_malformed_json_field_types_without_crashing(self) -> None:
        proposal = copy.deepcopy(self.valid_proposal)
        proposal["status"] = []
        proposal["group_type"] = {}
        proposal["confidence"] = []
        proposal["additional_source_anchor"]["reference"] = {}
        proposal["evidence"][0]["reference"] = []
        errors = validate_proposal(proposal)
        self.assertTrue(errors)


if __name__ == "__main__":
    unittest.main()
