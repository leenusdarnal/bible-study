#!/usr/bin/env python3
"""Build a metadata-only, source-native 66-book chapter/verse-count index."""
from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
SOURCE_IDS = ("engwebp", "eng-kjv")


class VersificationIndexError(ValueError):
    """Raised when the source audit cannot support an exact metadata index."""


def _require_int(value: Any, label: str, *, minimum: int = 0) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < minimum:
        raise VersificationIndexError(f"{label} must be an integer >= {minimum}")
    return value


def _require_object(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise VersificationIndexError(f"{label} must be an object")
    return value


def _source_records(manifest: dict[str, Any]) -> dict[str, dict[str, Any]]:
    records = manifest.get("sources")
    if not isinstance(records, list):
        raise VersificationIndexError("audit manifest sources must be an array")
    by_id: dict[str, dict[str, Any]] = {}
    for record in records:
        if not isinstance(record, dict):
            raise VersificationIndexError("each source record must be an object")
        source_id = record.get("source_id")
        if source_id not in SOURCE_IDS or source_id in by_id:
            raise VersificationIndexError("audit manifest has an unknown or duplicate source ID")
        by_id[source_id] = record
    if set(by_id) != set(SOURCE_IDS):
        raise VersificationIndexError("both WEBP and KJV source records are required")
    return by_id


def _validate_parser_evidence(
    source_records: dict[str, dict[str, Any]], semantic_audit: dict[str, Any]
) -> dict[str, dict[str, Any]]:
    if semantic_audit.get("schema_version") != 2:
        raise VersificationIndexError("semantic audit schema_version must be 2")
    parser = semantic_audit.get("parser")
    if not isinstance(parser, dict) or parser.get("package") != "usfmtc" or parser.get("version") != "0.4.10":
        raise VersificationIndexError("semantic audit must use pinned USFMTC 0.4.10")
    expected_total = sum(
        _require_int(
            _require_object(source.get("archive"), f"{source_id}.archive").get("usfm_member_count"),
            f"{source_id}.archive.usfm_member_count",
            minimum=1,
        )
        for source_id, source in source_records.items()
    )
    if _require_int(semantic_audit.get("total_files"), "semantic_audit.total_files", minimum=1) != expected_total:
        raise VersificationIndexError("semantic audit file total does not match both source archives")
    if semantic_audit.get("passed_files") != expected_total or semantic_audit.get("review_required_files") != 0:
        raise VersificationIndexError("every source member must pass semantic round-trip validation")

    summaries = semantic_audit.get("summary_by_source")
    files = semantic_audit.get("files")
    if not isinstance(summaries, dict) or not isinstance(files, list):
        raise VersificationIndexError("semantic audit summaries and files are required")

    semantic_files: dict[tuple[str, str], dict[str, Any]] = {}
    for item in files:
        if not isinstance(item, dict):
            raise VersificationIndexError("semantic audit file entries must be objects")
        source_id, name = item.get("source_id"), item.get("member_name")
        if source_id not in SOURCE_IDS or not isinstance(name, str) or not name:
            raise VersificationIndexError("semantic audit file identity is invalid")
        key = (source_id, name)
        if key in semantic_files:
            raise VersificationIndexError(f"duplicate semantic audit file: {source_id}/{name}")
        if item.get("status") != "passed":
            raise VersificationIndexError(f"source member did not pass semantic audit: {source_id}/{name}")
        semantic_files[key] = item

    for source_id, source in source_records.items():
        if source.get("status") != "core_66_present":
            raise VersificationIndexError(f"{source_id} does not contain all 66 core books")
        archive = _require_object(source.get("archive"), f"{source_id}.archive")
        archive_hash = archive.get("sha256")
        if not isinstance(archive_hash, str) or not SHA256_RE.fullmatch(archive_hash):
            raise VersificationIndexError(f"{source_id} archive SHA-256 is invalid")
        if archive.get("zip_crc_test") != "passed":
            raise VersificationIndexError(f"{source_id} archive ZIP CRC test did not pass")

        summary = _require_object(summaries.get(source_id), f"{source_id} semantic summary")
        member_count = _require_int(summary.get("member_count"), f"{source_id}.member_count", minimum=1)
        if member_count != archive.get("usfm_member_count"):
            raise VersificationIndexError(f"{source_id} semantic member total does not match source archive")
        if summary.get("passed_count") != member_count or summary.get("review_required_count") != 0:
            raise VersificationIndexError(f"{source_id} has source members requiring semantic review")

        inventory = source.get("member_inventory")
        archive_member_count = _require_int(
            archive.get("member_count"), f"{source_id}.archive.member_count", minimum=1
        )
        if not isinstance(inventory, list) or len(inventory) != archive_member_count:
            raise VersificationIndexError(f"{source_id} complete archive inventory does not reconcile")

        inventory_names: set[str] = set()
        usfm_inventory: list[dict[str, Any]] = []
        for member in inventory:
            if not isinstance(member, dict):
                raise VersificationIndexError(f"{source_id} member inventory entry is invalid")
            name = member.get("name")
            if not isinstance(name, str) or not name or name in inventory_names:
                raise VersificationIndexError(f"{source_id} member identity is invalid")
            inventory_names.add(name)
            if name.lower().endswith(".usfm"):
                digest = member.get("sha256_uncompressed")
                if not isinstance(digest, str) or not SHA256_RE.fullmatch(digest):
                    raise VersificationIndexError(f"{source_id}/{name} USFM member hash is invalid")
                usfm_inventory.append(member)

        if len(usfm_inventory) != member_count:
            raise VersificationIndexError(f"{source_id} USFM member inventory does not reconcile")

        for member in usfm_inventory:
            name = member["name"]
            digest = member["sha256_uncompressed"]
            parsed = semantic_files.get((source_id, name))
            if parsed is None or parsed.get("source_sha256") != digest:
                raise VersificationIndexError(f"{source_id}/{name} semantic hash does not match audited archive member")

        if sum(1 for key in semantic_files if key[0] == source_id) != member_count:
            raise VersificationIndexError(f"{source_id} semantic member count does not match archive inventory")

    return summaries


def _normalise_core_books(chapter_index: dict[str, Any]) -> list[dict[str, Any]]:
    books = chapter_index.get("books")
    totals = _require_object(chapter_index.get("expected_totals"), "chapter_index.expected_totals")
    expected_books = _require_int(totals.get("books"), "chapter_index.expected_totals.books", minimum=1)
    expected_chapters = _require_int(totals.get("chapters"), "chapter_index.expected_totals.chapters", minimum=1)
    if not isinstance(books, list) or len(books) != expected_books:
        raise VersificationIndexError("chapter index book list does not match its expected total")

    seen: set[str] = set()
    result: list[dict[str, Any]] = []
    chapter_sum = 0
    for position, item in enumerate(books, start=1):
        if not isinstance(item, dict):
            raise VersificationIndexError("chapter index book entries must be objects")
        code = item.get("usfm_code")
        if not isinstance(code, str) or not re.fullmatch(r"[A-Z0-9]{3}", code) or code in seen:
            raise VersificationIndexError("chapter index has an invalid or duplicate USFM book code")
        if item.get("position") != position:
            raise VersificationIndexError("chapter index books must be in canonical position order")
        count = _require_int(item.get("chapter_count"), f"{code}.chapter_count", minimum=1)
        seen.add(code)
        chapter_sum += count
        result.append({"book_id": code, "chapter_count": count})
    if chapter_sum != expected_chapters:
        raise VersificationIndexError("chapter index chapter total does not reconcile")
    return result


def _parse_source_addresses(
    source: dict[str, Any], source_id: str, core_books: list[dict[str, Any]]
) -> tuple[dict[str, dict[int, list[int]]], set[tuple[str, int, int]]]:
    rows = source.get("verse_address_inventory")
    if not isinstance(rows, list):
        raise VersificationIndexError(f"{source_id} verse address inventory is missing")
    core_codes = {item["book_id"] for item in core_books}
    grouped: dict[str, dict[int, list[int]]] = defaultdict(lambda: defaultdict(list))
    address_set: set[tuple[str, str, str]] = set()

    for row in rows:
        if not isinstance(row, dict):
            raise VersificationIndexError(f"{source_id} verse address entry must be an object")
        code = row.get("book_id")
        if code not in core_codes:
            continue
        chapter_raw, verse_raw = row.get("chapter_label"), row.get("verse_label")
        if not isinstance(chapter_raw, str) or not chapter_raw.isdigit():
            raise VersificationIndexError(f"{source_id}/{code} has a non-numeric chapter label")
        if not isinstance(verse_raw, str) or not verse_raw.isdigit():
            raise VersificationIndexError(f"{source_id}/{code} has a non-numeric verse label")
        chapter, verse = int(chapter_raw), int(verse_raw)
        if chapter < 1 or verse < 1:
            raise VersificationIndexError(f"{source_id}/{code} has a chapter or verse label below 1")
        address = (code, chapter_raw, verse_raw)
        if address in address_set:
            raise VersificationIndexError(f"{source_id} contains duplicate source address {code} {chapter}:{verse}")
        address_set.add(address)
        grouped[code][chapter].append(verse)

    books_by_code = {item["book_id"]: item for item in core_books}
    if set(grouped) != core_codes:
        missing = sorted(core_codes - set(grouped))
        raise VersificationIndexError(f"{source_id} is missing core book addresses: {', '.join(missing)}")

    for code, book in books_by_code.items():
        expected_chapters = book["chapter_count"]
        actual_chapters = set(grouped[code])
        wanted_chapters = set(range(1, expected_chapters + 1))
        if actual_chapters != wanted_chapters:
            raise VersificationIndexError(f"{source_id}/{code} chapter labels do not match the 66-book chapter index")
        for chapter, labels in grouped[code].items():
            unique = sorted(labels)
            if unique != list(range(1, len(unique) + 1)):
                raise VersificationIndexError(
                    f"{source_id}/{code}/{chapter} verse labels are not contiguous from 1"
                )

    return grouped, address_set


def build_source_native_index(
    audit_manifest: Any,
    semantic_audit: Any,
    chapter_index: Any,
    *,
    audit_run_id: str | int | None = None,
) -> dict[str, Any]:
    """Build and cross-check a text-free native verse-count index."""
    manifest = _require_object(audit_manifest, "audit_manifest")
    semantic = _require_object(semantic_audit, "semantic_audit")
    chapter_data = _require_object(chapter_index, "chapter_index")
    core_books = _normalise_core_books(chapter_data)
    source_records = _source_records(manifest)
    _validate_parser_evidence(source_records, semantic)

    editions: dict[str, Any] = {}
    address_sets: dict[str, set[tuple[str, str, str]]] = {}
    totals: dict[str, dict[str, int]] = {}
    for source_id in SOURCE_IDS:
        source = source_records[source_id]
        grouped, addresses = _parse_source_addresses(source, source_id, core_books)
        archive = source["archive"]
        label = "WEBP" if source_id == "engwebp" else "KJV"
        book_rows = []
        for book in core_books:
            code = book["book_id"]
            chapters = grouped[code]
            chapter_rows = [
                {"chapter_label": str(chapter), "verse_count": len(chapters[chapter])}
                for chapter in range(1, book["chapter_count"] + 1)
            ]
            book_rows.append({
                "book_id": code,
                "chapter_count": book["chapter_count"],
                "chapters": chapter_rows,
            })
        chapter_total = sum(book["chapter_count"] for book in core_books)
        editions[label] = {
            "source_id": source_id,
            "source_archive_sha256": archive["sha256"],
            "source_archive_retrieved_at_utc": source.get("retrieved_at_utc"),
            "core_book_count": len(core_books),
            "chapter_count": chapter_total,
            "verse_address_count": len(addresses),
            "books": book_rows,
        }
        address_sets[label] = addresses
        totals[label] = {
            "book_count": len(core_books),
            "chapter_count": chapter_total,
            "verse_address_count": len(addresses),
        }

    webp_only = sorted(address_sets["WEBP"] - address_sets["KJV"])
    kjv_only = sorted(address_sets["KJV"] - address_sets["WEBP"])
    common = address_sets["WEBP"] & address_sets["KJV"]
    comparison = manifest.get("primary_versification_address_comparison")
    if not isinstance(comparison, dict):
        raise VersificationIndexError("primary versification address comparison is missing")

    def as_records(items: list[tuple[str, str, str]]) -> list[dict[str, Any]]:
        return [
            {"book_id": code, "chapter_label": chapter, "verse_label": verse}
            for code, chapter, verse in items
        ]

    if comparison.get("scope") != "66 Protestant-canon book IDs only; compares primary c/v labels, not verse wording or semantic equivalence":
        raise VersificationIndexError("address comparison scope is not the expected 66-book scope")
    expected = {
        "webp_distinct_addresses": len(address_sets["WEBP"]),
        "kjv_distinct_addresses": len(address_sets["KJV"]),
        "common_addresses": len(common),
        "webp_only_count": len(webp_only),
        "kjv_only_count": len(kjv_only),
        "webp_only": as_records(webp_only),
        "kjv_only": as_records(kjv_only),
    }
    for key, value in expected.items():
        if comparison.get(key) != value:
            raise VersificationIndexError(f"manifest address comparison mismatch: {key}")

    source_snapshot = {
        "audit_generated_at_utc": manifest.get("generated_at_utc"),
        "audit_run_id": str(audit_run_id) if audit_run_id is not None else None,
        "parser": semantic["parser"],
        "semantic_audit": {
            "total_files": semantic["total_files"],
            "passed_files": semantic["passed_files"],
            "review_required_files": semantic["review_required_files"],
        },
        "chapter_index_reference": {
            "scheme": chapter_data.get("scheme"),
            "expected_book_count": chapter_data["expected_totals"]["books"],
            "expected_chapter_count": chapter_data["expected_totals"]["chapters"],
        },
    }
    return {
        "schema_version": 1,
        "index_id": "source-native-verse-count-index",
        "description": (
            "Metadata-only source-native chapter and verse counts for WEBP and KJV. "
            "Verse labels are contiguous integers starting at 1 in every indexed chapter. "
            "No Scripture wording or cross-edition semantic mapping is included."
        ),
        "source_snapshot": source_snapshot,
        "editions": editions,
        "address_comparison": {
            "scope": "66 Protestant-canon book IDs only; primary source labels, not wording or semantic equivalence",
            "common_address_count": len(common),
            "webp_only": as_records(webp_only),
            "kjv_only": as_records(kjv_only),
        },
        "totals": totals,
        "import_authorized": False,
        "scripture_wording_included": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit-manifest", type=Path, required=True)
    parser.add_argument("--semantic-audit", type=Path, required=True)
    parser.add_argument("--chapter-index", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--audit-run-id", default=None)
    args = parser.parse_args()

    try:
        manifest = json.loads(args.audit_manifest.read_text(encoding="utf-8"))
        semantic = json.loads(args.semantic_audit.read_text(encoding="utf-8"))
        chapter_index = json.loads(args.chapter_index.read_text(encoding="utf-8"))
        report = build_source_native_index(
            manifest, semantic, chapter_index, audit_run_id=args.audit_run_id
        )
    except (OSError, json.JSONDecodeError, VersificationIndexError) as exc:
        print(json.dumps({"valid": False, "error": str(exc)}, indent=2))
        return 1

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "valid": True,
        "audit_run_id": report["source_snapshot"]["audit_run_id"],
        "totals": report["totals"],
        "webp_only_count": len(report["address_comparison"]["webp_only"]),
        "kjv_only_count": len(report["address_comparison"]["kjv_only"]),
        "import_authorized": report["import_authorized"],
        "scripture_wording_included": report["scripture_wording_included"],
        "output": str(args.output),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
