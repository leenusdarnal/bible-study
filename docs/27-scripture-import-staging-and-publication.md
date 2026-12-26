# 27. Scripture Import Staging and Publication Contract

- **Status:** The import-staging schema is present in the sole APAC `bible-study-production` D1 database and its constraints are validated in CI; real text staging/import remains blocked by the accepted no-object-storage decision, unapproved rights, pending marker and versification reviews, and incomplete source-provenance review.
- **Date:** 18 November 2026
- **Purpose:** Define the auditable, repeatable boundary between source archives, parsed import staging and published Scripture text.
- **Related:** [Dual-text import pipeline](15-dual-bible-text-import-pipeline.md), [database schema](11-database-schema.md), [source archive audit](23-source-package-listing-review.md), [Romans versification review](25-romans-versification-review.md).

## 27.1 Design boundary

The project has verified the selected WEBP and KJV source archives and parsed/round-tripped all 149 USFM members. It has **not** imported their Bible text into a live database or published either edition.

Migration `0007_scripture_import_staging.sql` adds the application-level staging/provenance layer. It is tested against fresh SQLite and temporary local Cloudflare D1 in CI. Its schema is present in the live `bible-study-production` database. The word “staging” here describes the import workflow, not a separate Cloudflare environment.

The import pipeline has three separate data zones:

1. **Ephemeral source audit:** GitHub Actions downloads the exact ZIP bytes into its temporary runner workspace, checks the archive SHA-256 and CRC, and parses the source members. The workflow uploads only metadata-only audit reports; runner workspaces are not persistent archives.
2. **Canonical parse artefacts:** canonical USX would contain Scripture wording and therefore requires a private, controlled storage location. No object-storage provider is currently approved or active; R2 is excluded by the free-only/no-card decision.
3. **D1 import staging and published projection:** the production database contains the schema but has no real import runs, staging units or translation text. Its tables remain unused until the upstream gates pass.

Do not put complete source ZIPs, parsed Bible wording, canonical USX files or other source text into this public documentation repository, public GitHub workflow artifacts or the deployed Worker. CI emits metadata-only audit reports. Real text processing and staging remain blocked until a compliant private-storage design is separately approved.

## 27.2 Import-run state machine

Each edition/archive/parser combination receives a distinct immutable import-run identity.

`acquired → inventoried → parsed → validated → reviewed → published`

Any non-terminal state may instead move to `failed` or `rejected`. Those states are terminal; corrections require a new run. A published run is immutable. Rollback is a separate, audited publication operation that restores a previously approved edition state; it does not rewrite the original run history.

| State | Required evidence |
|---|---|
| acquired | Archive URL, archive SHA-256/size, retrieval timestamp, parser package/version/profile, source-edition and manifest metadata; any private object locator is unavailable until approved storage exists |
| inventoried | Safe ZIP checks, complete member inventory, file hashes, recognised/unknown book IDs, expected coverage check |
| parsed | Every included USFM source member has a semantic parser result, canonical parse artefact checksum and location in an approved private store (not currently available), compatibility profile and per-file structural counts |
| validated | Source units and structured content staged; duplicate/malformed references checked; marker coverage and source-address comparisons recorded; no blocking validation failures |
| reviewed | A named reviewer and approval timestamp; unresolved source/versification/rights questions resolved or explicitly excluded from publication |
| published | Staging promotion and edition availability committed atomically; immutable publication event and rollback reference recorded |

The parser profile is recorded as a compatibility test. Because the selected archives have no publisher-declared `\\usfm` version marker, do not label the source itself “USFM 2.5”. The current audit records that every file passed the USFMTC 0.4.10 USFM 2.5 parser profile.

## 27.3 Physical tables in migration 0007

| Table | Purpose and key invariants |
|---|---|
| `scripture_import_runs` | One run binds edition, source scheme, exact archive URL/object key/hash/size, retrieval time, parser name/version/profile, manifest, status and approval/publication timestamps. Same edition + archive hash + parser/profile combination cannot be duplicated. Source provenance is immutable. |
| `scripture_import_files` | Complete archive-member inventory, source member hash/size, book code/work ID, parse state, declared source version (nullable), tested compatibility profile, canonical USX storage key/hash (reserved; no object-storage provider is active) and marker counts. A member marked parsed must have a canonical USX key and checksum. |
| `scripture_import_staging_units` | Per-source-unit staging rows with source file, source-specific scheme/work, chapter/unit labels and order, marker order, unit kind, text, annotation metadata, structured content JSON and validation state. Native labels are never silently rewritten. |
| `scripture_import_validation_results` | Append-only machine validation outcomes, severity, rule code and optional source reference. Reports should describe the failure without copying long Bible text into error details. |
| `scripture_import_run_events` | Append-only creation and status-transition history. Published run history and source artefacts are retained. |

