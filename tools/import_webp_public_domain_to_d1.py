#!/usr/bin/env python3
"""Import the owner-approved unchanged WEBP Protestant Edition into production D1.

The process downloads and verifies the exact signed publisher archive, converts it
in an ephemeral runner workspace, writes only to the existing production D1, and
publishes only after exact-count and SHA-256 read-back checks. Scripture text is
never printed or uploaded as a workflow artifact.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
import time
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path, PurePosixPath
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from scripture_import_preflight import run_preflight  # noqa: E402
from usfm_batch_conversion import run_batch  # noqa: E402
from usfm_to_structured_content import load_registry  # noqa: E402
from verify_ebible_archive_signature import verify_signed_archive  # noqa: E402

DATABASE_ID = "e28465a5-abd5-423f-bfa6-513792d1b229"
ACCOUNT_ID = "3ce0e72f755fc1fabfb99aa234a5ce17"
EDITION_ID = "edition-webp-updated"
SCHEME_ID = "scheme-webp-protestant-native-v1"
SCHEME_CODE = "webp-protestant-native-v1"
IMPORT_RUN_ID = "import-webp-20261226-b9d3c346ca74"
ARCHIVE_SHA256 = "b9d3c346ca744451a0061599d800125107ac5ffbfda0a45cbb3a068e3c00c003"
SIGNER_FINGERPRINT = "54D714D76956DA6673DC1EEA5F62009D93505F26"
OWNER_APPROVAL = "OWNER-APPROVAL-2026-12-26"
PUBLICATION_PROFILE = "webp-public-domain-66-v1"
EXPECTED_BOOKS = 66
EXPECTED_CHAPTERS = 1189
EXPECTED_VERSES = 31103
EXPECTED_USFM_MEMBERS = 68
MAX_ROW_BYTES = 1_800_000
MAX_DATABASE_BYTES = 400_000_000
MAX_DAILY_WRITES = 90_000
MIGRATION_VERSION = "0008_webp_public_domain_chapter_documents"
SCRIPTURE_IMPORT_RUN_COLUMNS = [
    "id", "edition_id", "versification_scheme_id", "source_archive_url", "source_archive_object_key",
    "source_archive_sha256", "source_archive_size_bytes", "source_retrieved_at",
    "parser_name", "parser_version", "parser_compatibility_profile", "status",
    "manifest_json", "validation_summary_json", "approved_by", "approval_reference", "approved_at",
    "published_at", "failure_code", "failure_summary", "created_at", "updated_at",
]
MIGRATION_PATH = ROOT / "docs/sql/0008_webp_public_domain_chapter_documents.sql"
CORE_66 = set("""
GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB
PSA PRO ECC SNG ISA JER LAM EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP
HAG ZEC MAL MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI
2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV
""".split())


class ImportErrorSafe(RuntimeError):
    """Raised when source, rights, import or production checks do not pass."""


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def json_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ImportErrorSafe(f"Cannot read required metadata file {path.name}: {type(exc).__name__}") from exc
    if not isinstance(value, dict):
        raise ImportErrorSafe(f"Required metadata file {path.name} must contain an object.")
    return value


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ImportErrorSafe(message)


class D1Client:
    """Minimal parameterized Cloudflare D1 REST client."""

    def __init__(
        self,
        token: str,
        account_id: str = ACCOUNT_ID,
        database_id: str = DATABASE_ID,
        *,
        read_only: bool = False,
    ):
        self.token = token
        self.account_id = account_id
        self.database_id = database_id
        self.read_only = read_only
        self.url = (
            "https://api.cloudflare.com/client/v4/accounts/"
            f"{account_id}/d1/database/{database_id}/query"
        )
        self.rows_written = 0
        self.query_count = 0

    def batch(self, statements: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Execute exactly one parameterized SQL statement through the D1 REST API."""
        if not statements:
            return []
        if len(statements) != 1:
            raise ImportErrorSafe(
                "The D1 REST query endpoint accepts one SQL statement per request."
            )
        statement = statements[0]
        sql_text = statement.get("sql", "")
        if not isinstance(sql_text, str) or not sql_text.strip():
            raise ImportErrorSafe("D1 query must contain one SQL statement.")
        if self.read_only:
            normalized_sql = sql_text.strip().rstrip(";")
            sql_kind = normalized_sql.lstrip().split(None, 1)[0].upper()
            if sql_kind not in {"SELECT", "EXPLAIN"} or ";" in normalized_sql:
                raise ImportErrorSafe("Read-only D1 client rejected a write, pragma or multi-statement query.")
        params = statement.get("params", [])
        if not isinstance(params, list) or any(value is None for value in params):
            raise ImportErrorSafe(
                "D1 REST parameters must be non-null scalar values; use SQL NULL for null columns."
            )
        if len(params) > 90:
            raise ImportErrorSafe("D1 query exceeds the 90-parameter safety limit.")

        body = json.dumps(
            {
                "sql": statement["sql"],
                "params": [value if isinstance(value, str) else str(value) for value in params],
            },
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode("utf-8")
        if len(body) > 7_500_000:
            raise ImportErrorSafe("A D1 REST request exceeded the 7.5 MB safety limit.")

        request = urllib.request.Request(
            self.url,
            data=body,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )
        payload: dict[str, Any] | None = None
        for attempt in range(5):
            try:
                with urllib.request.urlopen(request, timeout=90) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                break
            except urllib.error.HTTPError as exc:
                if exc.code in {429, 500, 502, 503, 504} and attempt < 4:
                    time.sleep(2 ** attempt)
                    continue
                raise ImportErrorSafe(f"Cloudflare D1 request failed with HTTP {exc.code}.") from exc
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                if attempt < 4:
                    time.sleep(2 ** attempt)
                    continue
                raise ImportErrorSafe(
                    f"Cloudflare D1 request failed: {type(exc).__name__}."
                ) from exc

        if not isinstance(payload, dict) or payload.get("success") is not True:
            codes = [
                item.get("code")
                for item in (payload or {}).get("errors", [])
                if isinstance(item, dict)
            ]
            raise ImportErrorSafe(f"Cloudflare D1 rejected the query (error codes: {codes[:5]}).")
        results = payload.get("result")
        if not isinstance(results, list) or len(results) != 1:
            raise ImportErrorSafe("Cloudflare D1 returned an unexpected single-query result.")
        result = results[0]
        if not isinstance(result, dict) or result.get("success") is False:
            raise ImportErrorSafe("Cloudflare D1 reported a failed SQL statement.")
        meta = result.get("meta") or {}
        if isinstance(meta.get("rows_written"), (int, float)):
            self.rows_written += int(meta["rows_written"])
        self.query_count += 1
        if self.rows_written > MAX_DAILY_WRITES:
            raise ImportErrorSafe(
                f"D1 write count exceeded the import safety budget ({MAX_DAILY_WRITES})."
            )
        return [result]

    def query(self, sql: str, params: list[Any] | None = None) -> dict[str, Any]:
        results = self.batch([{"sql": sql, "params": params or []}])
        return results[0]

    def rows(self, sql: str, params: list[Any] | None = None) -> list[dict[str, Any]]:
        result = self.query(sql, params)
        rows = result.get("results", [])
        if not isinstance(rows, list):
            raise ImportErrorSafe("Cloudflare D1 returned a malformed row result.")
        return rows

    def rows_batch(self, queries: list[tuple[str, list[Any]]]) -> list[list[dict[str, Any]]]:
        """Compatibility helper; REST queries are issued one at a time."""
        return [self.rows(sql, params) for sql, params in queries]


    def database_file_size_bytes(self) -> int:
        """Read D1 storage size from Cloudflare's database-details endpoint."""
        url = (
            "https://api.cloudflare.com/client/v4/accounts/"
            f"{self.account_id}/d1/database/{self.database_id}"
            "?fields=uuid%2Cname%2Cfile_size"
        )
        request = urllib.request.Request(
            url,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Accept": "application/json",
            },
            method="GET",
        )
        payload: dict[str, Any] | None = None
        for attempt in range(5):
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                break
            except urllib.error.HTTPError as exc:
                if exc.code in {429, 500, 502, 503, 504} and attempt < 4:
                    time.sleep(2 ** attempt)
                    continue
                raise ImportErrorSafe(
                    f"Cloudflare D1 metadata request failed with HTTP {exc.code}."
                ) from exc
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                if attempt < 4:
                    time.sleep(2 ** attempt)
                    continue
                raise ImportErrorSafe(
                    f"Cloudflare D1 metadata request failed: {type(exc).__name__}."
                ) from exc

        if not isinstance(payload, dict) or payload.get("success") is not True:
            raise ImportErrorSafe("Cloudflare D1 metadata response was not successful.")
        database = payload.get("result")
        if not isinstance(database, dict):
            raise ImportErrorSafe("Cloudflare D1 metadata response is malformed.")
        if database.get("uuid") != self.database_id or database.get("name") != "bible-study-production":
            raise ImportErrorSafe("Cloudflare D1 metadata does not identify the approved production database.")
        file_size = database.get("file_size")
        if isinstance(file_size, bool) or not isinstance(file_size, (int, float)) or file_size < 0:
            raise ImportErrorSafe("Cloudflare D1 metadata did not contain a valid database file size.")
        return int(file_size)

    def insert_many(
        self,
        table: str,
        columns: list[str],
        rows: list[tuple[Any, ...]],
        *,
        max_statements_per_batch: int = 20,
    ) -> None:
        """Insert multiple rows using bounded multi-row SQL via the D1 REST API."""
        if not rows:
            return
        if not re.fullmatch(r"[a-z_][a-z0-9_]*", table):
            raise ImportErrorSafe("Unsafe D1 table identifier.")
        if not all(re.fullmatch(r"[a-z_][a-z0-9_]*", column) for column in columns):
            raise ImportErrorSafe("Unsafe D1 column identifier.")
        width = len(columns)
        if width < 1 or width > 90:
            raise ImportErrorSafe("D1 insert has an invalid number of columns.")
        if max_statements_per_batch < 1:
            raise ImportErrorSafe("D1 insert batch size must be positive.")

        def build_statement(group: list[tuple[Any, ...]]) -> dict[str, Any]:
            value_groups: list[str] = []
            params: list[str] = []
            for row in group:
                if len(row) != width:
                    raise ImportErrorSafe(f"Malformed insert row for {table}.")
                placeholders: list[str] = []
                for value in row:
                    if value is None:
                        placeholders.append("NULL")
                    else:
                        placeholders.append("?")
                        params.append(value if isinstance(value, str) else str(value))
                value_groups.append("(" + ",".join(placeholders) + ")")
            sql = (
                f"INSERT OR IGNORE INTO {table} ({','.join(columns)}) "
                f"VALUES {','.join(value_groups)}"
            )
            return {"sql": sql, "params": params}

        def encoded_size(statement: dict[str, Any]) -> int:
            return len(json.dumps(
                statement,
                separators=(",", ":"),
                ensure_ascii=False,
            ).encode("utf-8"))

        pending: list[tuple[Any, ...]] = []

        def flush(group: list[tuple[Any, ...]]) -> None:
            if group:
                self.query_statement(build_statement(group))

        for row in rows:
            if len(row) != width:
                raise ImportErrorSafe(f"Malformed insert row for {table}.")
            candidate = pending + [row]
            statement = build_statement(candidate)
            if pending and (
                len(candidate) > max_statements_per_batch
                or len(statement["params"]) > 90
                or encoded_size(statement) > 7_500_000
            ):
                flush(pending)
                pending = [row]
                single = build_statement(pending)
                if len(single["params"]) > 90 or encoded_size(single) > 7_500_000:
                    raise ImportErrorSafe(f"A single D1 row for {table} exceeds request limits.")
            else:
                pending = candidate

        flush(pending)

    def query_statement(self, statement: dict[str, Any]) -> dict[str, Any]:
        """Execute a prebuilt statement through the same REST validation path."""
        return self.batch([statement])[0]



