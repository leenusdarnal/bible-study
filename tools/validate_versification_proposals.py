#!/usr/bin/env python3
"""Validate source-specific versification proposals without approving them."""
from __future__ import annotations

import argparse
import json
import re
from datetime import date
from pathlib import Path
from typing import Any

REFERENCE_RE = re.compile(r"^[A-Z0-9]{3}[.][1-9][0-9]*[.][1-9][0-9]*[a-z]?$", re.IGNORECASE)
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
ALLOWED_STATUSES = {"pending_human_review", "approved", "rejected"}
ALLOWED_GROUP_TYPES = {"equivalent", "split", "combined", "moved", "subverse", "partial", "approximate", "absent", "complex"}
ALLOWED_CONFIDENCE = {"unreviewed", "high", "medium", "low", "disputed"}


def _non_empty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_reference(value: Any) -> bool:
    return isinstance(value, str) and REFERENCE_RE.fullmatch(value) is not None


def _validate_edition(edition: Any, field: str, errors: list[str]) -> dict[str, Any]:
    if not isinstance(edition, dict):
        errors.append(f"{field} must be an object")
        return {}

    required = {"source_id", "display_name", "archive_filename", "archive_sha256", "source_member", "provisional_scheme_code"}
    missing = sorted(required - edition.keys())
    if missing:
        errors.append(f"{field} is missing: {', '.join(missing)}")
    for key in required - {"archive_sha256"}:
        if not _non_empty_string(edition.get(key)):
            errors.append(f"{field}.{key} must be a non-empty string")
    checksum = edition.get("archive_sha256")
    if not isinstance(checksum, str) or not SHA256_RE.fullmatch(checksum):
        errors.append(f"{field}.archive_sha256 must be 64 lowercase hexadecimal characters")
    member = edition.get("source_member")
    if isinstance(member, str) and (member.startswith("/") or ".." in Path(member).parts):
        errors.append(f"{field}.source_member must be a safe archive-relative path")
    return edition


