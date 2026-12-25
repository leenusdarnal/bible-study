# 25. Romans 14/16 Versification Review

- **Status:** Source-supported mapping proposal with automated integrity and checksum-bound source-structure validation; pending human review and source-scheme unit staging.
- **Reviewed:** 18 November 2026
- **Purpose:** Preserve a source-documented relocation between the WEBP and KJV Romans references without rewriting either edition's native verse addresses.
- **Related:** [Source archive audit](23-source-package-listing-review.md), [USFM import pipeline](15-dual-bible-text-import-pipeline.md), [STEPBible TVTMS](https://github.com/STEPBible/STEPBible-Data).

## 25.1 Finding

The WEBP and KJV source files describe the same relocated passage using different native reference locations:

| WEBP source reference | KJV source reference | Proposed order |
|---|---|---:|
| Romans 14:24 | Romans 16:25 | 1 |
| Romans 14:25 | Romans 16:26 | 2 |
| Romans 14:26 | Romans 16:27 | 3 |

The WEBP source footnote at Romans 14:26 explicitly states that the Textus Receptus places Romans 14:24–26 after Romans 16:24 and numbers them Romans 16:25–27. The KJV source file contains the three consecutive units at Romans 16:25–27. This is direct source evidence for a **three-to-three moved-passage candidate**, not a three-to-two merge and not permission to rewrite either source's references.

The source files audited are:
- WEBP: `75-ROMengwebp.usfm`, from archive SHA-256 `707aea4a010c535af87c6d919f43674f076590d343137eb9f3e264c2b782a424`.
- KJV: `75-ROMeng-kjv.usfm`, from archive SHA-256 `9d37aa78180ceefd5e4aeeaedceccf16f21484e5eb17d5662e8beff31bc3d8a5`.

## 25.2 The WEBP Romans 16:25 footnote anchor

The WEBP source also contains a native verse marker at Romans 16:25 whose content is the relocation footnote, not a second copy of the moved passage. This marker is important source structure.

The importer must:
- preserve the Romans 16:25 marker and its footnote at the source location;
- preserve the three text-bearing units at Romans 14:24–26;
- not count the note-only anchor as a fourth verse in the moved passage;
- not discard the note because its source location overlaps a reference present in KJV;
- retain the original raw USFM and parser provenance.

The current `translation_texts` draft can store empty text and JSON footnote metadata, but it does not yet explicitly distinguish a normal text-bearing verse from an annotation-only marker. Add an explicit content-state field or equivalent validated staging representation before production import. See migration 0005 and the associated regression tests.

## 25.3 Mapping representation

After source-specific units have been staged, represent this proposal as one `scripture_mapping_groups` row with:
- `group_type = 'moved'`;
- three ordered source-side members from the WEBP scheme;
- three ordered target-side members from the KJV scheme;
- explicit provenance to the WEBP source note and the two archive checksums;
- `confidence = 'medium'` and `review_status = 'pending'` until editorial review.

Do not insert the mapping group before the corresponding source units exist. Do not approve it automatically because the source note is explicit. Optional pairwise mapping edges may be added after review, preserving the ordered one-to-one sequence, while the group remains classified as a moved passage.

The machine-readable proposal is maintained at [`data/versification/proposals/romans-14-24-26-to-16-25-27.json`](../data/versification/proposals/romans-14-24-26-to-16-25-27.json). Its scheme codes are provisional placeholders, not database IDs.

## 25.4 Supporting crosswalk context

The [STEPBible TVTMS dataset](https://github.com/STEPBible/STEPBible-Data/blob/5de0a47f35f0fc13dfe1430d104e5db8a4285f9c/Versification/TVTMS%20-%20Translators%20Versification%20Traditions%20with%20Methodology%20for%20Standardisation%20for%20Eng%2BHeb%2BLat%2BGrk%2BOthers%20-%20STEPBible.org%20CC%20BY.txt) was inspected at repository commit `5de0a47f35f0fc13dfe1430d104e5db8a4285f9c`; the file's Git blob is `c82082b14dfcd507cd5c899ae88445e04f940360`.

TVTMS is licensed CC BY 4.0. Its notice asks for attribution to Tyndale House and STEPBible.org and a link to the source repository, and asks users not to repost copies of the data file elsewhere. Retain the upstream link and revision rather than copying the full dataset into this repository.

TVTMS is supporting methodology here, not the direct source of a WEBP-specific instruction. The explicit WEBP footnote is the direct evidence for this proposal. Keep the TVTMS version, attribution and any future transformations in provenance metadata.

## 25.5 Acceptance and remaining work

This proposal is not an approved canonical versification decision and does not authorise publication.

Before approval:
1. Materialise independent WEBP and KJV source schemes and exact source units from the checksummed archives.
2. Confirm the three ordered source/target units against the imported semantic representation.
3. Verify that WEBP Romans 16:25 is retained as an annotation-only anchor.
4. Verify that the reader can navigate the moved passage from either edition without changing the displayed native references.
5. Obtain editorial review and record reviewer, date, rationale and decision.
6. Add an integration test for parallel reading, passage links, search results and footnote navigation across the moved passage.

The initial public canon remains the Protestant 66 books. This review does not expand the KJV launch scope to its additional Apocrypha/Deuterocanon books.

## 25.6 Automated proposal integrity validation

The proposal is checked by `tools/validate_versification_proposals.py` and its regression tests in `tests/versification_proposals/`. The Scripture source-audit workflow runs these checks on relevant pull requests and main-branch changes.

The validator checks:
- both source editions, archive checksum format, member paths and distinct source identities;
- valid, unique and consecutively ordered source/target references;
- equal source and target member counts for a moved-passage proposal;
- the exact Romans 14:24–26 to 16:25–27 correspondence;
- the WEBP Romans 16:25 footnote-only anchor remains separate from mapped text units;
- primary source-note, separate anchor and target-structure evidence match the proposal references;
- a pending proposal cannot be labelled approved or seeded as approved without a recorded human decision.

Run it with:

```sh
python -m unittest discover -s tests/versification_proposals -v
python tools/validate_versification_proposals.py data/versification/proposals
```

**Limit:** These checks validate the proposal structure and recorded evidence references. They do not independently compare or publish Bible wording, prove textual equivalence, approve a versification scheme, or replace human editorial review. The Romans mapping remains pending and must not be inserted as approved.

## 25.7 Checksum-bound source-member structure audit

The main-branch Scripture source-audit workflow now runs `tools/validate_romans_source_mapping.py` after downloading and semantically parsing the current official archives. It compares each downloaded archive SHA-256 with the checksum recorded in this proposal and records both values. If the archive bytes differ, the tool still verifies the current source-member structure, but marks the proposal evidence as `stale_archive_checksums` and the mapping review as `pending_source_evidence_refresh`. It does not silently replace the proposal checksums or treat the prior evidence as current.

The source-level check confirms:
- WEBP Romans 14:24–26 are present as text-bearing source units;
- WEBP Romans 14:26 retains its explanatory footnote;
- WEBP Romans 16:25 remains a separate `annotation_only` footnote anchor, with no verse wording assigned to that anchor;
- KJV Romans 16:25–27 are present as text-bearing source units.

The resulting `romans-source-structure.json` is metadata-only: it records the proposal and current archive checksums, the per-edition match state, source-member hashes, parser profile, native references, content states and annotation counts. It does not write Scripture wording to the audit report or publish it to D1. A checksum mismatch is a review status, not a parser failure; a missing or malformed expected source unit remains a hard audit failure.

**Limit:** This verifies source structure and the footnote-only anchor against the currently downloaded source members. When archive hashes differ, the earlier proposal's archive-specific evidence is stale until re-reviewed. The check does not compare or certify word-for-word semantic equivalence between WEBP and KJV, approve the mapping, create database mapping rows, or authorise translation publication. Human editorial review and source-scheme staging remain pending.


## 25.8 Source-native address inventory

The source-audit workflow now builds `source-native-verse-count-index.json` using `tools/build_source_native_versification_index.py`. It reconciles the archive audit's book/chapter/verse labels with all 149 successful USFMTC parser round-trips and verifies the uncompressed member SHA-256 values match the archive inventory.

The index keeps WEBP and KJV native chapter/verse counts separate. For the audited 66-book Protestant scope, both editions contain 1,189 chapters and every chapter has contiguous numeric verse labels starting at 1. The current metadata comparison identifies three WEBP-only addresses at Romans 14:24–26 and two KJV-only addresses at Romans 16:26–27. The WEBP Romans 16:25 marker is still present in the address inventory; this count-only index does not claim that the anchor contains verse wording. The Romans structural audit remains authoritative for that distinction.

The index contains no Scripture wording. It does not normalize, merge or approve the source-specific address schemes and cannot be used to authorize import or publication. The report is included in the expiring metadata-only GitHub Actions artifact until the source snapshot is deliberately reviewed for any application use.