def _migration_statements(source: str) -> list[str]:
    buffer = ""
    statements: list[str] = []
    for line in source.splitlines(keepends=True):
        buffer += line
        if sqlite3.complete_statement(buffer):
            statement = buffer.strip()
            buffer = ""
            if statement and not all(
                not item.strip() or item.lstrip().startswith("--")
                for item in statement.splitlines()
            ):
                statements.append(statement)
    if buffer.strip():
        raise ImportErrorSafe("Migration 0008 contains an incomplete SQL statement.")
    return statements


def apply_migration(client: D1Client) -> str:
    raw = MIGRATION_PATH.read_bytes()
    checksum = sha256(raw)
    client.query(
        "CREATE TABLE IF NOT EXISTS bible_study_schema_migrations ("
        "version TEXT PRIMARY KEY NOT NULL, checksum_sha256 TEXT NOT NULL, applied_at INTEGER NOT NULL)"
    )
    existing = client.rows(
        "SELECT checksum_sha256 FROM bible_study_schema_migrations WHERE version = ?",
        [MIGRATION_VERSION],
    )
    if existing:
        if existing[0].get("checksum_sha256") != checksum:
            raise ImportErrorSafe("Migration 0008 checksum differs from the previously applied version.")
        return checksum

    columns = {
        row.get("name")
        for row in client.rows("PRAGMA table_info(scripture_import_files)")
    }
    statements = _migration_statements(raw.decode("utf-8"))
    for statement in statements:
        if statement.lstrip().upper().startswith("CREATE TABLE IF NOT EXISTS BIBLE_STUDY_SCHEMA_MIGRATIONS"):
            continue
        if statement.lstrip().upper().startswith("ALTER TABLE SCRIPTURE_IMPORT_FILES"):
            if "canonical_usx_content" in columns:
                continue
        client.query(statement)
    client.query(
        "INSERT INTO bible_study_schema_migrations(version, checksum_sha256, applied_at) VALUES(?,?,?)",
        [MIGRATION_VERSION, checksum, int(time.time() * 1000)],
    )
    found = client.rows(
        "SELECT checksum_sha256 FROM bible_study_schema_migrations WHERE version = ?",
        [MIGRATION_VERSION],
    )
    require(bool(found) and found[0]["checksum_sha256"] == checksum, "Migration 0008 read-back checksum failed.")
    return checksum


def build_scripture_import_run_row(
    source_url: str,
    archive_size_bytes: int,
    retrieved_at: int,
    parser_profile: str,
    manifest_json: str,
) -> tuple[Any, ...]:
    """Build a row that exactly matches migration 0007's immutable run schema."""
    return (
        IMPORT_RUN_ID,
        EDITION_ID,
        SCHEME_ID,
        source_url,
        f"external://ebible.org/Scriptures/engwebp_usfm.zip#sha256={ARCHIVE_SHA256}",
        ARCHIVE_SHA256,
        archive_size_bytes,
        retrieved_at,
        "usfmtc",
        "0.4.10",
        parser_profile,
        "acquired",
        manifest_json,
        None,  # validation_summary_json
        None,  # approved_by
        None,  # approval_reference
        None,  # approved_at
        None,  # published_at
        None,  # failure_code
        None,  # failure_summary
        retrieved_at,
        retrieved_at,
    )


