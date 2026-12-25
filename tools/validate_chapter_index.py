#!/usr/bin/env python3
"""Validate the metadata-only Protestant 66-book chapter identity proposal."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PATH = ROOT / "data" / "versification" / "protestant-66-chapter-index.json"
EXPECTED_CODES = [
    "GEN", "EXO", "LEV", "NUM", "DEU", "JOS", "JDG", "RUT", "1SA", "2SA",
    "1KI", "2KI", "1CH", "2CH", "EZR", "NEH", "EST", "JOB", "PSA", "PRO",
    "ECC", "SNG", "ISA", "JER", "LAM", "EZK", "DAN", "HOS", "JOL", "AMO",
    "OBA", "JON", "MIC", "NAM", "HAB", "ZEP", "HAG", "ZEC", "MAL", "MAT",
    "MRK", "LUK", "JHN", "ACT", "ROM", "1CO", "2CO", "GAL", "EPH", "PHP",
    "COL", "1TH", "2TH", "1TI", "2TI", "TIT", "PHM", "HEB", "JAS", "1PE",
    "2PE", "1JN", "2JN", "3JN", "JUD", "REV",
]
EXPECTED_CHAPTERS = 1189


def chapter_id(usfm_code: str, chapter_order: int) -> str:
    """Return the stable ID for a chapter in this proposed scheme."""
    return f"chapter-protestant-66-{usfm_code.lower()}-{chapter_order:03d}"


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
    if not isinstance(books, list):
        return errors + ["books must be an array"]
    if len(books) != len(EXPECTED_CODES):
        errors.append(f"expected {len(EXPECTED_CODES)} books, found {len(books)}")

    seen_codes: set[str] = set()
    old_books = new_books = old_chapters = new_chapters = total_chapters = 0
    generated_ids: set[str] = set()
    for position, book in enumerate(books, start=1):
        if not isinstance(book, dict):
            errors.append(f"book at position {position} must be an object")
            continue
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
        if position <= 66 and code != EXPECTED_CODES[position - 1]:
            errors.append(f"book {position} must use USFM code {EXPECTED_CODES[position - 1]}")
        if not isinstance(name, str) or not name.strip():
            errors.append(f"{code}: missing display name")
        expected_testament = "old" if position <= 39 else "new"
        if testament != expected_testament:
            errors.append(f"{code}: expected {expected_testament} testament")
        if not isinstance(count, int) or isinstance(count, bool) or count < 1:
            errors.append(f"{code}: chapter_count must be a positive integer")
            continue
        total_chapters += count
        if testament == "old":
            old_books += 1
            old_chapters += count
        elif testament == "new":
            new_books += 1
            new_chapters += count
        for order in range(1, count + 1):
            identity = chapter_id(code, order)
            if identity in generated_ids:
                errors.append(f"duplicate generated chapter identity: {identity}")
            generated_ids.add(identity)

    if old_books != 39 or new_books != 27:
        errors.append("testament book totals do not match 39 OT / 27 NT")
    if old_chapters != 929 or new_chapters != 260:
        errors.append("testament chapter totals do not match 929 OT / 260 NT")
    if total_chapters != EXPECTED_CHAPTERS or len(generated_ids) != EXPECTED_CHAPTERS:
        errors.append("total generated chapter identities do not equal 1,189")

    expected_totals = data.get("expected_totals", {})
    if expected_totals.get("books") != 66 or expected_totals.get("chapters") != EXPECTED_CHAPTERS:
        errors.append("declared expected totals do not match the validated index")
    if expected_totals.get("old_testament_chapters") != 929 or expected_totals.get("new_testament_chapters") != 260:
        errors.append("declared testament chapter totals do not match the validated index")
    return errors


if __name__ == "__main__":
    problems = validate(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PATH)
    if problems:
        for problem in problems:
            print(f"ERROR: {problem}", file=sys.stderr)
        raise SystemExit(1)
    print("Valid metadata-only index: 66 books, 1,189 deterministic chapter IDs; scheme remains unverified.")
