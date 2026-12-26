from __future__ import annotations

import sys
import json
import unittest
from unittest.mock import patch
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

from import_webp_public_domain_to_d1 import (  # noqa: E402
    ARCHIVE_SHA256,
    EDITION_ID,
    IMPORT_RUN_ID,
    SCHEME_ID,
    D1Client,
    DATABASE_ID,
    SCRIPTURE_IMPORT_RUN_COLUMNS,
    ImportErrorSafe,
    build_scripture_import_run_row,
    existing_import_status,
)


class RecordingD1Client(D1Client):
    def __init__(self) -> None:
        super().__init__("test-token")
        self.calls: list[list[dict[str, Any]]] = []

    def batch(self, statements: list[dict[str, Any]]) -> list[dict[str, Any]]:
        self.calls.append(statements)
        self.rows_written += len(statements)
        self.query_count += len(statements)
        return [
            {"success": True, "meta": {"rows_written": 1}, "results": []}
            for _ in statements
        ]


class ExistingImportStateClient:
    def __init__(self, rows: list[dict[str, str]]) -> None:
        self.result_rows = rows
        self.queries: list[tuple[str, list[Any]]] = []

    def rows(self, sql: str, params: list[Any]) -> list[dict[str, str]]:
        self.queries.append((sql, params))
        return self.result_rows


class D1WriteSafetyTests(unittest.TestCase):
    def test_insert_many_uses_sql_null_and_string_bindings(self) -> None:
        client = RecordingD1Client()
        client.insert_many(
            "sample_table",
            ["id", "source_text", "optional_value", "row_order"],
            [
                ("one", "source text", None, 1),
                ("two", "more text", "present", 2),
            ],
        )
        self.assertEqual(len(client.calls), 1)
        statements = client.calls[0]
        self.assertEqual(len(statements), 2)
        self.assertIn("NULL", statements[0]["sql"])
        self.assertNotIn(None, statements[0]["params"])
        self.assertTrue(all(isinstance(value, str) for value in statements[0]["params"]))
        self.assertEqual(statements[0]["params"], ["one", "source text", "1"])

    def test_insert_many_keeps_each_statement_under_d1_parameter_limit(self) -> None:
        client = RecordingD1Client()
        columns = [f"column_{index}" for index in range(19)]
        row = tuple(f"value-{index}" for index in range(19))
        client.insert_many(
            "sample_table",
            columns,
            [row for _ in range(9)],
            max_statements_per_batch=20,
        )
        statements = client.calls[0]
        self.assertEqual(len(statements), 9)
        self.assertTrue(all(len(statement["params"]) <= 90 for statement in statements))

    def test_insert_many_rejects_more_than_ninety_columns(self) -> None:
        client = RecordingD1Client()
        with self.assertRaises(ImportErrorSafe):
            client.insert_many(
                "sample_table",
                [f"column_{index}" for index in range(91)],
                [tuple("x" for _ in range(91))],
            )
        self.assertEqual(client.calls, [])

    def test_insert_many_rejects_untrusted_table_or_column_names(self) -> None:
        client = RecordingD1Client()
        with self.assertRaises(ImportErrorSafe):
            client.insert_many("sample_table; DROP TABLE users", ["id"], [("x",)])
        with self.assertRaises(ImportErrorSafe):
            client.insert_many("sample_table", ["id); DROP TABLE users; --"], [("x",)])
        self.assertEqual(client.calls, [])

    def test_write_counter_uses_d1_reported_rows_written(self) -> None:
        client = RecordingD1Client()
        client.insert_many("sample_table", ["id"], [("a",), ("b",), ("c",)])
        self.assertEqual(client.rows_written, 3)
        self.assertEqual(client.query_count, 3)