def _safe_relative(value: str) -> bool:
    if not value or "\\" in value or "\x00" in value:
        return False
    path = PurePosixPath(value)
    return not path.is_absolute() and all(part not in {"", ".", ".."} for part in path.parts)


def _read_work_map(client: D1Client) -> tuple[dict[str, str], list[str]]:
    rows = client.rows(
        "SELECT cb.position, cb.work_id, sw.usfm_code "
        "FROM canon_books cb JOIN scriptural_works sw ON sw.id = cb.work_id "
        "WHERE cb.canon_id = ? ORDER BY cb.position",
        ["canon-protestant-66"],
    )
    require(len(rows) == EXPECTED_BOOKS, "Production D1 must contain the existing 66-book canon before import.")
    codes = [str(row["usfm_code"]) for row in rows]
    require(set(codes) == CORE_66 and len(codes) == EXPECTED_BOOKS, "Production D1 66-book catalogue does not match the approved Protestant book set.")
    return {str(row["usfm_code"]): str(row["work_id"]) for row in rows}, codes


def _chapter_rows(chapter_index: dict[str, Any]) -> dict[str, dict[str, Any]]:
    editions = chapter_index.get("editions")
    webp = editions.get("WEBP") if isinstance(editions, dict) else None
    require(isinstance(webp, dict), "Source-native WEBP chapter index is missing.")
    books = webp.get("books")
    require(isinstance(books, list) and len(books) == EXPECTED_BOOKS, "WEBP chapter index must contain all 66 books.")
    output: dict[str, dict[str, Any]] = {}
    chapter_total = 0
    for book in books:
        code = book.get("book_id")
        chapters = book.get("chapters")
        require(isinstance(code, str) and code in CORE_66 and isinstance(chapters, list), "WEBP chapter index contains an invalid book.")
        require(len(chapters) == book.get("chapter_count"), f"WEBP chapter count mismatch for {code}.")
        for order, chapter in enumerate(chapters, start=1):
            label = str(chapter.get("chapter_label"))
            count = chapter.get("verse_count")
            require(label == str(order) and isinstance(count, int) and count > 0, f"Invalid WEBP chapter/verse count for {code}.")
            output[f"{code}:{label}"] = {"chapter_order": order, "verse_count": count}
            chapter_total += 1
    require(chapter_total == EXPECTED_CHAPTERS, "WEBP chapter index does not contain exactly 1,189 chapters.")
    return output


def _source_member_data(
    source_record: dict[str, Any], conversion: dict[str, Any], source_root: Path,
    output_root: Path, work_map: dict[str, str], chapter_map: dict[str, dict[str, Any]],
) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    complete_members = source_record.get("member_inventory")
    require(isinstance(complete_members, list), "Complete WEBP ZIP inventory is missing.")
    members = [
        item for item in complete_members
        if isinstance(item, dict)
        and isinstance(item.get("name"), str)
        and PurePosixPath(item["name"].lower()).suffix in {".usfm", ".sfm"}
    ]
    require(len(members) == EXPECTED_USFM_MEMBERS, "WEBP source inventory must contain exactly 68 USFM members.")
    converted_root = output_root / "converted"
    canonical_root = output_root / "canonical-usx-local"
    file_records: list[dict[str, Any]] = []
    converted_by_book: dict[str, dict[str, Any]] = {}
    names_seen: set[str] = set()

    for member in members:
        name = member.get("name")
        source_hash = member.get("sha256_uncompressed")
        size = member.get("uncompressed_size_bytes")
        books = member.get("book_ids", [])
        require(isinstance(name, str) and _safe_relative(name) and name not in names_seen, "WEBP archive contains an invalid or duplicate USFM member path.")
        names_seen.add(name)
        require(isinstance(source_hash, str) and re.fullmatch(r"[0-9a-f]{64}", source_hash), f"Invalid source member checksum for {name}.")
        require(isinstance(size, int) and size >= 0, f"Invalid source member size for {name}.")
        source_path = source_root.joinpath(*PurePosixPath(name).parts).resolve()
        require(source_path.is_relative_to(source_root.resolve()) and source_path.is_file(), f"Extracted WEBP member is missing: {name}.")
        raw_source = source_path.read_bytes()
        require(sha256(raw_source) == source_hash and len(raw_source) == size, f"Extracted WEBP member hash/size mismatch: {name}.")
        canonical_path = canonical_root / (hashlib.sha256(name.encode("utf-8")).hexdigest()[:16] + ".xml")
        require(canonical_path.is_file(), f"Canonical USX member is missing: {name}.")
        canonical_bytes = canonical_path.read_bytes()
        canonical_hash = sha256(canonical_bytes)
        book_ids = books if isinstance(books, list) else []
        included = len(book_ids) == 1 and book_ids[0] in CORE_66
        if included:
            code = book_ids[0]
            require(code in work_map and code not in converted_by_book, f"Missing or duplicate converted WEBP book: {code}.")
            converted_path = converted_root / f"{code}.json"
            converted = load_json(converted_path)
            require(
                converted.get("source", {}).get("source_sha256") == source_hash
                and converted.get("source", {}).get("source_member") == name
                and converted.get("book", {}).get("code") == code,
                f"Converted WEBP file provenance mismatch for {code}.",
            )
            require(converted.get("readiness") == "ready_for_editorial_validation", f"WEBP converter still requires review for {code}.")
            require(not converted.get("unresolved_markers") and not converted.get("pending_marker_reviews"), f"WEBP contains unresolved or unreviewed markers in {code}.")
            converted_by_book[code] = converted
            chapter_count = sum(1 for k in chapter_map if k.startswith(code + ":"))
            verse_marker_count = sum(
                meta["verse_count"] for key, meta in chapter_map.items()
                if key.startswith(code + ":")
            )
            file_id = f"webp-source-file-{code.lower()}"
            file_records.append({
                "id": file_id, "member_name": name, "member_sha256": source_hash,
                "member_size_bytes": size, "book_code": code, "work_id": work_map[code],
                "parse_status": "parsed", "declared_usfm_version": None,
                "parser_compatibility_profile": converted["source"]["parser"]["compatibility_profile"],
                "canonical_usx_object_key": f"d1-canonical-usx/webp/{code.lower()}.xml",
                "canonical_usx_sha256": canonical_hash,
                "canonical_usx_content": canonical_bytes.decode("utf-8"),
                "chapter_count": chapter_count, "verse_marker_count": verse_marker_count,
                "warning_count": 0, "error_count": 0,
                "canonical_path": canonical_path,
            })
        else:
            file_id = "webp-source-file-excluded-" + hashlib.sha256(name.encode("utf-8")).hexdigest()[:12]
            file_records.append({
                "id": file_id, "member_name": name, "member_sha256": source_hash,
                "member_size_bytes": size, "book_code": None, "work_id": None,
                "parse_status": "skipped", "declared_usfm_version": None,
                "parser_compatibility_profile": "2.5",
                "canonical_usx_object_key": f"ephemeral-canonical-usx/webp/{hashlib.sha256(name.encode()).hexdigest()[:16]}.xml",
                "canonical_usx_sha256": canonical_hash, "canonical_usx_content": None,
                "chapter_count": 0, "verse_marker_count": 0,
                "warning_count": 0, "error_count": 0,
                "canonical_path": canonical_path,
            })
    require(set(converted_by_book) == CORE_66, "WEBP batch conversion did not produce all 66 canonical books.")
    return file_records, converted_by_book