The staging-unit content states mirror migration 0005:
- `text`: ordinary text-bearing content; non-empty text is required.
- `annotation_only`: no verse wording at this marker, but footnote/annotation metadata is required.
- `empty_marker`: an explicit empty source marker with neither verse wording nor footnote metadata.

The WEBP Romans 16:25 note-only anchor is the first real source example for `annotation_only`. It must not be discarded or interpreted as a duplicate copy of WEBP Romans 14:24–26.

The staging schema stores a plain-text projection plus structured-content JSON for a future D1 import process. The canonical USX source would remain the authoritative full parsed representation, including headings, paragraph/poetry structure, inline character markers, word attributes, footnotes and cross-references, but the required private object store is not available under the accepted infrastructure. No canonical USX object is currently retained. A future display/search projection must be reproducible from an approved canonical source artefact.

## 27.4 Safety and integrity rules

Migration 0007 enforces the following database-level controls:

- An import run must start in `acquired` and can only follow the declared forward state transitions.
- Source archive hash/URL/object key/size, source scheme, parser identity/profile and manifest are immutable after run creation.
- A parsed source file must point to a canonical USX object in an approved private store and its SHA-256; this gate currently cannot be satisfied.
- A staging unit must belong to a source file in the same import run and to the run's declared versification scheme.
- The same source reference cannot be duplicated inside a run; source marker order must be unique within its source file.
- Text, annotation-only and empty-marker states must be structurally consistent.
- A run cannot be published if any source file is marked review-required/rejected, any staging unit is not valid, or an error/blocking validation rule has failed.
- Reviewer identity and approval timestamp are mandatory before the run can be marked reviewed or published.
- Published runs, staging units, file inventories, validation evidence and run events cannot be silently edited or deleted.
- A translation edition cannot be switched to `available` before at least one import run for that edition has been published.

The D1 triggers do not replace application-level validation. The publication service must also check rights approval, canon scope, source mapping approval, complete source inventory, canonical USX object presence and successful staging-to-core row materialisation.

## 27.5 Publication transaction

The application must publish one edition/run in a single transactional operation (or a controlled, idempotent workflow if the dataset exceeds one transaction):

1. Confirm the run is `reviewed`, all source/staging validation is green, and the exact archive/parser/scheme are the approved versions.
2. Confirm all canonical USX artefacts exist in an approved private storage service and their hashes match the run manifest. No current import may proceed while this service is unavailable.
3. Confirm each staged source reference can be materialised into the run's source-specific `scheme_chapters` and `scripture_units` without changing its original label/order.
4. Insert or upsert the corresponding `translation_texts` rows, retaining `content_state`, footnotes and structured content projection; preserve source-to-private-storage provenance.
5. Apply only those mapping groups that have a human-approved status. The pending Romans proposal must not be inserted as approved.
6. Verify expected book/chapter/unit counts, unique source addresses, foreign keys, text/annotation states and required marker coverage.
7. Update the import run to `published`, insert the immutable event, update the edition status to `available`, and record the publication manifest—all within the transaction.
8. On any error, roll back the whole transaction. Do not leave a partly available translation.

For a new edition version, keep the previous published run available until the new run has passed every gate. Promotion and rollback must not cascade-delete notes, bookmarks, highlights, reading progress or passage references.

## 27.6 Idempotency and reprocessing

- The same edition + archive SHA-256 + parser name/version/profile is one logical import identity.
- Re-running a completed parse should reuse verified content-addressed artefacts, not produce duplicate source units.
- A new source archive hash creates a new run, even if the human-readable edition name has not changed.
- A parser-version/profile change creates a new run against the same immutable source archive. Compare output hashes/counts and marker-level differences before promoting it.
- Never edit the source archive or previous published artefacts in place.
- A new import must not overwrite user-owned annotations or personal reading data.

## 27.7 Cloudflare and deployment boundary

