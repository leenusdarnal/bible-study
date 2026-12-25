#!/usr/bin/env python3
"""Verify Romans moved-passage source structure without exporting wording."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
from typing import Any

try:
    from tools.usfm_to_structured_content import USXConverter, load_registry, parse_input
    from tools.validate_versification_proposals import validate_proposal
except ModuleNotFoundError:
    # When invoked as `python tools/validate_romans_source_mapping.py`, the
    # script directory rather than the repository root is first on sys.path.
    from usfm_to_structured_content import USXConverter, load_registry, parse_input
    from validate_versification_proposals import validate_proposal


class RomansSourceAuditError(RuntimeError):
    pass


EXPECTED_WEBP_REFERENCES = ("ROM.14.24", "ROM.14.25", "ROM.14.26")
EXPECTED_KJV_REFERENCES = ("ROM.16.25", "ROM.16.26", "ROM.16.27")
WEBP_FOOTNOTE_ANCHOR = "ROM.16.25"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def projection_index(rows: Any) -> tuple[dict[str, dict[str, Any]], list[str]]:
    errors: list[str] = []
    index: dict[str, dict[str, Any]] = {}
    if not isinstance(rows, list):
        return {}, ["verse_projections must be an array"]
    for position, row in enumerate(rows):
        if not isinstance(row, dict):
            errors.append(f"verse_projections[{position}] must be an object")
            continue
        book = row.get("source_book_id")
        chapter = row.get("chapter_label")
        verse = row.get("verse_label")
        if not all(isinstance(value, str) and value for value in (book, chapter, verse)):
            errors.append(f"verse_projections[{position}] has an invalid source reference")
            continue
        reference = f"{book.upper()}.{chapter}.{verse}"
        if reference in index:
            errors.append(f"duplicate projected source reference: {reference}")
            continue
        state = row.get("content_state")
        if not isinstance(state, str) or state not in {"text", "annotation_only", "empty_marker"}:
            errors.append(f"{reference} has an unsupported content state")
            continue
        annotation_count = row.get("annotation_count")
        if not isinstance(annotation_count, int) or isinstance(annotation_count, bool) or annotation_count < 0:
            errors.append(f"{reference} has an invalid annotation count")
            continue
        index[reference] = {
            "content_state": state,
            "annotation_count": annotation_count,
            "review_required": bool(row.get("review_required", False)),
        }
    return index, errors


def validate_romans_source_projections(webp_rows: Any, kjv_rows: Any) -> list[str]:
    """Check source-native verse presence and annotation-only anchor semantics."""
    webp, webp_errors = projection_index(webp_rows)
    kjv, kjv_errors = projection_index(kjv_rows)
    errors = [f"WEBP: {error}" for error in webp_errors]
    errors.extend(f"KJV: {error}" for error in kjv_errors)

    for reference in EXPECTED_WEBP_REFERENCES:
        row = webp.get(reference)
        if row is None:
            errors.append(f"WEBP source is missing moved-passage unit {reference}")
        elif row["content_state"] != "text":
            errors.append(f"WEBP moved-passage unit {reference} must contain text")

    moved_note = webp.get("ROM.14.26")
    if moved_note is not None and moved_note["annotation_count"] < 1:
        errors.append("WEBP ROM.14.26 must retain its explanatory footnote")

    anchor = webp.get(WEBP_FOOTNOTE_ANCHOR)
    if anchor is None:
        errors.append("WEBP ROM.16.25 footnote-only anchor is missing")
    elif anchor["content_state"] != "annotation_only" or anchor["annotation_count"] < 1:
        errors.append("WEBP ROM.16.25 must remain annotation_only with at least one footnote")

    for reference in EXPECTED_KJV_REFERENCES:
        row = kjv.get(reference)
        if row is None:
            errors.append(f"KJV source is missing target-passage unit {reference}")
        elif row["content_state"] != "text":
            errors.append(f"KJV target-passage unit {reference} must contain text")

    return errors


def _manifest_source(manifest: Any, source_id: str) -> dict[str, Any]:
    if not isinstance(manifest, dict) or not isinstance(manifest.get("sources"), list):
        raise RomansSourceAuditError("source audit manifest has no sources array")
    matches = [row for row in manifest["sources"] if isinstance(row, dict) and row.get("source_id") == source_id]
    if len(matches) != 1:
        raise RomansSourceAuditError(f"source audit manifest must contain exactly one {source_id} record")
    return matches[0]


def compare_archive_checksums(
    from_edition: dict[str, Any], to_edition: dict[str, Any],
    current_webp_sha256: str | None, current_kjv_sha256: str | None,
) -> dict[str, Any]:
    """Compare current source ZIP hashes with the hashes recorded by the proposal."""
    expected_webp = from_edition.get("archive_sha256")
    expected_kjv = to_edition.get("archive_sha256")
    webp_matches = current_webp_sha256 == expected_webp
    kjv_matches = current_kjv_sha256 == expected_kjv
    return {
        "matches_proposal": webp_matches and kjv_matches,
        "engwebp": {
            "proposal_sha256": expected_webp,
            "current_sha256": current_webp_sha256,
            "matches_proposal": webp_matches,
        },
        "eng-kjv": {
            "proposal_sha256": expected_kjv,
            "current_sha256": current_kjv_sha256,
            "matches_proposal": kjv_matches,
        },
    }

def _convert_source_member(
    *, source_dir: Path, edition: dict[str, Any], edition_id: str, registry: dict[str, Any]
) -> tuple[dict[str, Any], str, dict[str, str]]:
    source_id = edition["source_id"]
    member = edition["source_member"]
    member_path = (source_dir / source_id / Path(*PurePosixPath(member).parts)).resolve()
    expected_root = (source_dir / source_id).resolve()
    if not member_path.is_relative_to(expected_root) or not member_path.is_file():
        raise RomansSourceAuditError(f"source member is missing or outside its source directory: {source_id}/{member}")

    raw = member_path.read_bytes()
    digest = sha256(raw)
    try:
        root, parser_metadata = parse_input(member_path, "usfm", "2.5")
        converted = USXConverter(
            registry=registry,
            edition_id=edition_id,
            source_id=source_id,
            source_member=member,
            source_sha256=digest,
            parser=parser_metadata,
        ).convert(root)
    except Exception as exc:
        # Parser diagnostics can contain source wording; report only the exception type.
        raise RomansSourceAuditError(f"unable to parse {source_id} Romans member ({type(exc).__name__})") from None
    if converted.get("book", {}).get("code") != "ROM":
        raise RomansSourceAuditError(f"configured member for {source_id} does not identify Romans")
    return converted, digest, parser_metadata


def _metadata_rows(rows: list[dict[str, Any]], references: tuple[str, ...]) -> list[dict[str, Any]]:
    index, errors = projection_index(rows)
    if errors:
        raise RomansSourceAuditError("converted projection contains invalid metadata")
    output = []
    for reference in references:
        row = index.get(reference)
        if row is None:
            continue
        output.append({
            "reference": reference,
            "content_state": row["content_state"],
            "annotation_count": row["annotation_count"],
            "review_required": row["review_required"],
        })
    return output


def run_source_audit(
    *, source_dir: Path, audit_manifest_path: Path, proposal_path: Path, registry_path: Path
) -> dict[str, Any]:
    proposal = json.loads(proposal_path.read_text(encoding="utf-8"))
    proposal_errors = validate_proposal(proposal)
    if proposal_errors:
        raise RomansSourceAuditError("mapping proposal failed integrity validation")
    if proposal.get("status") != "pending_human_review":
        raise RomansSourceAuditError("this source audit only validates a pending proposal; it cannot approve it")

    manifest = json.loads(audit_manifest_path.read_text(encoding="utf-8"))
    from_edition = proposal["from_edition"]
    to_edition = proposal["to_edition"]
    source_report = _manifest_source(manifest, from_edition["source_id"])
    target_report = _manifest_source(manifest, to_edition["source_id"])
    source_archive_sha = source_report.get("archive", {}).get("sha256")
    target_archive_sha = target_report.get("archive", {}).get("sha256")
    checksum_comparison = compare_archive_checksums(
        from_edition, to_edition, source_archive_sha, target_archive_sha
    )

    registry = load_registry(registry_path)
    webp, webp_member_sha, webp_parser = _convert_source_member(
        source_dir=source_dir, edition=from_edition, edition_id="WEBP_SOURCE_AUDIT", registry=registry
    )
    kjv, kjv_member_sha, kjv_parser = _convert_source_member(
        source_dir=source_dir, edition=to_edition, edition_id="KJV_SOURCE_AUDIT", registry=registry
    )
    errors = validate_romans_source_projections(webp.get("verse_projections"), kjv.get("verse_projections"))
    if errors:
        raise RomansSourceAuditError("; ".join(errors))

    return {
        "schema_version": 1,
        "proposal_id": proposal["proposal_id"],
        "proposal_status": proposal["status"],
        "source_structure_status": "passed",
        "proposal_evidence_status": "current" if checksum_comparison["matches_proposal"] else "stale_archive_checksums",
        "mapping_review_status": "pending_human_review" if checksum_comparison["matches_proposal"] else "pending_source_evidence_refresh",
        "review_status": "pending_human_review",
        "publication_authorized": False,
        "scripture_wording_included": False,
        "semantic_text_equivalence_reviewed": False,
        "archive_checksum_comparison": checksum_comparison,
        "archives": {
            "engwebp_sha256": source_archive_sha,
            "eng_kjv_sha256": target_archive_sha,
        },
        "members": {
            "engwebp": {"member": from_edition["source_member"], "sha256": webp_member_sha, "parser": webp_parser},
            "eng-kjv": {"member": to_edition["source_member"], "sha256": kjv_member_sha, "parser": kjv_parser},
        },
        "webp_units": _metadata_rows(webp["verse_projections"], EXPECTED_WEBP_REFERENCES + (WEBP_FOOTNOTE_ANCHOR,)),
        "kjv_units": _metadata_rows(kjv["verse_projections"], EXPECTED_KJV_REFERENCES),
        "conclusion": (
            "Current source-native units and the footnote-only anchor match the documented structure. "
            "Archive checksums differ from the proposal, so its prior archive-specific evidence must be refreshed and re-reviewed; this does not establish textual equivalence or editorial approval."
            if not checksum_comparison["matches_proposal"] else
            "Source-native unit and footnote-anchor structure matches the pending proposal. This does not establish textual equivalence or editorial approval."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, required=True)
    parser.add_argument("--audit-manifest", type=Path, required=True)
    parser.add_argument("--proposal", type=Path, required=True)
    parser.add_argument("--registry", type=Path, default=Path("data/usfm/marker-registry.json"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = run_source_audit(
            source_dir=args.source_dir,
            audit_manifest_path=args.audit_manifest,
            proposal_path=args.proposal,
            registry_path=args.registry,
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    except (OSError, json.JSONDecodeError, RomansSourceAuditError) as exc:
        print(json.dumps({"valid": False, "error": str(exc)}, indent=2))
        return 1
    print(json.dumps({
        "valid": True,
        "proposal_id": report["proposal_id"],
        "source_structure_status": report["source_structure_status"],
        "publication_authorized": report["publication_authorized"],
        "proposal_evidence_status": report["proposal_evidence_status"],
        "mapping_review_status": report["mapping_review_status"],
        "wording_included": report["scripture_wording_included"],
        "report": str(args.output),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
