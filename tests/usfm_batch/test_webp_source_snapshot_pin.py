from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

from import_webp_public_domain_to_d1 import (  # noqa: E402
    ARCHIVE_SHA256,
    IMPORT_RUN_ID,
    OWNER_APPROVAL,
    SIGNER_FINGERPRINT,
)


class WebpSourceSnapshotPinTests(unittest.TestCase):
    def test_importer_pin_matches_approved_rights_register(self) -> None:
        register = json.loads(
            (ROOT / "data/rights/translation-rights-register.json").read_text(encoding="utf-8")
        )
        webp = next(item for item in register["editions"] if item["edition_id"] == "WEBP")
        current = next(item for item in webp["evidence"] if item["kind"] == "source_archive")
        self.assertEqual(current["sha256"], ARCHIVE_SHA256)
        self.assertIn(SIGNER_FINGERPRINT, current["note"])
        self.assertEqual(webp["review"]["decision_reference"], OWNER_APPROVAL)
        self.assertEqual(webp["rights_status"], "approved")

    def test_publication_trigger_requires_the_same_exact_archive_pin(self) -> None:
        migration = (
            ROOT / "docs/sql/0008_webp_public_domain_chapter_documents.sql"
        ).read_text(encoding="utf-8")
        self.assertIn(
            f"NEW.source_archive_sha256 <> '{ARCHIVE_SHA256}'",
            migration,
        )
        self.assertIn(
            f"json_extract(NEW.manifest_json, '$.owner_approval_reference'), '') <> '{OWNER_APPROVAL}'",
            migration,
        )

    def test_import_run_id_is_bound_to_current_archive_prefix(self) -> None:
        self.assertTrue(IMPORT_RUN_ID.endswith(ARCHIVE_SHA256[:12]))

    def test_superseded_snapshot_is_kept_only_as_history(self) -> None:
        register = json.loads(
            (ROOT / "data/rights/translation-rights-register.json").read_text(encoding="utf-8")
        )
        webp = next(item for item in register["editions"] if item["edition_id"] == "WEBP")
        historical = [
            item for item in webp["evidence"]
            if item["kind"] == "superseded_source_archive_snapshot"
        ]
        self.assertEqual(len(historical), 1)
        self.assertEqual(
            historical[0]["sha256"],
            "0f08bed55ed9806c0f49390f824f5b6a05ce9b3de9546c39a190e7fd406b4a10",
        )
        self.assertNotEqual(historical[0]["sha256"], ARCHIVE_SHA256)


if __name__ == "__main__":
    unittest.main()
