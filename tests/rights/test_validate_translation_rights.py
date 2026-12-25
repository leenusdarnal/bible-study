"""Tests for the fail-closed translation rights validator."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from validate_translation_rights import validate_document, validate_record  # noqa: E402


def approved_record():
    return {
        "schema_version": 1, "edition_id": "TEST", "display_name": "Test Edition",
        "source_url": "https://example.org/source", "rights_holder": "Example",
        "rights_status": "approved", "territories": ["IN"],
        "permissions": {"display": True, "cache": True, "redistribute": False,
                        "transform": "conditional", "ai_use": False},
        "evidence": [{"kind": "licence", "reference": "licence.pdf"}],
        "review": {"reviewer": "Reviewer", "reviewed_at": "2026-11-18",
                   "decision_reference": "LEGAL-001"},
    }


class RightsValidatorTests(unittest.TestCase):
    def test_pending_editions_cannot_pass_publication_gate(self):
        doc = {"schema_version": 1, "editions": [{
            **approved_record(), "rights_status": "review_required",
            "territories": [], "review": {"reviewer": None}
        }]}
        result = validate_document(doc, "IN")
        self.assertFalse(result["valid"])
        self.assertTrue(any("not approved" in x for x in result["errors"]))

    def test_approved_edition_passes_only_for_approved_territory(self):
        doc = {"schema_version": 1, "editions": [approved_record()]}
        self.assertTrue(validate_document(doc, "IN")["valid"])
        self.assertFalse(validate_document(doc, "GB")["valid"])

    def test_worldwide_public_domain_approval_covers_india(self):
        record = approved_record()
        record["territories"] = ["WORLDWIDE"]
        doc = {"schema_version": 1, "editions": [record]}
        self.assertTrue(validate_document(doc, "IN")["valid"])
        self.assertTrue(validate_document(doc, "US")["valid"])

    def test_unknown_or_partial_territory_does_not_become_worldwide(self):
        record = approved_record()
        record["territories"] = ["IN"]
        doc = {"schema_version": 1, "editions": [record]}
        self.assertFalse(validate_document(doc, "US")["valid"])

    def test_approval_requires_evidence_and_named_review(self):
        record = approved_record()
        record["evidence"] = []
        record["review"]["reviewer"] = None
        result = validate_document({"schema_version": 1, "editions": [record]})
        self.assertFalse(result["valid"])

    def test_unknown_permission_values_are_rejected(self):
        record = approved_record()
        record["permissions"]["display"] = "probably"
        result = validate_document({"schema_version": 1, "editions": [record]})
        self.assertFalse(result["valid"])

    def test_duplicate_edition_ids_are_rejected(self):
        record = approved_record()
        result = validate_document({"schema_version": 1, "editions": [record, record]})
        self.assertFalse(result["valid"])

    def test_niv_and_nkjv_are_registered_without_publication_approval(self):
        register_path = ROOT / "data" / "rights" / "translation-rights-register.json"
        document = json.loads(register_path.read_text(encoding="utf-8"))
        result = validate_document(document)
        self.assertTrue(result["valid"], result["errors"])

        records = {item["edition_id"]: item for item in document["editions"]}
        for edition_id in ("NIV", "NKJV"):
            with self.subTest(edition=edition_id):
                record = records[edition_id]
                self.assertEqual(record["rights_status"], "review_required")
                self.assertEqual(record["territories"], [])
                self.assertTrue(all(value == "unknown" for value in record["permissions"].values()))
                self.assertIsNone(record["review"]["reviewer"])
                self.assertTrue(any(
                    item.get("kind") in {"publisher_permissions", "publisher_rights_and_licensing"}
                    for item in record["evidence"]
                ))
                provider_kinds = {item.get("kind") for item in record["evidence"]}
                self.assertIn("api_provider_catalogue", provider_kinds)
                self.assertIn("api_provider_terms", provider_kinds)
                if edition_id == "NKJV":
                    self.assertIn("api_provider_plan", provider_kinds)
                    self.assertIn("api_provider_privacy_and_attribution", provider_kinds)
                errors = validate_record(record, "IN")
                self.assertTrue(any("not approved" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
