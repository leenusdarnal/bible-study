# 41. Source-Native Versification Address Inventory

- **Status:** Metadata-only generator implemented; real archive verification runs in the Scripture source-audit workflow.
- **Generator:** \`tools/build_source_native_versification_index.py\`
- **Tests:** \`tests/source_audit/test_source_native_versification_index.py\`
- **Workflow:** \`.github/workflows/scripture-source-audit.yml\`
- **Output:** \`source-native-verse-count-index.json\` in the expiring metadata-only audit artifact.

## 41.1 Purpose

Preserve the native chapter/verse address structure of WEBP and KJV as separate source schemes. The index supports exact chapter navigation metadata and makes source differences explicit without storing translation wording.

The generator consumes:
- \`audit-manifest.json\` from the safe source archive audit;
- \`semantic-audit.json\` from the pinned USFM Technical Committee parser;
- the existing 66-book chapter identity index.

## 41.2 Integrity checks

Before emitting an index, the generator:
1. verifies both source archives passed ZIP CRC and source audit checks;
2. confirms every USFM archive member was successfully parsed and round-tripped by USFMTC 0.4.10;
3. matches every semantic-audit member SHA-256 to the uncompressed archive-member SHA-256;
4. requires all 66 expected books and every expected chapter in each source edition;
5. rejects duplicate addresses, non-numeric labels, gaps, non-contiguous verse labels, or extra chapters;
6. independently recomputes the WEBP/KJV address differences and compares them with the archive audit result.

Any mismatch fails the index build. It is not silently repaired or normalized.

## 41.3 Representation

Each edition has its own ordered list of 66 books. Each book contains the expected chapter count and a chapter-ordered list of objects with \`chapter_label\` and \`verse_count\`. Within the audited Protestant 66-book scope, labels are numeric and contiguous from 1, so the count is sufficient to reconstruct the source-native verse-number choices for chapter navigation.

The index records the archive SHA-256 and audit/parser provenance. It does not map one edition's address to another edition's address.

## 41.4 Current verified inventory

The 25 December 2026 archive snapshot contains 66 core books and 1,189 chapters in each edition. Every chapter in both editions has contiguous verse labels beginning at 1, with no duplicate source addresses in the Protestant scope.

The primary address comparison finds:
- 31,103 distinct WEBP addresses;
- 31,102 distinct KJV addresses;
- 31,100 addresses common to both editions;
- three WEBP-only addresses: Romans 14:24–26;
- two KJV-only addresses: Romans 16:26–27.

The WEBP Romans 16:25 note-only anchor is present as a source address but has no verse wording assigned to it by the separate Romans structure validator. This index reports address existence only; it does not decide content state or semantic equivalence.

## 41.5 Safety and lifecycle

The generated JSON contains only book IDs, chapter labels, counts, source archive checksums, parser metadata and address-difference references. No Scripture text, note wording, source ZIP or canonical USX is included.

The workflow uploads the report as an expiring GitHub Actions artifact. The index is not loaded into D1 or the public reader, and it does not authorize Scripture import. Keep it separate from:
- translation rights and territory approvals;
- the USFM marker registry's editorial review;
- source archive signature/provenance review;
- versification equivalence decisions, including the Romans moved-passage proposal;
- private storage and publication approval.

Run the synthetic regression tests with:

\`\`\`bash
python -m unittest discover -s tests/source_audit -v
\`\`\`