def compact_verse_projection(row: dict[str, Any]) -> dict[str, Any]:
    """Keep verse identity/state metadata without duplicating source wording.

    Exact Scripture wording is stored once in the loss-preserving content node
    tree. The chapter's separate search_text column provides the search index.
    """
    label = row.get("verse_label")
    state = row.get("content_state")
    annotation_count = row.get("annotation_count")
    review_required = row.get("review_required", False)
    if not isinstance(label, str) or not label:
        raise ImportErrorSafe("Converted WEBP verse projection has no source verse label.")
    if state not in {"text", "annotation_only", "empty_marker"}:
        raise ImportErrorSafe("Converted WEBP verse projection has an invalid content state.")
    if (
        isinstance(annotation_count, bool)
        or not isinstance(annotation_count, int)
        or annotation_count < 0
    ):
        raise ImportErrorSafe("Converted WEBP verse projection has an invalid annotation count.")
    if not isinstance(review_required, bool):
        raise ImportErrorSafe("Converted WEBP verse projection has an invalid review flag.")
    return {
        "verse_label": label,
        "content_state": state,
        "annotation_count": annotation_count,
        "review_required": review_required,
    }


def build_chapter_payloads(
    converted_by_book: dict[str, dict[str, Any]],
    chapter_map: dict[str, dict[str, Any]],
    work_map: dict[str, str],
    file_by_book: dict[str, dict[str, Any]],
    book_order: list[str],
) -> tuple[list[dict[str, Any]], int]:
    """Build one loss-preserving D1 document per chapter; verse projections stay inside it."""
    chapter_docs: list[dict[str, Any]] = []
    now = int(time.time() * 1000)
    observed_total = 0

    for code in book_order:
        converted = converted_by_book[code]
        source = converted["source"]
        book = converted["book"]
        file_record = file_by_book[code]
        work_id = work_map[code]
        chapter_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in converted["verse_projections"]:
            label = str(row.get("chapter_label"))
            chapter_groups[label].append(row)
        block_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for block in converted["content_blocks"]:
            label = block.get("chapter_label")
            target = str(label) if label not in (None, "") else "1"
            block_groups[target].append(block)
        event_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for event in converted.get("document_events", []):
            label = event.get("chapter_label")
            target = str(label) if label not in (None, "") else "1"
            event_groups[target].append(event)

        for key, chapter_meta in chapter_map.items():
            if not key.startswith(code + ":"):
                continue
            chapter_label = key.split(":", 1)[1]
            chapter_order = chapter_meta["chapter_order"]
            verse_rows = chapter_groups.get(chapter_label, [])
            require(len(verse_rows) == chapter_meta["verse_count"], f"Converter verse count mismatch in {code} {chapter_label}.")
            observed_labels = [str(row.get("verse_label")) for row in verse_rows]
            require(observed_labels == [str(x) for x in range(1, chapter_meta["verse_count"] + 1)], f"Converter verse labels are not contiguous in {code} {chapter_label}.")
            chapter_id = f"webp-native-chapter-{code.lower()}-{chapter_order:03d}"
            document_id = f"webp-native-doc-{code.lower()}-{chapter_order:03d}"
            included_blocks = block_groups.get(chapter_label, [])
            included_events = event_groups.get(chapter_label, [])
            document = {
                "schema_version": 1,
                "edition": {"id": EDITION_ID, "code": "WEBP", "name": "World English Bible Updated — Protestant Edition"},
                "source": {
                    "source_id": "engwebp",
                    "archive_sha256": ARCHIVE_SHA256,
                    "source_member": source["source_member"],
                    "source_member_sha256": source["source_sha256"],
                    "parser": source["parser"],
                    "converter": converted["converter"],
                },
                "book": {"id": work_id, "usfm_code": code, "name": book["name"]},
                "chapter": {"id": chapter_id, "label": chapter_label, "order": chapter_order},
                # Text is intentionally excluded from verse projections:
                # source wording exists exactly once in content_blocks.nodes.
                "verse_projections": [compact_verse_projection(row) for row in verse_rows],
                "content_blocks": included_blocks,
                "document_events": included_events,
                "source_preservation": {
                    "text_unchanged": True,
                    "punctuation_unchanged": True,
                    "source_marker_attributes_retained": True,
                    "footnote_and_cross_reference_nodes_retained": True,
                    "source_order_retained": True,
                },
            }
            encoded = json_bytes(document)
            if len(encoded) > MAX_ROW_BYTES:
                raise ImportErrorSafe(f"Structured chapter document exceeds 1.8 MB: {code} {chapter_label}.")
            content_hash = sha256(encoded)
            search_text = "\\n".join(str(row.get("text", "")) for row in verse_rows)
            total_row_bytes = (
                len(encoded)
                + len(search_text.encode("utf-8"))
                + len(str(source["source_member"]).encode("utf-8"))
                + len(str(source["source_sha256"]).encode("utf-8"))
                + len(str(work_id).encode("utf-8"))
                + len(str(chapter_label).encode("utf-8"))
                + 512
            )
            if total_row_bytes > MAX_ROW_BYTES:
                raise ImportErrorSafe(
                    f"Structured chapter row exceeds the 1.8 MB safety limit: {code} {chapter_label}."
                )
            doc_row = {
                "id": document_id, "import_run_id": IMPORT_RUN_ID,
                "edition_id": EDITION_ID, "versification_scheme_id": SCHEME_ID,
                "work_id": work_id, "chapter_id": chapter_id,
                "source_file_id": file_record["id"], "source_member": source["source_member"],
                "source_member_sha256": source["source_sha256"],
                "chapter_label": chapter_label, "chapter_order": chapter_order,
                "verse_count": len(verse_rows), "content_sha256": content_hash,
                "content_json": encoded.decode("utf-8"), "search_text": search_text,
                "created_at": now, "updated_at": now,
                "expected_bytes": total_row_bytes,
            }
            chapter_docs.append(doc_row)
            observed_total += len(verse_rows)

            for row in verse_rows:
                label = str(row["verse_label"])
                text_value = row.get("text", "")
                state = row.get("content_state")
                annotation_count = row.get("annotation_count", 0)
                require(
                    isinstance(text_value, str)
                    and isinstance(annotation_count, int)
                    and annotation_count >= 0,
                    "Converted WEBP verse projection is malformed.",
                )
                if text_value.strip():
                    require(state == "text", f"Text-bearing source unit has an incompatible content state: {code} {chapter_label}:{label}.")
                elif state == "annotation_only":
                    require(annotation_count > 0, f"Annotation-only source unit has no annotation: {code} {chapter_label}:{label}.")
                elif state == "empty_marker":
                    require(annotation_count == 0, f"Empty source marker unexpectedly contains annotations: {code} {chapter_label}:{label}.")
                else:
                    raise ImportErrorSafe(f"Empty source unit has an unsupported content state: {code} {chapter_label}:{label}.")

    require(len(chapter_docs) == EXPECTED_CHAPTERS, "WEBP chapter document total does not equal 1,189.")
    require(observed_total == EXPECTED_VERSES, "WEBP verse projection total does not equal 31,103.")
    return chapter_docs, observed_total