class D1MetadataTests(unittest.TestCase):
    @patch("import_webp_public_domain_to_d1.urllib.request.urlopen")
    def test_database_file_size_uses_official_metadata_endpoint(self, urlopen):
        response = urlopen.return_value.__enter__.return_value
        response.read.return_value = json.dumps({
            "success": True,
            "result": {
                "uuid": DATABASE_ID,
                "name": "bible-study-production",
                "file_size": 123456,
            },
        }).encode("utf-8")

        client = RecordingD1Client()
        self.assertEqual(client.database_file_size_bytes(), 123456)
        request = urlopen.call_args.args[0]
        self.assertEqual(request.method, "GET")
        self.assertIn("/d1/database/" + DATABASE_ID, request.full_url)
        self.assertIn("fields=uuid%2Cname%2Cfile_size", request.full_url)

    @patch("import_webp_public_domain_to_d1.urllib.request.urlopen")
    def test_database_file_size_rejects_a_different_database(self, urlopen):
        response = urlopen.return_value.__enter__.return_value
        response.read.return_value = json.dumps({
            "success": True,
            "result": {
                "uuid": "00000000-0000-0000-0000-000000000000",
                "name": "another-database",
                "file_size": 123456,
            },
        }).encode("utf-8")

        with self.assertRaises(ImportErrorSafe):
            RecordingD1Client().database_file_size_bytes()

    @patch("import_webp_public_domain_to_d1.urllib.request.urlopen")
    def test_database_file_size_rejects_missing_or_invalid_size(self, urlopen):
        response = urlopen.return_value.__enter__.return_value
        response.read.return_value = json.dumps({
            "success": True,
            "result": {
                "uuid": DATABASE_ID,
                "name": "bible-study-production",
                "file_size": None,
            },
        }).encode("utf-8")

        with self.assertRaises(ImportErrorSafe):
            RecordingD1Client().database_file_size_bytes()


class ImportRunSchemaTests(unittest.TestCase):
    def test_import_run_row_matches_all_migration_columns(self):
        row = build_scripture_import_run_row(
            "https://ebible.org/Scriptures/engwebp_usfm.zip",
            2_908_007,
            1_798_000_000_000,
            "2.5",
            '{"schema_version":1}',
        )
        self.assertEqual(len(row), 22)
        self.assertEqual(len(row), len(SCRIPTURE_IMPORT_RUN_COLUMNS))
        self.assertEqual(row[0], IMPORT_RUN_ID)
        self.assertEqual(row[5], ARCHIVE_SHA256)
        self.assertEqual(row[11], "acquired")
        self.assertEqual(row[12], '{"schema_version":1}')
        self.assertIsNone(row[18])
        self.assertIsNone(row[19])

class ImportRestartSafetyTests(unittest.TestCase):
    def test_missing_run_allows_a_new_import(self) -> None:
        client = ExistingImportStateClient([])
        self.assertIsNone(existing_import_status(client))
        self.assertEqual(client.queries[0][1], [IMPORT_RUN_ID])

    def test_successfully_published_run_is_detected(self) -> None:
        client = ExistingImportStateClient([{
            "run_status": "published",
            "source_archive_sha256": ARCHIVE_SHA256,
            "edition_id": EDITION_ID,
            "versification_scheme_id": SCHEME_ID,
            "edition_status": "available",
        }])
        state = existing_import_status(client)
        self.assertEqual(state, {"run_status": "published", "edition_status": "available"})

    def test_run_id_cannot_be_reused_for_a_different_archive(self) -> None:
        client = ExistingImportStateClient([{
            "run_status": "inventoried",
            "source_archive_sha256": "f" * 64,
            "edition_id": EDITION_ID,
            "versification_scheme_id": SCHEME_ID,
            "edition_status": "draft",
        }])
        with self.assertRaises(ImportErrorSafe):
            existing_import_status(client)

    def test_failed_run_is_not_silently_restarted(self) -> None:
        client = ExistingImportStateClient([{
            "run_status": "failed",
            "source_archive_sha256": ARCHIVE_SHA256,
            "edition_id": EDITION_ID,
            "versification_scheme_id": SCHEME_ID,
            "edition_status": "draft",
        }])
        with self.assertRaises(ImportErrorSafe):
            existing_import_status(client)


if __name__ == "__main__":
    unittest.main()
