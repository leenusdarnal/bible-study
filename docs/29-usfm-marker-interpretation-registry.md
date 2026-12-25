# 29. USFM Marker Interpretation Registry

- **Status:** Registry version 0.3.0; all 46 source-observed marker styles have completed technical structure review against the official USFM reference. The 35 registered but unobserved styles remain drafts.
- **Registry:** `data/usfm/marker-registry.json`
- **Validator:** `tools/validate_usfm_marker_registry.py`
- **Coverage audit:** `tools/audit_usfm_marker_coverage.py`
- **Tests:** `tests/usfm_registry/`
- **Related:** [Source archive audit](24-source-archive-audit-tool.md), [Structured Scripture content model](26-structured-scripture-content-model.md), [Import staging and publication](27-scripture-import-staging-and-publication.md).

## 29.1 Purpose and evidence boundary

The registry provides a versioned, machine-readable bridge from USFM/USX marker styles to the structured content model. The official WEBP and KJV archives were parsed and canonical-XML round-tripped with USFMTC 0.4.10 for all 149 members. The source files do not declare a USFM version; the parser's successful 2.5 profile is a compatibility result, not a publisher declaration.

The registry is a complete inventory of styles observed in the authenticated WEBP/KJV archives. The 46 source-used styles have been technically reviewed against the official USFM standard and mapped to loss-preserving structures. The 35 additional registered styles not observed in these two editions remain pending; their presence in the registry does not imply that these source packages use them. The review addresses USFM structure only, not the theological meaning or editorial correctness of the Scripture translation.

## 29.2 Mapping contract

Each entry records:
- exact marker/style identifier;
- broad semantic category;
- stable semantic key;
- target node/block type from document 26;
- review status.

The initial mapping deliberately uses only target types already described by the structured content model. Where a style needs a more specific representation, preserve its exact source marker and attributes in node metadata rather than inventing a new lossy projection.

## 29.3 Unknown and extended markers

An unknown marker must never be silently dropped, flattened into ordinary Scripture wording, or interpreted as an approved semantic. The resolver emits an `unknown_marker` node retaining:
- original marker identifier;
- all parsed attributes;
- text payload;
- nested children;
- source order;
- pending-review status.

Unknown markers remain available for diagnostics and later registry upgrades. Their content is not rendered as Scripture text by default. A later registry version can add a reviewed mapping without mutating the immutable source archive.

## 29.4 Validation and tests

Run from the repository root:

```bash
python -m unittest discover -s tests/usfm_registry -v
python tools/validate_usfm_marker_registry.py data/usfm/marker-registry.json
```

The validator rejects duplicate identifiers, unsupported categories/node types, missing fields, invalid review states, lossy unknown-marker policies and claims of complete coverage without editorial review. Tests exercise known resolution and exact unknown-marker retention.

## 29.5 Publication gate and next review

This registry is not a publication approval. Before importing or publishing an edition:
1. reconcile the registry against the actual WEBP/KJV style-count report;
2. review every style found in the archives, including extended and nested styles;
3. inspect representative source examples for attributes, milestones, note nesting and ordering;
4. preserve the technical review record for every observed marker; any new or changed source marker must receive its own review before use;
5. add regression fixtures from source structures with Scripture wording excluded from committed fixtures where licensing requires it.

The marker registry itself is no longer a blocker for the 46 observed styles. Translation-specific rights, source signature verification, unchanged-text policy, WEBP-native versification and the controlled D1 import remain independent gates. No R2 service is enabled or required.

## 29.6 Metadata-only source coverage audit

`tools/audit_usfm_marker_coverage.py` compares the style counts in the semantic-audit report with the registry. The main-branch source-audit workflow runs it after all 149 archive members pass semantic parsing and canonical-XML round-trip validation. Its report, `usfm-marker-coverage.json`, contains marker identifiers, occurrence counts, source-edition counts, registry status and unused registry entries only; it never includes Scripture wording.

The authenticated 25 December 2026 source snapshot contains 46 distinct marker styles across WEBP and KJV. All 46 are registered and marked technically reviewed in version `0.3.0`. The 35 additional registered styles not observed in either archive remain `pending_review`.

Each observed marker has a technical review record including the owner-approval reference, review date, official USFM reference and a strict scope statement: structural node/block mapping only, with no change to source wording, punctuation or theological/editorial content. The source coverage audit evaluates only observed styles. A complete, technically reviewed observed inventory is therefore import-ready at the markup layer, while unused draft entries do not block an edition that does not contain them.

This is not a claim that an AI review has granted copyright permission or that the translation itself has undergone human theological review. Unknown markers, newly observed styles and any future source revision remain blocking until reviewed. Rights, source authenticity, source-native versification and publication controls remain separate gates.
