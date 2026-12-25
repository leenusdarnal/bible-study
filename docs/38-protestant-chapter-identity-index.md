# 38. Protestant 66-Book Chapter Identity Index

- **Status:** Proposed metadata; not a verified versification scheme.
- **Purpose:** Establish deterministic, translation-independent chapter IDs as the foundation for guest reading progress.
- **Data:** `data/versification/protestant-66-chapter-index.json`.
- **Runtime helper:** `src/lib/scripture/chapter-index.ts`.
- **Validator:** `tools/validate_chapter_index.py`.
- **Tests:** `tests/test_chapter_index.py` and `src/lib/scripture/chapter-index.test.ts`.

## Dataset and compactness

The repository stores only 66 book records: canonical order, USFM book code, name, testament and chapter count. Chapter identities are generated deterministically at runtime instead of storing 1,189 repetitive JSON objects.

The generated index contains 66 books and 1,189 chapters (929 Old Testament; 260 New Testament). It includes no verse wording, Bible archive, verse counts or translation content.

The primary metadata reference is the KJV corpus repository's README audit dated 2026-07-30, which publishes per-book chapter counts. A second chapter-count table is used as a broad cross-check. The KJV repository's MIT repository licence does not itself certify the correctness of its source content; this project stores only factual chapter-count metadata and retains provenance.

Sources:
- Primary metadata reference: https://github.com/renniemaharaj/kjv-bible (README audit dated 2026-07-30).
- Cross-check: https://www.versenotes.org/a-list-of-books-in-the-bible-by-number-of-chapters/.

## Identity convention

Each chapter ID is deterministic:
`chapter-protestant-66-{lowercase-usfm-code}-{three-digit-chapter-order}`.

The human-readable chapter label is the decimal chapter number. The USFM book code links the row to the existing `scriptural_works` identity. IDs are independent of translation edition.

## Explicit non-approval

The scheme is marked `proposed_not_verified`. This index is not yet a production-ready versification scheme. It must not be inserted into D1, used to calculate a user's reading denominator, or presented as a verified chapter structure until the project confirms the chosen USFM/versification profile and reviews the per-book mapping against the selected source edition.

In particular:
- This does not approve WEBP or KJV redistribution rights.
- This does not authorise importing or publishing Bible text.
- It does not seed `scheme_chapters` or `scripture_units` in the remote D1 database.
- It does not resolve verse numbering or the Romans mapping proposal.
- Chapter labels are not a substitute for verse-level versification review.

## Validation

Run:

```sh
python3 tools/validate_chapter_index.py
python3 -m unittest discover -s tests -p 'test_chapter_index.py' -v
npm test -- --run src/lib/scripture/chapter-index.test.ts
```

The validator checks the exact 66-book USFM order, 39/27 testament split, positive per-book chapter counts, 1,189 generated unique deterministic chapter IDs, and 929/260 testament totals. It also enforces the unverified status so the dataset cannot silently become approved through a routine data edit.

## Preview-only chapter navigation

The application provides a chapter navigation preview at `/read/{USFM_CODE}/{chapter}` and from each selected book in the Bible catalogue. It is generated from the compact metadata-only chapter index and is deliberately labelled proposed/unverified. The route displays navigation and study-workspace links only; it does not query or render translation text, create verse identities in D1, or update reading progress.

Do not treat this preview as an approved versification scheme. Before it can become the production reader, verify the exact edition-specific chapter and verse structures, resolve reviewed mapping groups (including the Romans placement difference), obtain territorial publication rights, and publish a validated import. Reading-progress denominators must continue to use only an approved chapter index.
