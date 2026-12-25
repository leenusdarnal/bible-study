# 38. Protestant 66-Book Chapter Identity Index

- **Status:** Proposed metadata; not a verified versification scheme.
- **Purpose:** Establish deterministic, translation-independent chapter IDs as the foundation for guest reading progress.
- **Data:** `data/versification/protestant-66-chapter-index.json`.
- **Validator:** `tools/validate_chapter_index.py`.
- **Tests:** `tests/test_chapter_index.py`.

## Dataset

The index records only the Protestant 66-book canonical order, USFM book codes, book names, testament, chapter counts, and generated chapter identity rows. It contains no verse wording, Bible archive, verse counts, or translation content.

The metadata totals are 66 books, 1,189 chapters (929 Old Testament; 260 New Testament). The source repository's KJV corpus README reports per-book chapter counts and a corpus audit dated 2026-07-30. A second chapter-count table is used as a broad cross-check. The KJV repository's MIT repository licence does not itself certify the correctness of its source content; this project stores only factual chapter-count metadata and retains provenance.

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
```

The validator checks 66 unique books, 39/27 testament split, 1,189 unique deterministic chapter IDs, continuous numbering per book, and 929/260 testament totals. It also enforces the unverified status so the dataset cannot silently become approved through a routine data edit.