The connected Cloudflare account's application database is now `bible-study-production` (ID `e28465a5-abd5-423f-bfa6-513792d1b229`), created on 25 December 2026 in APAC with read replication disabled. It was populated from the legacy `bible-study-staging` database (ID `0d805b79-01c6-4789-ab5a-7efbbf93610f`) using Cloudflare's D1 export/import API. Cloudflare reported 216 SQL statements processed, 23 application tables and a resulting database size of 507,904 bytes. Direct source/target comparison confirmed identical row counts for all 23 application tables and the same 35 trigger names; `PRAGMA foreign_key_check` on the new database returned no rows. Current data counts are 1 `canons`, 66 `canon_books`, 66 `scriptural_works`, and zero rows in each remaining application table, including `translation_editions`, `translation_texts`, import runs and staged units. No Scripture text has been loaded or published. The schema has no migration ledger table, so the exact sequence of previously applied migration files cannot be independently proven from database metadata. The legacy `bible-study-staging` database was deleted after the migration was verified on 25 December 2026. `bible-study-production` is the sole remote database.

An earlier R2 capability probe returned error 10042. The accepted free-only/no-card decision subsequently excluded R2 and all object storage; do not enable it or create buckets. No alternative private text-storage service has been approved. The production Worker is deployed, but it serves no Bible wording. Keep raw archives, canonical USX and all parsed Scripture text out of GitHub and public artifacts. The import pipeline remains fail-closed until a compliant private-storage option and all content approvals exist.

## 27.8 Acceptance tests and CI

The migration/test suite must demonstrate:
- initial run creation and event history;
- legal and illegal state transitions;
- immutable archive/parser provenance;
- unique run identity;
- parsed-file canonical USX pointer/hash requirement;
- same-run source file and scheme referential integrity;
- unique source reference and marker order;
- valid text, annotation-only and empty-marker units;
- rejection of unresolved staged units and failed blocking validation;
- reviewer approval requirement;
- published run/staging/evidence/event immutability;
- no edition availability before a published import exists;
- zero foreign-key violations.

CI coverage is implemented in `tests/sqlite/test_scripture_import_staging_migration.py` and the SQLite/D1 workflow. A passing local D1 run validates SQL behaviour; the live staging D1 deployment separately confirms that migrations 0001–0007 were applied remotely. Neither result proves that a real USFM corpus has been imported or published.


## 27.9 Scripture Import Preflight implementation

The first fail-closed preflight engine is implemented in tools/scripture_import_preflight.py; its contract and usage are documented in [31. Scripture Import Preflight and Validation Engine](31-scripture-import-preflight-engine.md).

Preflight checks that the manifest covers the complete archive inventory, every member passed semantic parsing and canonical XML round-trip, all canonical USX objects are checksum-verified in an approved private storage service (this requirement is intentionally unsatisfied under the current no-object-storage decision), and each release-included member has a matching converter output. It also checks the marker registry, source-native verse references and content states, rights for the requested territory and required uses, source-specific versification approval, and explicit treatment of pending cross-edition mapping proposals.

The archive inventory and release scope are deliberately separate. All source USFM members must be retained in the audit record; members outside the initial 66-book Protestant canon must be explicitly marked as excluded with a reason. They must not be silently dropped or included in the public edition.

The preflight report contains metadata and finding codes only. A successful preflight does not publish content or create D1 import rows; it only permits a later, separately reviewed staging transition to be considered. Synthetic preflight regression tests use test-only approvals and content and do not change the real WEBP/KJV rights or marker-review status.

WEBP's exact unchanged Protestant Edition is now approved for worldwide display/redistribution under eBible.org's explicit public-domain statement. Its current archive signature and signed member SHA-256 manifest are verified; all 149 WEBP/KJV USFM members pass semantic parsing and canonical XML round-trip. All 46 observed marker styles have completed technical structural review. The source-native WEBP chapter and verse scheme remains separate from KJV; no cross-edition Romans mapping is approved. The remaining WEBP work is the controlled, one-time D1 import with read-back verification and the server-rendered reader/search UI. KJV, NIV and NKJV remain blocked by their separate territory/licensing rules. R2 remains excluded; the WEBP import uses only the existing production D1 under the restricted public-domain mode.


## 27.10 Owner-approved WEBP public-domain path

The repository owner approved unchanged publication of the exact World English Bible Updated Protestant Edition on 26 December 2026. The machine-readable rights register records the exact authenticated archive SHA-256, the eBible.org public-domain statement, worldwide territory scope, display/cache/redistribute/transform permissions, and the owner decision reference. The source package signature is cryptographically verified against the official eBible.org key and pinned editors fingerprint. The text and punctuation must remain unchanged; formatting to structured USFM/USX reader data is allowed by the publisher FAQ. The Bible name must not be used if any source wording is modified.

