#!/usr/bin/env python3
"""Validate the metadata-only Protestant 66-book chapter identity proposal."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PATH = ROOT / "data" / "versification" / "protestant-66-chapter-index.json"
EXPECTED_BOOKS = 66
EXPECTED_CHAPTERS = 1189
EXPECTED_OLD_BOOKS = 39
EXPECTED_NEW_BOOKS = 27
EXPECTED_OLD_CHAPTERS = 929
EXPECTED_NEW_CHAPTERS = 260


def validate(path: Path = DEFAULT_PATH) -> list[str]:
    errors: list[str] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"cannot read valid JSON: {exc}"]

    if data.get("schema_version") != 1:
        errors.append("schema_version must be 1")
    scheme = data.get("scheme", {})
    if scheme.get("status") != "proposed_not_verified":
        errors.append("scheme must remain proposed_not_verified until editorial review")
    if scheme.get("canon_code") != "protestant-66":
        errors.append("scheme canon_code must be protestant-66")
    provenance = data.get("provenance", {})
    if provenance.get("type") != "chapter-count-metadata-only":
        errors.append("provenance type must explicitly identify metadata-only data")
    if not provenance.get("primary_source") or not provenance.get("primary_source_commit_or_snapshot"):
        errors.append("primary source and snapshot are required")

    books = data.get("books")
    chapters = data.get("chapters")
    if not isinstance(books, list) or not isinstance(chapters, list):
        return errors + ["books and chapters must be arrays"]

    if len(books) != EXPECTED_BOOKS:
        errors.append(f"expected {EXPECTED_BOOKS} books, found {len(books)}")
    if len(chapters) != EXPECTED_CHAPTERS:
        errors.append(f"expected {EXPECTED_CHAPTERS} chapters, found {len(chapters)}")

    seen_codes: set[str] = set()
    seen_ids: set[str] = set()
    seen_book_chapters: set[tuple[str, int]] = set()
    old_books = new_books = old_chapters = new_chapters = 0
    chapter_counts: dict[str, int] = {}
    books_by_code: dict[str, dict[str, object]] = {}

    for position, book in enumerate(books, start=1):
        code = book.get("usfm_code")
        name = book.get("name")
        testament = book.get("testament")
        count = book.get("chapter_count")
        if book.get("position") != position:
            errors.append(f"book position mismatch at index {position}")
        if not isinstance(code, str) or not code or code in seen_codes:
            errors.append(f"invalid or duplicate USFM code at book position {position}")
            continue
        seen_codes.add(code)
        if not isinstance(name, str) or not name.strip():
            errors.append(f"{code}: missing display name")
        if testament not in ("old", "new"):
            errors.append(f"{code}: invalid testament")
        if not isinstance(count, int) or isinstance(count, bool) or count < 1:
            errors.append(f"{code}: chapter_count must be a positive integer")
            continue
        chapter_counts[code] = count
        books_by_code[code] = book
        if testament == "old":
            old_books += 1
            old_chapters += count
        elif testament == "new":
            new_books += 1
            new_chapters += count

    expected_chapter_order: list[tuple[str, int]] = []
    for book in books:
        code = book.get('usfm_code')
        count = book.get('chapter_count')
        if isinstance(code, str) and isinstance(count, int) and not isinstance(count, bool):
            expected_chapter_order.extend((code, order) for order in range(1, count + 1))

    actual_chapter_order: list[tuple[str, int]] = []
    for chapter in chapters:
        chapter_id = chapter.get("id")
        code = chapter.get("work_usfm_code")
        order = chapter.get("chapter_order")
        label = chapter.get("chapter_label")
        if not isinstance(chapter_id, str) or not chapter_id or chapter_id in seen_ids:
            errors.append(f"invalid or duplicate chapter id: {chapter_id!r}")
            continue
        seen_ids.add(chapter_id)
        expected = f"chapter-protestant-66-{str(code).lower()}-{str(order).zfill(3)}"
        if chapter_id != expected:
            errors.append(f"{chapter_id}: ID does not match deterministic identity {expected}")
        if code not in chapter_counts:
            errors.append(f"{chapter_id}: unknown book code {code!r}")
            continue
        if not isinstance(order, int) or isinstance(order, bool) or order < 1:
            errors.append(f"{chapter_id}: invalid chapter order")
            continue
        if label != str(order):
            errors.append(f"{chapter_id}: chapter label must match numeric order")
        book = books_by_code[code]
        if chapter.get("book_name") != book.get("name") or chapter.get("testament") != book.get("testament"):
            errors.append(f"{chapter_id}: chapter book metadata does not match its canonical book")
        actual_chapter_order.append((code, order))
        key = (code, order)
        if key in seen_book_chapters:
            errors.append(f"{chapter_id}: duplicate book/chapter pair")
        seen_book_chapters.add(key)

    if actual_chapter_order != expected_chapter_order:
        errors.append('chapter rows must follow canonical book order and ascending chapter order')

    for code, count in chapter_counts.items():
        actual = {order for book_code, order in seen_book_chapters if book_code == code}
        expected = set(range(1, count + 1))
        if actual != expected:
            errors.append(f"{code}: expected continuous chapter sequence 1..{count}")

    if old_books != EXPECTED_OLD_BOOKS or new_books != EXPECTED_NEW_BOOKS:
        errors.append("testament book totals do not match 39 OT / 27 NT")
    if old_chapters != EXPECTED_OLD_CHAPTERS or new_chapters != EXPECTED_NEW_CHAPTERS:
        errors.append("testament chapter totals do not match 929 OT / 260 NT")
    if old_chapters + new_chapters != EXPECTED_CHAPTERS:
        errors.append("total chapter count does not equal 1,189")
    return errors


if __name__ == "__main__":
    problems = validate(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PATH)
    if problems:
        for problem in problems:
            print(f"ERROR: {problem}", file=sys.stderr)
        raise SystemExit(1)
    print("Valid metadata-only index: 66 books, 1,189 chapters; scheme remains unverified.")
