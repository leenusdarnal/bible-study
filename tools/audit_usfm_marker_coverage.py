#!/usr/bin/env python3
"""Audit observed USFM styles against the editorial marker registry.

The report contains marker identifiers and occurrence counts only. It never
copies source wording or claims that a technically mapped marker is approved.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

try:
    from tools.validate_usfm_marker_registry import validate_registry
except ModuleNotFoundError:
    from validate_usfm_marker_registry import validate_registry


class MarkerCoverageError(ValueError):
    """Raised when the semantic audit or marker registry is not trustworthy."""


SOURCE_IDS = ("engwebp", "eng-kjv")


def _count(value: Any, label: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise MarkerCoverageError(f"{label} must be a non-negative integer")
    return value


def _source_style_counts(summary: Any, source_id: str) -> dict[str, int]:
    if not isinstance(summary, dict):
        raise MarkerCoverageError(f"semantic audit is missing the {source_id} summary")
    member_count = _count(summary.get("member_count"), f"{source_id}.member_count")
    passed_count = _count(summary.get("passed_count"), f"{source_id}.passed_count")
    review_required_count = _count(
        summary.get("review_required_count"), f"{source_id}.review_required_count"
    )
    if member_count == 0 or passed_count != member_count or review_required_count != 0:
        raise MarkerCoverageError(
            f"{source_id} semantic audit must pass every inventoried source member"
        )

    styles = summary.get("aggregate_style_counts")
    if not isinstance(styles, dict) or not styles:
        raise MarkerCoverageError(f"{source_id}.aggregate_style_counts must be a non-empty object")

    result: dict[str, int] = {}
    for marker, raw_count in styles.items():
        if not isinstance(marker, str) or not marker.strip():
            raise MarkerCoverageError(f"{source_id} contains an invalid marker identifier")
        result[marker] = _count(raw_count, f"{source_id}.aggregate_style_counts.{marker}")
    return result


def build_coverage_report(semantic_audit: Any, registry: Any) -> dict[str, Any]:
    """Build a deterministic metadata-only registry coverage report."""
    registry_errors = validate_registry(registry)
    if registry_errors:
        raise MarkerCoverageError("marker registry failed structural validation")

    if not isinstance(semantic_audit, dict) or semantic_audit.get("schema_version") != 2:
        raise MarkerCoverageError("semantic audit must use schema_version 2")

    summaries = semantic_audit.get("summary_by_source")
    if not isinstance(summaries, dict):
        raise MarkerCoverageError("semantic audit is missing summary_by_source")

    by_source = {
        source_id: _source_style_counts(summaries.get(source_id), source_id)
        for source_id in SOURCE_IDS
    }

    total_files = _count(semantic_audit.get("total_files"), "total_files")
    passed_files = _count(semantic_audit.get("passed_files"), "passed_files")
    review_required_files = _count(
        semantic_audit.get("review_required_files"), "review_required_files"
    )
    expected_files = sum(
        _count(summaries[source_id].get("member_count"), f"{source_id}.member_count")
        for source_id in SOURCE_IDS
    )
    if total_files != expected_files or passed_files != total_files or review_required_files != 0:
        raise MarkerCoverageError("semantic audit totals do not reconcile with fully passed source summaries")

    registered = {item["marker"]: item for item in registry["markers"]}
    observed = sorted({marker for styles in by_source.values() for marker in styles})
    marker_rows: list[dict[str, Any]] = []
    for marker in observed:
        source_counts = {
            source_id: by_source[source_id][marker]
            for source_id in SOURCE_IDS
            if marker in by_source[source_id]
        }
        registry_entry = registered.get(marker)
        marker_rows.append(
            {
                "marker": marker,
                "occurrence_count": sum(source_counts.values()),
                "source_counts": source_counts,
                "registry_status": (
                    registry_entry["review_status"] if registry_entry else "unregistered"
                ),
                "registry_semantic": registry_entry["semantic"] if registry_entry else None,
                "target_node_type": registry_entry["node_type"] if registry_entry else None,
                "requires_review": (
                    registry_entry is None or registry_entry["review_status"] != "reviewed"
                ),
            }
        )

    unregistered = [row for row in marker_rows if row["registry_status"] == "unregistered"]
    pending = [row for row in marker_rows if row["registry_status"] == "pending_review"]
    unused_registered = sorted(set(registered) - set(observed))
    coverage_complete = not unregistered
    # Publication/readiness depends only on marker styles actually observed in
    # these source editions. Unused registry entries may remain draft without
    # blocking an import that never encounters them.
    registry_reviewed = (
        coverage_complete
        and not pending
        and registry.get("coverage", {}).get("status") == "complete"
        and registry.get("coverage", {}).get("review_status") == "reviewed"
        and all(
            registered[marker].get("review_status") == "reviewed"
            for marker in observed
            if marker in registered
        )
    )

    return {
        "schema_version": 1,
        "description": (
            "Metadata-only comparison of styles observed in the semantic source audit "
            "with the registered marker identifiers. No Scripture wording is included."
        ),
        "source_audit": {
            "total_files": total_files,
            "passed_files": passed_files,
            "review_required_files": review_required_files,
        },
        "registry": {
            "registered_marker_count": len(registered),
            "coverage_declaration": registry["coverage"]["status"],
            "editorial_review_declaration": registry["coverage"].get("review_status"),
        },
        "summary": {
            "observed_marker_count": len(observed),
            "registered_observed_marker_count": len(observed) - len(unregistered),
            "unregistered_observed_marker_count": len(unregistered),
            "pending_review_observed_marker_count": len(pending),
            "reviewed_observed_marker_count": sum(
                row["registry_status"] == "reviewed" for row in marker_rows
            ),
            "unused_registered_marker_count": len(unused_registered),
            "coverage_status": "complete" if coverage_complete else "incomplete",
            "editorial_review_status": "reviewed" if registry_reviewed else "pending_review",
            "marker_registry_ready": registry_reviewed,
        },
        "markers": marker_rows,
        "unregistered_markers": unregistered,
        "unused_registered_markers": unused_registered,
        "import_authorized": False,
        "scripture_wording_included": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--semantic-audit", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--require-reviewed-complete",
        action="store_true",
        help="Return a failing exit code unless every observed marker is registered and reviewed.",
    )
    args = parser.parse_args()

    try:
        semantic_audit = json.loads(args.semantic_audit.read_text(encoding="utf-8"))
        registry = json.loads(args.registry.read_text(encoding="utf-8"))
        report = build_coverage_report(semantic_audit, registry)
    except (OSError, json.JSONDecodeError, MarkerCoverageError) as exc:
        print(json.dumps({"valid": False, "error": str(exc)}, indent=2))
        return 1

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "valid": True,
                **report["summary"],
                "import_authorized": report["import_authorized"],
                "report": str(args.output),
            },
            indent=2,
        )
    )
    if args.require_reviewed_complete and not report["summary"]["marker_registry_ready"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
