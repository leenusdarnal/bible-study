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
    compact_verse_projection,
    _size_bounded_groups,
)


class RecordingD1Client(D1Client):
    def __init__(self) -> None:
        super().__init__("test-token")
        self.calls: list[dict[str, Any]] = []

    def batch(self, statements: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if len(statements) != 1:
            raise AssertionError("D1 REST client must issue one SQL statement per request.")
        statement = statements[0]
        self.calls.append(statement)
        values = statement["sql"].split("VALUES", 1)[1]
        written = values.count("),(") + 1
        self.rows_written += written
        self.query_count += 1
        return [{
            "success": True,
            "meta": {"rows_written": written},
            "results": [],
        }]


class ExistingImportStateClient:
    def __init__(self, rows: list[dict[str, str]]) -> None:
        self.result_rows = rows
        self.queries: list[tuple[str, list[Any]]] = []

    def rows(self, sql: str, params: list[Any]) -> list[dict[str, str]]:
        self.queries.append((sql, params))
        return self.result_rows


class D1WriteSafetyTests(unittest.TestCase):
    def test_insert_many_uses_d1_rest_sql_params_and_sql_null(self) -> None:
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
        statement = client.calls[0]
        self.assertIn("VALUES", statement["sql"])
        self.assertIn("NULL", statement["sql"])
        self.assertNotIn(None, statement["params"])
        self.assertTrue(all(isinstance(value, str) for value in statement["params"]))
        self.assertEqual(
            statement["params"],
            ["one", "source text", "1", "two", "more text", "present", "2"],
        )

    def test_insert_many_keeps_multirow_queries_under_d1_parameter_limit(self) -> None:
        client = RecordingD1Client()
        columns = [f"column_{index}" for index in range(19)]
        row = tuple(f"value-{index}" for index in range(19))
        client.insert_many(
            "sample_table",
            columns,
            [row for _ in range(9)],
            max_statements_per_batch=20,
        )
        self.assertEqual(len(client.calls), 3)
        self.assertTrue(all(len(statement["params"]) <= 90 for statement in client.calls))
        self.assertEqual(sum(statement["sql"].count("),(") + 1 for statement in client.calls), 9)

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
        self.assertEqual(client.query_count, 1)



class D1ReadOnlyModeTests(unittest.TestCase):
    def test_read_only_client_blocks_write_before_network_access(self):
        client = D1Client("test-token", read_only=True)
        with patch("import_webp_public_domain_to_d1.urllib.request.urlopen") as urlopen:
            with self.assertRaises(ImportErrorSafe):
                client.query("INSERT INTO sample_table(id) VALUES (?)", ["one"])
            urlopen.assert_not_called()

    def test_read_only_client_blocks_schema_changes(self):
        client = D1Client("test-token", read_only=True)
        with patch("import_webp_public_domain_to_d1.urllib.request.urlopen") as urlopen:
            with self.assertRaises(ImportErrorSafe):
                client.query("CREATE TABLE sample_table(id TEXT)", [])
            urlopen.assert_not_called()

    def test_read_only_client_blocks_pragma_and_multi_statement_queries(self):
        client = D1Client("test-token", read_only=True)
        with patch("import_webp_public_domain_to_d1.urllib.request.urlopen") as urlopen:
            with self.assertRaises(ImportErrorSafe):
                client.query("PRAGMA writable_schema = ON")
            with self.assertRaises(ImportErrorSafe):
                client.query("SELECT 1; DELETE FROM scripture_import_runs")
            urlopen.assert_not_called()

    def test_read_only_client_blocks_insert_many_before_network_access(self):
        client = D1Client("test-token", read_only=True)
        with patch("import_webp_public_domain_to_d1.urllib.request.urlopen") as urlopen:
            with self.assertRaises(ImportErrorSafe):
                client.insert_many("sample_table", ["id"], [("one",)])
            urlopen.assert_not_called()

    @patch("import_webp_public_domain_to_d1.urllib.request.urlopen")
    def test_read_only_client_allows_select(self, urlopen):
        response = urlopen.return_value.__enter__.return_value
        response.read.return_value = json.dumps({
            "success": True,
            "result": [{
                "success": True,
                "meta": {"rows_written": 0},
                "results": [{"value": 1}],
            }],
        }).encode("utf-8")
        client = D1Client("test-token", read_only=True)
        result = client.rows("SELECT 1 AS value")
        self.assertEqual(result, [{"value": 1}])
        urlopen.assert_called_once()


class D1RestRequestTests(unittest.TestCase):
    @patch("import_webp_public_domain_to_d1.urllib.request.urlopen")
    def test_query_sends_documented_sql_and_params_shape(self, urlopen):
        response = urlopen.return_value.__enter__.return_value
        response.read.return_value = json.dumps({
            "success": True,
            "result": [{
                "success": True,
                "meta": {"rows_written": 0},
                "results": [{"value": 7}],
            }],
        }).encode("utf-8")
        client = D1Client("test-token")
        result = client.query("SELECT ? AS value", ["7"])
        request = urlopen.call_args.args[0]
        body = json.loads(request.data.decode("utf-8"))
        self.assertEqual(body, {"sql": "SELECT ? AS value", "params": ["7"]})
        self.assertNotIn("batch", body)
        self.assertEqual(result["results"], [{"value": 7}])

    def test_batch_helper_rejects_multiple_rest_statements(self) -> None:
        client = D1Client("test-token")
        with self.assertRaises(ImportErrorSafe):
            client.batch([
                {"sql": "SELECT 1", "params": []},
                {"sql": "SELECT 2", "params": []},
            ])

    def test_rest_query_rejects_more_than_ninety_parameters(self) -> None:
        client = D1Client("test-token")
        with self.assertRaises(ImportErrorSafe):
            client.batch([{"sql": "SELECT ?", "params": ["x"] * 91}])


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

class CompactVerseProjectionTests(unittest.TestCase):
    def test_projection_keeps_reference_and_review_metadata_without_source_text(self):
        result = compact_verse_projection({
            "source_book_id": "1KI",
            "chapter_label": "8",
            "verse_label": "1",
            "text": "This source wording must remain only in the content tree.",
            "content_state": "text",
            "annotation_count": 0,
            "review_required": False,
        })
        self.assertEqual(result, {
            "verse_label": "1",
            "content_state": "text",
            "annotation_count": 0,
            "review_required": False,
        })
        self.assertNotIn("text", result)
        self.assertNotIn("source_book_id", result)
        self.assertNotIn("chapter_label", result)

    def test_projection_preserves_annotation_only_anchors(self):
        result = compact_verse_projection({
            "verse_label": "24",
            "text": "",
            "content_state": "annotation_only",
            "annotation_count": 2,
            "review_required": True,
        })
        self.assertEqual(result["content_state"], "annotation_only")
        self.assertEqual(result["annotation_count"], 2)
        self.assertTrue(result["review_required"])

    def test_projection_rejects_invalid_state_and_metadata(self):
        with self.assertRaises(ImportErrorSafe):
            compact_verse_projection({
                "verse_label": "1",
                "content_state": "unknown",
                "annotation_count": 0,
            })
        with self.assertRaises(ImportErrorSafe):
            compact_verse_projection({
                "verse_label": "1",
                "content_state": "text",
                "annotation_count": -1,
            })
        with self.assertRaises(ImportErrorSafe):
            compact_verse_projection({
                "verse_label": "",
                "content_state": "text",
                "annotation_count": 0,
            })


class ReadbackGroupingTests(unittest.TestCase):
    def test_groups_readback_rows_under_size_and_count_limits(self):
        rows = [
            {"id": str(index), "size": size}
            for index, size in enumerate([2, 2, 3, 1, 4, 1])
        ]
        groups = list(
            _size_bounded_groups(
                rows,
                lambda item: item["size"],
                max_group_bytes=5,
                max_group_items=3,
            )
        )
        self.assertEqual([[item["id"] for item in group] for group in groups], [
            ["0", "1"],
            ["2", "3"],
            ["4", "5"],
        ])
        self.assertTrue(all(sum(item["size"] for item in group) <= 5 for group in groups))
        self.assertTrue(all(len(group) <= 3 for group in groups))

    def test_rejects_a_single_readback_record_over_the_limit(self):
        with self.assertRaises(ImportErrorSafe):
            list(_size_bounded_groups(
                [{"id": "too-large"}],
                lambda item: 11,
                max_group_bytes=10,
            ))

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
