# 39. Reading Progress Domain Logic

- **Status:** Implemented as a pure, storage-agnostic domain module.
- **Module:** `src/lib/reading-progress.ts`.
- **Tests:** `src/lib/reading-progress.test.ts`.
- **Related:** [Reading progress tracker specification](22-reading-progress-tracker-spec.md), [chapter identity index](38-protestant-chapter-identity-index.md).

## Scope

This slice implements deterministic reading-progress calculations and state transitions. It does not create a UI, database migration, account system, IndexedDB adapter, or sync layer.

The module receives a chapter catalogue as input. It does not import or assume that the proposed Protestant chapter index has been approved. Tests use a tiny synthetic catalogue.

## Supported behavior

- Whole-canon and selected-book scopes.
- Reject empty, duplicate and out-of-canon selected-book lists.
- Read, in-progress and unread states; no automatic completion on open.
- Explicit chapter state changes and whole-book mark/reset.
- Preserve a chapter's original start timestamp when state changes.
- Derive totals, read/in-progress/unread counts, percentages and book status from chapter identities.
- Resume suggestion uses the latest progress mutation, or the first unread chapter.
- Multiple trackers remain independent because progress is passed and stored per tracker.

## Integrity

- Chapter IDs must follow the deterministic identity convention.
- Duplicate book codes, chapter IDs and progress rows are rejected.
- Stored historical progress may remain outside the current selected-book scope; it is retained but excluded from current calculations.
- New chapter and book mutations are checked against the active tracker scope.
- Read records require a completion timestamp; in-progress records must not have one.
- Totals and percentages are derived, never accepted from client-supplied counters.

## Deferred

Guest IndexedDB persistence, export/import, tracker creation/editing UI, accessible chapter controls, and browser-level acceptance testing are separate follow-up work. Cloud sync and account storage remain deferred until authentication and ownership are implemented and tested.