def create_manifest(
    batch_manifest: dict[str, Any], signature: dict[str, Any],
    rights_register: dict[str, Any], source_record: dict[str, Any],
    file_records: list[dict[str, Any]], chapter_map: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    rights = next((item for item in rights_register.get("editions", []) if item.get("edition_id") == "WEBP"), None)
    require(isinstance(rights, dict) and rights.get("rights_status") == "approved", "WEBP rights record is not approved.")
    require("WORLDWIDE" in rights.get("territories", []), "WEBP worldwide territory approval is missing.")
    require(rights.get("permissions", {}).get("redistribute") is True, "WEBP redistribution permission is not approved.")
    require(signature.get("status") == "verified" and signature.get("archive_sha256") == ARCHIVE_SHA256, "Publisher signature does not verify the approved WEBP archive.")
    require(signature.get("signer_fingerprint") == SIGNER_FINGERPRINT, "WEBP signer fingerprint does not match the pinned publisher key.")

    manifest = batch_manifest
    manifest["edition_id"] = "WEBP"
    manifest["source_id"] = "engwebp"
    manifest["territory"] = "IN"
    manifest["required_permissions"] = ["display", "cache", "transform", "redistribute"]
    manifest["publication_profile"] = PUBLICATION_PROFILE
    manifest["owner_approval_reference"] = OWNER_APPROVAL
    manifest["source_archive"]["signature_verification"] = signature
    manifest["source_archive"]["archive_object_status"] = "signature_verified_external"
    manifest["source_archive"]["sha256"] = ARCHIVE_SHA256
    manifest["source_archive"]["size_bytes"] = source_record["archive"]["size_bytes"]
    manifest["expected"].update({
        "book_count": EXPECTED_BOOKS,
        "chapter_count": EXPECTED_CHAPTERS,
        "verse_address_count": EXPECTED_VERSES,
    })
    manifest["versification"] = {
        "scheme_code": SCHEME_CODE,
        "mode": "native_source_only",
        "status": "approved",
        "approval": {
            "reviewer": "leenusdarnal",
            "reviewed_at": "2026-12-26",
            "decision_reference": OWNER_APPROVAL,
        },
        "excluded_pending_proposal_ids": [],
    }
    manifest["storage"] = {
        "mode": "d1_public_domain",
        "d1_database_id": DATABASE_ID,
        "archive_object_status": "signature_verified_external",
        "canonical_usx_objects_status": "pending_d1_write",
        "unchanged_source_text": True,
    }
    manifest["rights"] = {
        "rights_status": rights["rights_status"],
        "permissions": rights["permissions"],
        "territories": rights["territories"],
        "review": rights["review"],
    }
    manifest["expected"]["member_count"] = EXPECTED_USFM_MEMBERS
    manifest["expected"]["included_member_count"] = EXPECTED_BOOKS
    manifest["expected"]["require_all_protestant_66"] = True

    for item in manifest["archive_members"]:
        file_record = next(x for x in file_records if x["member_name"] == item["member_name"])
        item["canonical_usx_sha256"] = file_record["canonical_usx_sha256"]
        item["canonical_usx_object_key"] = file_record["canonical_usx_object_key"]
        item["canonical_usx_object_status"] = "verified" if file_record["parse_status"] == "parsed" else "verified_ephemeral"
    return manifest


def _batched_insert(client: D1Client, table: str, columns: list[str], rows: list[tuple[Any, ...]], size: int = 20) -> None:
    client.insert_many(table, columns, rows, max_statements_per_batch=size)


def _result_rows(result: dict[str, Any]) -> list[dict[str, Any]]:
    rows = result.get("results", [])
    if not isinstance(rows, list):
        raise ImportErrorSafe("Cloudflare D1 returned an invalid query result.")
    return rows


def existing_import_status(client: D1Client) -> dict[str, str] | None:
    """Return the existing run/edition state, rejecting provenance collisions."""
    rows = client.rows(
        "SELECT r.status AS run_status, r.source_archive_sha256, "
        "r.edition_id, r.versification_scheme_id, e.status AS edition_status "
        "FROM scripture_import_runs r "
        "JOIN translation_editions e ON e.id = r.edition_id "
        "WHERE r.id = ?",
        [IMPORT_RUN_ID],
    )
    if not rows:
        return None
    row = rows[0]
    require(row.get("source_archive_sha256") == ARCHIVE_SHA256, "Existing import run ID belongs to a different source archive.")
    require(row.get("edition_id") == EDITION_ID, "Existing import run ID belongs to a different edition.")
    require(row.get("versification_scheme_id") == SCHEME_ID, "Existing import run ID belongs to a different versification scheme.")
    status = row.get("run_status")
    require(status not in {"failed", "rejected"}, "Existing import run is failed/rejected; do not overwrite its audit history.")
    return {
        "run_status": str(status),
        "edition_status": str(row.get("edition_status")),
    }


def _size_bounded_groups(
    items: list[dict[str, Any]],
    size_of: Any,
    *,
    max_group_bytes: int = 5_000_000,
    max_group_items: int = 80,
) -> Iterable[list[dict[str, Any]]]:
    """Group read-back rows under a conservative response-size limit."""
    group: list[dict[str, Any]] = []
    size = 0
    for item in items:
        item_size = int(size_of(item))
        require(item_size > 0 and item_size <= max_group_bytes, "A single read-back record exceeds the response-size safety limit.")
        if group and (len(group) >= max_group_items or size + item_size > max_group_bytes):
            yield group
            group = []
            size = 0
        group.append(item)
        size += item_size
    if group:
        yield group


def verify_database(
    client: D1Client,
    file_records: list[dict[str, Any]],
    chapter_docs: list[dict[str, Any]],
    verse_address_count: int,
) -> dict[str, Any]:
    """Verify counts and every stored canonical/chapter payload by SHA-256."""
    queries = {
        "canonical_usx_file_count": (
            "SELECT COUNT(*) AS count FROM scripture_import_files "
            "WHERE import_run_id = ? AND parse_status = 'parsed'",
            [IMPORT_RUN_ID],
        ),
        "skipped_source_member_count": (
            "SELECT COUNT(*) AS count FROM scripture_import_files "
            "WHERE import_run_id = ? AND parse_status = 'skipped'",
            [IMPORT_RUN_ID],
        ),
        "chapter_document_count": (
            "SELECT COUNT(*) AS count FROM translation_chapter_documents WHERE import_run_id = ?",
            [IMPORT_RUN_ID],
        ),
        "verse_address_count": (
            "SELECT COALESCE(SUM(verse_count), 0) AS count "
            "FROM translation_chapter_documents WHERE import_run_id = ?",
            [IMPORT_RUN_ID],
        ),
        "scheme_chapter_count": (
            "SELECT COUNT(*) AS count FROM scheme_chapters WHERE scheme_id = ?",
            [SCHEME_ID],
        ),
        "normalized_scripture_unit_count": (
            "SELECT COUNT(*) AS count FROM scripture_units WHERE scheme_id = ?",
            [SCHEME_ID],
        ),
        "normalized_translation_text_count": (
            "SELECT COUNT(*) AS count FROM translation_texts WHERE edition_id = ?",
            [EDITION_ID],
        ),
    }
    counts: dict[str, int] = {}
    for key, (sql, params) in queries.items():
        rows = client.rows(sql, params)
        counts[key] = int(rows[0]["count"]) if rows else -1

    require(counts["canonical_usx_file_count"] == EXPECTED_BOOKS, "D1 does not contain 66 parsed canonical USX source files.")
    require(counts["skipped_source_member_count"] == 2, "D1 source inventory does not contain the two explicitly excluded USFM members.")
    require(counts["chapter_document_count"] == EXPECTED_CHAPTERS, "D1 does not contain 1,189 chapter documents.")
    require(counts["verse_address_count"] == verse_address_count == EXPECTED_VERSES, "D1 chapter documents do not reconcile to 31,103 source-native verse addresses.")
    require(counts["scheme_chapter_count"] == EXPECTED_CHAPTERS, "D1 does not contain 1,189 source-native chapters.")
    require(counts["normalized_scripture_unit_count"] == 0, "Unexpected normalized scripture_units rows were written.")
    require(counts["normalized_translation_text_count"] == 0, "Unexpected normalized translation_texts rows were written.")

    # Read back bounded groups using one REST SQL query per group. This avoids
    # unsupported REST batch payloads and avoids thousands of one-row requests.
    parsed_files = [item for item in file_records if item["parse_status"] == "parsed"]
    for subset in _size_bounded_groups(
        parsed_files,
        lambda item: len(item["canonical_usx_content"].encode("utf-8")) + 1024,
        max_group_bytes=5_000_000,
        max_group_items=40,
    ):
        placeholders = ",".join("?" for _ in subset)
        rows = client.rows(
            "SELECT id, canonical_usx_sha256, canonical_usx_content "
            f"FROM scripture_import_files WHERE id IN ({placeholders})",
            [item["id"] for item in subset],
        )
        by_id = {row["id"]: row for row in rows}
        for item in subset:
            stored = by_id.get(item["id"])
            require(isinstance(stored, dict), "A canonical USX file is missing from D1 read-back.")
            actual = sha256(str(stored["canonical_usx_content"]).encode("utf-8"))
            require(
                actual == item["canonical_usx_sha256"] == stored["canonical_usx_sha256"],
                "Canonical USX failed D1 read-back SHA-256 verification.",
            )

    verified_chapters = 0
    for subset in _size_bounded_groups(
        chapter_docs,
        lambda item: int(item["expected_bytes"]) + 1024,
        max_group_bytes=5_000_000,
        max_group_items=40,
    ):
        placeholders = ",".join("?" for _ in subset)
        rows = client.rows(
            "SELECT id, content_sha256, content_json "
            f"FROM translation_chapter_documents WHERE id IN ({placeholders})",
            [item["id"] for item in subset],
        )
        by_id = {row["id"]: row for row in rows}
        for item in subset:
            stored = by_id.get(item["id"])
            require(isinstance(stored, dict), "A chapter document is missing from D1 read-back.")
            actual = sha256(str(stored["content_json"]).encode("utf-8"))
            require(
                actual == item["content_sha256"] == stored["content_sha256"],
                "A chapter document failed D1 read-back SHA-256 verification.",
            )
            verified_chapters += 1
    require(verified_chapters == EXPECTED_CHAPTERS, "D1 chapter document read-back count is incomplete.")

    db_size = client.database_file_size_bytes()
    require(db_size <= MAX_DATABASE_BYTES, "Production D1 database is already beyond the 400 MB safety threshold.")
    return {
        **counts,
        "verified": True,
        "canonical_usx_file_count": counts["canonical_usx_file_count"],
        "chapter_document_count": counts["chapter_document_count"],
        "verse_address_count": counts["verse_address_count"],
        "verified_chapter_document_count": verified_chapters,
        "database_size_bytes": db_size,
    }


def import_webp(args: argparse.Namespace) -> dict[str, Any]:
    require(
        args.dry_run or args.confirm_import,
        "Use --dry-run for a non-writing preflight or --confirm-import for production publication.",
    )
    token = os.environ.get("CLOUDFLARE_API_TOKEN")
    require(bool(token), "CLOUDFLARE_API_TOKEN secret is required for D1 writes.")
    require(os.environ.get("CLOUDFLARE_ACCOUNT_ID", ACCOUNT_ID) == ACCOUNT_ID, "Cloudflare account ID is not the approved account.")
    require(args.database_id == DATABASE_ID, "Only the approved production D1 database may be used.")

    source_manifest = load_json(args.audit_manifest)
    semantic = load_json(args.semantic_audit)
    index = load_json(args.source_native_index)
    rights = load_json(args.rights_register)
    registry = load_registry(args.marker_registry)
    signature = verify_signed_archive(args.archive, "engwebp", key_url="https://ebible.org/keys.asc")
    require(signature.get("archive_sha256") == ARCHIVE_SHA256, "Downloaded WEBP archive SHA-256 does not match the approved source.")
    source_record = next((item for item in source_manifest.get("sources", []) if item.get("source_id") == "engwebp"), None)
    require(isinstance(source_record, dict), "Authenticated WEBP source inventory is missing.")
    require(source_record.get("archive", {}).get("sha256") == ARCHIVE_SHA256, "Archive audit and signature verifier hashes disagree.")
    require(signature.get("signed_usfm_member_count") == EXPECTED_USFM_MEMBERS, "Publisher signature does not cover all 68 WEBP USFM members.")
    require(semantic.get("total_files") == 149 and semantic.get("passed_files") == 149 and semantic.get("review_required_files") == 0, "All 149 source members must pass semantic parsing and round-trip.")
    require(semantic.get("parser", {}).get("package") == "usfmtc" and semantic.get("parser", {}).get("version") == "0.4.10", "Pinned USFMTC 0.4.10 evidence is required.")

    work_map: dict[str, str]
    client = D1Client(
        token,
        database_id=args.database_id,
        read_only=args.dry_run,
    )
    work_map, code_order = _read_work_map(client)
    chapter_map = _chapter_rows(index)
    require(index.get("totals", {}).get("WEBP", {}).get("verse_address_count") == EXPECTED_VERSES, "Authenticated source-native index has an unexpected WEBP verse count.")

    conversion_root = args.output_root
    batch_result = run_batch(
        source_id="engwebp",
        source_audit=source_record,
        semantic_audit=semantic,
        source_root=args.source_root,
        registry_path=args.marker_registry,
        output_root=conversion_root,
        territory="IN",
    )
    require(batch_result["converted_book_count"] == EXPECTED_BOOKS, "WEBP conversion did not produce all 66 books.")
    file_records, converted_by_book = _source_member_data(
        source_record, batch_result, args.source_root, conversion_root, work_map, chapter_map
    )
    files_by_book = {x["book_code"]: x for x in file_records if x["book_code"]}
    chapter_docs, verse_address_count = build_chapter_payloads(
        converted_by_book, chapter_map, work_map, files_by_book, code_order
    )

    canonical_total = sum(len(x["canonical_usx_content"].encode("utf-8")) for x in file_records if x["canonical_usx_content"] is not None)
    docs_total = sum(x["expected_bytes"] for x in chapter_docs)
    projected_bytes = int((canonical_total + docs_total + EXPECTED_CHAPTERS * 1_000 + len(file_records) * 2_000) * 1.5) + 5_000_000
    require(projected_bytes < MAX_DATABASE_BYTES, "Projected WEBP D1 storage exceeds the 400 MB safety threshold.")
    # Conservative allowance includes all table rows and their secondary-index
    # writes, with extra room for the schema and publication-state transitions.
    estimated_writes = (
        EXPECTED_CHAPTERS * 12
        + len(file_records) * 8
        + 2_500
    )
    require(estimated_writes <= MAX_DAILY_WRITES, "Projected WEBP import exceeds the daily D1 row-write budget.")

    existing = existing_import_status(client)
    if existing and existing["run_status"] == "published":
        require(existing["edition_status"] == "available", "Published WEBP import has an inconsistent edition status.")
        readback = verify_database(client, file_records, chapter_docs, verse_address_count)
        return {
            "status": "already_published",
            "edition_id": EDITION_ID,
            "source_id": "engwebp",
            "scheme_id": SCHEME_ID,
            "books": EXPECTED_BOOKS,
            "chapters": EXPECTED_CHAPTERS,
            "verse_addresses": EXPECTED_VERSES,
            "source_members": EXPECTED_USFM_MEMBERS,
            "canonical_usx_files_in_d1": EXPECTED_BOOKS,
            "chapter_documents_in_d1": EXPECTED_CHAPTERS,
            "d1_rows_written": 0,
            "database_size_bytes": readback["database_size_bytes"],
            "readback_verified": readback["verified"],
            "scripture_wording_in_output": False,
        }

    now = int(time.time() * 1000)
    rights_record = next(x for x in rights["editions"] if x["edition_id"] == "WEBP")
    signature_metadata = {
        key: signature[key] for key in (
            "status", "archive_sha256", "signature_sha256", "official_key_url",
            "official_key_sha256", "signer_fingerprint", "signed_manifest_sha256",
            "signed_member_count", "signed_usfm_member_count",
        )
    }
    manifest = create_manifest(
        load_json(conversion_root / "preflight-manifest.json"),
        signature_metadata, rights, source_record, file_records, chapter_map,
    )
    manifest["source_archive"]["signature_verification"] = signature_metadata
    manifest["rights"]["permissions"] = rights_record["permissions"]
    manifest["owner_approval_reference"] = OWNER_APPROVAL
    manifest["publication_profile"] = PUBLICATION_PROFILE

    # Validate all rights, source, parser, marker and versification gates
    # before changing the production database. Only D1 read-back is pending.
    preflight_manifest = conversion_root / "preflight-manifest.json"
    preflight_manifest.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    preflight = run_preflight(
        manifest,
        rights,
        registry,
        base_dir=conversion_root,
        proposals_dir=ROOT / "data/versification/proposals",
    )
    require(
        preflight.get("ready_for_import") is True,
        "WEBP pre-write preflight is blocked: "
        + ",".join(x.get("code", "unknown") for x in preflight.get("findings", [])),
    )

    current_database_bytes = client.database_file_size_bytes()
    require(
        current_database_bytes + projected_bytes <= MAX_DATABASE_BYTES,
        "Current production D1 size plus the conservative WEBP import estimate exceeds the 400 MB safety threshold.",
    )

    if args.dry_run:
        return {
            "status": "dry_run_passed",
            "write_attempted": False,
            "edition_id": EDITION_ID,
            "source_id": "engwebp",
            "scheme_id": SCHEME_ID,
            "books": EXPECTED_BOOKS,
            "chapters": EXPECTED_CHAPTERS,
            "verse_addresses": verse_address_count,
            "source_members": EXPECTED_USFM_MEMBERS,
            "canonical_usx_files_prepared": EXPECTED_BOOKS,
            "chapter_documents_prepared": len(chapter_docs),
            "projected_content_bytes": projected_bytes,
            "current_database_size_bytes": current_database_bytes,
            "projected_database_size_bytes": current_database_bytes + projected_bytes,
            "estimated_d1_writes": estimated_writes,
            "preflight_status": preflight["status"],
            "blocking_findings": preflight["summary"]["blocking_finding_count"],
            "read_only_d1_enforced": client.read_only,
            "scripture_wording_in_output": False,
        }

    require(args.confirm_import is True, "Production publication requires explicit --confirm-import.")
    migration_sha = apply_migration(client)

    scheme = (
        SCHEME_ID, SCHEME_CODE, "World English Bible Updated Protestant native versification",
        "Exact source-native WEBP Protestant Edition chapter and verse labels, authenticated by the latest 25 December 2026 eBible.org archive snapshot retrieved 26 December 2026 and the USFMTC 0.4.10 structural audit.",
        "1", "eBible.org engwebp; archive SHA-256 " + ARCHIVE_SHA256,
        "verified", now, now,
    )
    client.insert_many(
        "versification_schemes",
        ["id", "code", "name", "description", "version", "source_note", "status", "created_at", "updated_at"],
        [scheme],
    )
    edition = (
        EDITION_ID, "WEBP", "World English Bible Updated — Protestant Edition",
        "WEBP", "en", "eBible.org", "Updated Protestant Edition", 2026,
        SCHEME_ID, "public_domain_verified",
        "Unchanged public-domain source; worldwide display, cache and redistribution permitted by eBible.org. Source archive signature verified.",
        "https://ebible.org/engwebp/", "draft", now, now,
    )
    client.insert_many(
        "translation_editions",
        ["id", "code", "name", "abbreviation", "language_tag", "publisher", "edition_label",
         "publication_year", "versification_scheme_id", "rights_status", "rights_notes", "source_url",
         "status", "created_at", "updated_at"],
        [edition],
    )

    run_manifest_json = json.dumps(manifest, ensure_ascii=False, separators=(",", ":"))
    source_url = "https://ebible.org/Scriptures/engwebp_usfm.zip"
    run_row = build_scripture_import_run_row(
        source_url,
        int(source_record["archive"]["size_bytes"]),
        now,
        manifest["parser"]["compatibility_profile"],
        run_manifest_json,
    )
    require(
        len(run_row) == len(SCRIPTURE_IMPORT_RUN_COLUMNS),
        "Import-run row does not match migration 0007's column count.",
    )
    client.insert_many(
        "scripture_import_runs",
        SCRIPTURE_IMPORT_RUN_COLUMNS,
        [run_row],
    )

    file_columns = [
        "id", "import_run_id", "member_name", "member_sha256", "member_size_bytes",
        "book_code", "work_id", "parse_status", "declared_usfm_version",
        "parser_compatibility_profile", "canonical_usx_object_key", "canonical_usx_sha256",
        "chapter_count", "verse_marker_count", "warning_count", "error_count",
        "created_at", "updated_at", "canonical_usx_content",
    ]
    file_rows = []
    for item in file_records:
        file_rows.append((
            item["id"], IMPORT_RUN_ID, item["member_name"], item["member_sha256"], item["member_size_bytes"],
            item["book_code"], item["work_id"], item["parse_status"], item["declared_usfm_version"],
            item["parser_compatibility_profile"], item["canonical_usx_object_key"],
            item["canonical_usx_sha256"], item["chapter_count"], item["verse_marker_count"],
            item["warning_count"], item["error_count"], now, now, item["canonical_usx_content"],
        ))
    _batched_insert(client, "scripture_import_files", file_columns, file_rows, size=1)
    client.query(
        "UPDATE scripture_import_runs SET status = 'inventoried', updated_at = ? WHERE id = ? AND status = 'acquired'",
        [now, IMPORT_RUN_ID],
    )

    chapter_rows = []
    for code in code_order:
        book_chapters = [item for key, item in chapter_map.items() if key.startswith(code + ":")]
        for chapter in book_chapters:
            order = chapter["chapter_order"]
            chapter_rows.append((
                f"webp-native-chapter-{code.lower()}-{order:03d}",
                SCHEME_ID, work_map[code], str(order), order,
            ))
    require(len(chapter_rows) == EXPECTED_CHAPTERS, "Chapter identity row count is incorrect.")
    _batched_insert(
        client, "scheme_chapters",
        ["id", "scheme_id", "work_id", "chapter_label", "chapter_order"],
        chapter_rows, size=20,
    )

    doc_rows = [(
        item["id"], item["import_run_id"], item["edition_id"], item["versification_scheme_id"],
        item["work_id"], item["chapter_id"], item["source_file_id"], item["source_member"],
        item["source_member_sha256"], item["chapter_label"], item["chapter_order"],
        item["verse_count"], item["content_sha256"], item["content_json"],
        item["search_text"], item["created_at"], item["updated_at"],
    ) for item in chapter_docs]
    _batched_insert(
        client, "translation_chapter_documents",
        ["id", "import_run_id", "edition_id", "versification_scheme_id", "work_id", "chapter_id",
         "source_file_id", "source_member", "source_member_sha256", "chapter_label", "chapter_order",
         "verse_count", "content_sha256", "content_json", "search_text", "created_at", "updated_at"],
        doc_rows, size=5,
    )

    # Verify every canonical source file and chapter document by SHA-256.
    readback = verify_database(client, file_records, chapter_docs, verse_address_count)
    manifest["storage"] = {
        "mode": "d1_public_domain",
        "private_bucket": False,
        "d1_database_id": DATABASE_ID,
        "archive_object_status": "signature_verified_external",
        "canonical_usx_objects_status": "verified_in_d1",
        "unchanged_source_text": True,
    }
    preflight_manifest.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    preflight = run_preflight(
        manifest,
        rights,
        registry,
        base_dir=conversion_root,
        proposals_dir=ROOT / "data/versification/proposals",
    )
    require(
        preflight.get("ready_for_import") is True,
        "WEBP post-write preflight is blocked: "
        + ",".join(x.get("code", "unknown") for x in preflight.get("findings", [])),
    )
    require(len(file_records) == EXPECTED_USFM_MEMBERS, "Import manifest file count is not 68.")
    require(len(chapter_docs) == EXPECTED_CHAPTERS and verse_address_count == EXPECTED_VERSES, "Import record count does not match the published source audit.")

    validation_evidence = [
        (
            "webp-validation-source-signature",
            "SOURCE_SIGNATURE_AND_MEMBER_MANIFEST",
            {
                "status": signature_metadata["status"],
                "signer_fingerprint": signature_metadata["signer_fingerprint"],
                "signed_usfm_member_count": signature_metadata["signed_usfm_member_count"],
                "scripture_wording_included": False,
            },
        ),
        (
            "webp-validation-preflight",
            "PUBLICATION_PREFLIGHT",
            {
                "status": preflight["status"],
                "blocking_finding_count": preflight["summary"]["blocking_finding_count"],
                "warning_count": preflight["summary"]["warning_count"],
            },
        ),
        (
            "webp-validation-d1-canonical-usx",
            "D1_CANONICAL_USX_READBACK",
            {"file_count": readback["canonical_usx_file_count"], "verified": True},
        ),
        (
            "webp-validation-d1-chapter-documents",
            "D1_CHAPTER_DOCUMENT_READBACK",
            {
                "chapter_count": readback["chapter_document_count"],
                "verse_address_count": readback["verse_address_count"],
                "verified_chapter_count": readback["verified_chapter_document_count"],
            },
        ),
    ]
    client.insert_many(
        "scripture_import_validation_results",
        [
            "id", "import_run_id", "source_file_id", "rule_code", "severity", "result",
            "work_id", "source_chapter_label", "source_unit_label", "detail_json", "created_at",
        ],
        [
            (
                evidence_id, IMPORT_RUN_ID, None, rule_code, "info", "passed",
                None, None, None, json.dumps(details, separators=(",", ":")), now,
            )
            for evidence_id, rule_code, details in validation_evidence
        ],
    )

    validation = {
        "preflight": {
            "status": preflight["status"],
            "ready_for_import": preflight["ready_for_import"],
            "blocking_finding_count": preflight["summary"]["blocking_finding_count"],
            "warning_count": preflight["summary"]["warning_count"],
        },
        "readback": {
            "verified": True,
            "canonical_usx_file_count": readback["canonical_usx_file_count"],
            "chapter_document_count": readback["chapter_document_count"],
            "verse_address_count": readback["verse_address_count"],
            "scheme_chapter_count": readback["scheme_chapter_count"],
            "database_size_bytes": readback["database_size_bytes"],
        },
        "migration_0008_sha256": migration_sha,
        "d1_rows_written": client.rows_written,
    }
    require(client.rows_written <= MAX_DAILY_WRITES, "Actual D1 row writes exceed the daily import safety budget.")
    client.query(
        "UPDATE scripture_import_runs SET status = 'parsed', updated_at = ? WHERE id = ? AND status = 'inventoried'",
        [now, IMPORT_RUN_ID],
    )
    client.query(
        "UPDATE scripture_import_runs SET status = 'validated', validation_summary_json = ?, updated_at = ? WHERE id = ? AND status = 'parsed'",
        [json.dumps(validation, separators=(",", ":")), int(time.time() * 1000), IMPORT_RUN_ID],
    )
    client.query(
        "UPDATE scripture_import_runs SET status = 'reviewed', approved_by = ?, approval_reference = ?, approved_at = ?, updated_at = ? WHERE id = ? AND status = 'validated'",
        ["leenusdarnal", OWNER_APPROVAL, int(time.time() * 1000), int(time.time() * 1000), IMPORT_RUN_ID],
    )
    client.query(
        "UPDATE scripture_import_runs SET status = 'published', published_at = ?, updated_at = ? WHERE id = ? AND status = 'reviewed'",
        [int(time.time() * 1000), int(time.time() * 1000), IMPORT_RUN_ID],
    )
    client.query(
        "UPDATE translation_editions SET status = 'available', updated_at = ? WHERE id = ? AND status = 'draft'",
        [int(time.time() * 1000), EDITION_ID],
    )

    final = client.rows(
        "SELECT r.status AS run_status, e.status AS edition_status "
        "FROM scripture_import_runs r JOIN translation_editions e ON e.id = r.edition_id "
        "WHERE r.id = ?",
        [IMPORT_RUN_ID],
    )
    require(bool(final) and final[0]["run_status"] == "published" and final[0]["edition_status"] == "available", "Publication state read-back failed.")
    return {
        "status": "published",
        "edition_id": EDITION_ID,
        "source_id": "engwebp",
        "scheme_id": SCHEME_ID,
        "books": EXPECTED_BOOKS,
        "chapters": EXPECTED_CHAPTERS,
        "verse_addresses": EXPECTED_VERSES,
        "source_members": EXPECTED_USFM_MEMBERS,
        "canonical_usx_files_in_d1": EXPECTED_BOOKS,
        "chapter_documents_in_d1": EXPECTED_CHAPTERS,
        "d1_rows_written": client.rows_written,
        "d1_queries_executed": client.query_count,
        "database_size_bytes": readback["database_size_bytes"],
        "preflight_status": preflight["status"],
        "readback_verified": readback["verified"],
        "scripture_wording_in_output": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Verify the complete source conversion and production preflight without any D1 writes.")
    parser.add_argument("--confirm-import", action="store_true", help="Required explicit confirmation for production WEBP import.")
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--audit-manifest", type=Path, required=True)
    parser.add_argument("--semantic-audit", type=Path, required=True)
    parser.add_argument("--source-native-index", type=Path, required=True)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--rights-register", type=Path, default=ROOT / "data/rights/translation-rights-register.json")
    parser.add_argument("--marker-registry", type=Path, default=ROOT / "data/usfm/marker-registry.json")
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--database-id", default=DATABASE_ID)
    args = parser.parse_args()
    try:
        result = import_webp(args)
        print(json.dumps(result, indent=2))
        return 0
    except (ImportErrorSafe, OSError, ValueError, KeyError, TypeError) as exc:
        # Never echo payloads, source wording, SQL parameters or converter exceptions.
        print(json.dumps({"status": "blocked", "error_type": type(exc).__name__, "message": str(exc)[:500]}, indent=2), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