Because the accepted infrastructure excludes R2 and other object storage, the import is scoped to an explicit `d1_public_domain` storage mode. It is permitted only for the approved WEBP edition, the signed source archive, an unchanged-text import, and the sole `bible-study-production` D1 database. Canonical USX is retained in D1 with a source checksum; each chapter read document is separately hashed and read back after insertion. This mode is not valid for KJV, NIV, NKJV or any edition without a worldwide public-domain approval. It does not change the default private-storage requirement for any other source.

The application release remains separate from the source archive audit. The reader may only query an edition with a published import run and `translation_editions.status='available'`. The manual workflow `.github/workflows/webp-public-domain-import.yml` downloads and verifies the signed WEBP/KJV source packages, parses and round-trips all 149 source USFM files, regenerates the source-native index, converts the WEBP 66-book scope in an ephemeral runner workspace and runs a fail-closed preflight before any D1 schema or content write. The importer is idempotent, checks the current D1 capacity and estimated free-tier write budget, inserts 66 canonical USX files, 1,189 chapter documents and 1,189 chapter identities, and verifies every stored canonical source/chapter document by SHA-256. The 31,103 source-native verse addresses remain in those chapter documents; the importer does not duplicate them into `scripture_units`/`translation_texts`. Publication then requires the exact source hash, signature fingerprint, owner approval, 66 books, 1,189 chapters, 31,103 verse addresses, validated preflight and successful D1 read-back. No source-text artifact is uploaded by the workflow.


## 27.11 First-release data-volume and workflow controls

The free-only production limits are treated as hard constraints. The importer enforces a conservative 400 MB database target against the 500 MB free-tier database limit, a 1.8 MB total chapter-row ceiling against D1's 2 MB per-row ceiling, a conservative daily row-write budget of 90,000 against the 100,000 free-tier allowance, no more than 90 bound parameters per query, and an 8 MB REST request-body ceiling. It checks database size plus an inflated content/index estimate before migration, then checks actual D1 `meta.rows_written` and database size again after read-back. Cloudflare counts index writes toward the write allowance, so the estimate includes a generous index multiplier.

A successful pre-write preflight is required before migration 0008. Canonical USX and chapter JSON are read back individually/batched and hash-verified; only then is the post-write preflight allowed to pass. Append-only validation evidence records the publisher signature, preflight result and read-back counts. The publication trigger additionally checks the exact archive SHA-256, signing-key fingerprint, owner approval reference and full expected counts.

The workflow runs a read-only `mode=dry_run` automatically on relevant pushes to `main` and also defaults to `dry_run` on manual dispatch. Dry-run downloads and authenticates both official archives, parses all 149 source files, converts the 66 WEBP books, builds the 1,189 chapter documents, evaluates rights/marker/versification preflight, checks production catalogue IDs and database capacity, and reports counts/estimates without issuing any D1 write. Its D1 client permits only single-statement `SELECT` and `EXPLAIN` queries; it rejects `PRAGMA`, DDL, writes and multi-statement SQL before sending a request. To publish, manually select `mode=publish` and also set `confirm_import=true`; only then does the job apply migration 0008 and insert the current signed, approved WEBP source snapshot. Both modes run in the one production GitHub environment and upload no artifacts. Source ZIPs and all text-bearing parsed/converted workspaces stay in the ephemeral runner and are removed when the job completes. Normal application deployments never run this import.


### Source-version pin

The latest approved WEBP archive pin is `b9d3c346ca744451a0061599d800125107ac5ffbfda0a45cbb3a068e3c00c003` (retrieved 26 December 2026; source Last-Modified 25 December 2026 23:21:27 UTC). The previously pinned 24 December snapshot is retained only as superseded provenance. The new archive has the same 66-book, 1,189-chapter and 31,103-address shape, with all 149 WEBP/KJV files passing the current parser and round-trip audit. The old raw archive was not retained, so no exact wording-equivalence claim is made; the importer stores the current publisher-signed package exactly as supplied.


### Chapter row size and source text uniqueness

The 1.8 MB chapter-row guard applies to the full `content_json` plus the separate `search_text` projection. Each verse projection stores only its source verse label, content state, annotation count and review flag. Exact Scripture wording is kept once in the ordered, source-preserving content-node tree in `content_json`; `search_text` is a separate projection for keyword search. The canonical USX source file remains the independent source-of-record copy in the same production D1. This avoids storing the chapter wording a second time inside the JSON metadata array while preserving every word, punctuation mark, marker, footnote and cross-reference.