def validate_proposal(proposal: Any) -> list[str]:
    """Return validation errors; a valid pending proposal is not approval."""
    if not isinstance(proposal, dict):
        return ["proposal must be a JSON object"]

    errors: list[str] = []
    required = {
        "schema_version", "proposal_id", "status", "group_type", "confidence",
        "from_edition", "to_edition", "ordered_correspondence",
        "additional_source_anchor", "evidence", "review",
    }
    missing = sorted(required - proposal.keys())
    if missing:
        errors.append("missing required fields: " + ", ".join(missing))
        return errors

    if proposal.get("schema_version") != 1:
        errors.append("schema_version must be 1")
    if not _non_empty_string(proposal.get("proposal_id")):
        errors.append("proposal_id must be a non-empty string")
    status = proposal.get("status")
    if not isinstance(status, str) or status not in ALLOWED_STATUSES:
        errors.append("status must be pending_human_review, approved or rejected")
    group_type = proposal.get("group_type")
    if not isinstance(group_type, str) or group_type not in ALLOWED_GROUP_TYPES:
        errors.append("group_type is not a supported mapping-group type")
    confidence = proposal.get("confidence")
    if not isinstance(confidence, str) or confidence not in ALLOWED_CONFIDENCE:
        errors.append("confidence is not a supported confidence value")

    source = _validate_edition(proposal.get("from_edition"), "from_edition", errors)
    target = _validate_edition(proposal.get("to_edition"), "to_edition", errors)
    source_id = source.get("source_id")
    target_id = target.get("source_id")
    if _non_empty_string(source_id) and source_id == target_id:
        errors.append("from_edition and to_edition must identify different source editions")

    correspondence = proposal.get("ordered_correspondence")
    from_refs: list[str] = []
    to_refs: list[str] = []
    orders: list[int] = []
    if not isinstance(correspondence, list) or not correspondence:
        errors.append("ordered_correspondence must be a non-empty array")
        correspondence = []
    for index, row in enumerate(correspondence):
        if not isinstance(row, dict):
            errors.append(f"ordered_correspondence[{index}] must be an object")
            continue
        from_ref, to_ref, order = row.get("from"), row.get("to"), row.get("order")
        if not _is_reference(from_ref):
            errors.append(f"ordered_correspondence[{index}].from is not a valid Scripture reference")
        else:
            from_refs.append(from_ref.upper())
        if not _is_reference(to_ref):
            errors.append(f"ordered_correspondence[{index}].to is not a valid Scripture reference")
        else:
            to_refs.append(to_ref.upper())
        if not isinstance(order, int) or isinstance(order, bool):
            errors.append(f"ordered_correspondence[{index}].order must be an integer")
        else:
            orders.append(order)

    if orders and orders != list(range(1, len(correspondence) + 1)):
        errors.append("correspondence order must be unique and contiguous starting at 1")
    if len(from_refs) != len(set(from_refs)):
        errors.append("from-side correspondence references must be unique")
    if len(to_refs) != len(set(to_refs)):
        errors.append("to-side correspondence references must be unique")
    if proposal.get("group_type") == "moved" and len(from_refs) != len(to_refs):
        errors.append("a moved-passage proposal must preserve equal source and target member counts")

    anchor = proposal.get("additional_source_anchor")
    anchor_edition = None
    anchor_reference = None
    if not isinstance(anchor, dict):
        errors.append("additional_source_anchor must be an object")
        anchor = {}
    else:
        anchor_edition = anchor.get("edition")
        anchor_reference = anchor.get("reference")
        if anchor_edition not in (source_id, target_id):
            errors.append("additional_source_anchor.edition must match one of the source editions")
        if not _is_reference(anchor_reference):
            errors.append("additional_source_anchor.reference is not a valid Scripture reference")
        if anchor.get("classification") != "footnote_only_anchor":
            errors.append("additional_source_anchor.classification must be footnote_only_anchor")
        if not _non_empty_string(anchor.get("handling")):
            errors.append("additional_source_anchor.handling must explain how the marker is preserved")
        relevant_refs = from_refs if anchor_edition == source_id else to_refs
        if _is_reference(anchor_reference) and anchor_reference.upper() in relevant_refs:
            errors.append("the additional annotation anchor must not be counted as a mapped text member")

    evidence = proposal.get("evidence")
    if not isinstance(evidence, list):
        errors.append("evidence must be an array")
        evidence = []
    evidence_by_kind: dict[str, list[dict[str, Any]]] = {}
    for index, item in enumerate(evidence):
        if not isinstance(item, dict):
            errors.append(f"evidence[{index}] must be an object")
            continue
        kind = item.get("kind")
        if _non_empty_string(kind):
            evidence_by_kind.setdefault(kind, []).append(item)
        else:
            errors.append(f"evidence[{index}].kind must be a non-empty string")
        if not _non_empty_string(item.get("finding")) and not _non_empty_string(item.get("limitation")):
            errors.append(f"evidence[{index}] must include a non-empty finding or limitation")

    note_matches = [item for item in evidence_by_kind.get("primary_source_note", [])
                    if item.get("source_id") == source_id
                    and item.get("member") == source.get("source_member")
                    and _is_reference(item.get("reference")) and item.get("reference").upper() in from_refs]
    if not note_matches:
        errors.append("evidence must cite a primary source note at a mapped source reference")
    anchor_matches = [item for item in evidence_by_kind.get("primary_source_anchor", [])
                      if item.get("source_id") == anchor_edition
                      and item.get("member") == (source.get("source_member") if anchor_edition == source_id else target.get("source_member"))
                      and _is_reference(item.get("reference")) and _is_reference(anchor_reference) and item.get("reference").upper() == anchor_reference.upper()]
    if not anchor_matches:
        errors.append("evidence must cite the additional source anchor in the correct edition member")
    target_matches = [item for item in evidence_by_kind.get("target_source_structure", [])
                      if item.get("source_id") == target_id
                      and item.get("member") == target.get("source_member")
                      and isinstance(item.get("references"), list) and all(_is_reference(ref) for ref in item.get("references", [])) and [ref.upper() for ref in item.get("references", [])] == to_refs]
    if not target_matches:
        errors.append("evidence must confirm the ordered target references in the target source member")

    review = proposal.get("review")
    if not isinstance(review, dict):
        errors.append("review must be an object")
        review = {}
    expected_review_status = {"pending_human_review": "pending", "approved": "approved", "rejected": "rejected"}.get(status) if isinstance(status, str) else None
    if review.get("review_status") != expected_review_status:
        errors.append("review.review_status must match the proposal status")
    if review.get("requires_human_approval") is not True:
        errors.append("review.requires_human_approval must remain true")
    if status == "pending_human_review":
        if review.get("do_not_publish_or_seed_as_approved") is not True:
            errors.append("pending proposal must explicitly prohibit approved publication/seeding")
        for field in ("reviewer", "reviewed_at", "decision_reference"):
            if review.get(field) is not None:
                errors.append(f"pending proposal must not pre-populate review.{field}")
    elif isinstance(status, str) and status in {"approved", "rejected"}:
        if not _non_empty_string(review.get("reviewer")) or not _non_empty_string(review.get("decision_reference")):
            errors.append("decided proposal requires reviewer and decision_reference")
        reviewed_at = review.get("reviewed_at")
        try:
            date.fromisoformat(reviewed_at)
        except (TypeError, ValueError):
            errors.append("decided proposal requires review.reviewed_at in YYYY-MM-DD format")
        should_block = status == "rejected"
        if review.get("do_not_publish_or_seed_as_approved") is not should_block:
            errors.append("publication block flag does not match the review decision")

    # The known Romans case has a specifically documented three-to-three moved
    # correspondence. Keep this exact shape until its source units are staged.
    if proposal.get("proposal_id") == "romans-14-24-26-to-16-25-27":
        expected_from = ["ROM.14.24", "ROM.14.25", "ROM.14.26"]
        expected_to = ["ROM.16.25", "ROM.16.26", "ROM.16.27"]
        if group_type != "moved" or from_refs != expected_from or to_refs != expected_to:
            errors.append("Romans proposal must remain the documented 3-to-3 moved correspondence")
        if source_id != "engwebp" or target_id != "eng-kjv":
            errors.append("Romans proposal must retain WEBP as source and KJV as target")
        if anchor_edition != "engwebp" or (isinstance(anchor_reference, str) and anchor_reference.upper() != "ROM.16.25"):
            errors.append("Romans proposal must retain WEBP ROM.16.25 as a separate footnote-only anchor")

    return errors


def validate_path(path: Path) -> dict[str, Any]:
    files = sorted(path.glob("*.json")) if path.is_dir() else [path]
    if not files:
        return {"valid": False, "proposal_count": 0, "errors": [f"no JSON proposals found at {path}"]}
    errors: list[str] = []
    for file_path in files:
        try:
            proposal = json.loads(file_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"{file_path}: unable to read JSON ({type(exc).__name__})")
            continue
        for message in validate_proposal(proposal):
            errors.append(f"{file_path}: {message}")
    return {"valid": not errors, "proposal_count": len(files), "errors": errors}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="A proposal JSON file or directory of proposal JSON files")
    args = parser.parse_args()
    result = validate_path(args.path)
    print(json.dumps(result, indent=2))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
