# 37. Personal Library — Local-First Implementation

- **Status:** Implemented in application branch; hosted validation pending.
- **Scope:** Guest notes in browser storage with portable JSON backup.
- **Related:** [Data model](04-data-model.md), [Database schema](11-database-schema.md), [Free-only infrastructure decision](36-free-only-single-production-decision.md).

## Delivered slice

The `/library` route provides:
- Create, edit, search and delete personal study notes.
- Browser-local persistence under a versioned storage key.
- Versioned JSON export and validated import.
- Import merge by stable note ID; a newer local edit is not replaced by an older backup.
- Explicit UI copy that notes remain on the current browser/device and are not cloud-synced.
- No registration, external storage, network calls, new package or Bible text dependency.

## Data and safety boundaries

- The repository is public; no user notes or exports are committed.
- Notes are local browser data only. Clearing browser data or changing browsers/devices can remove access; users should export backups.
- Import rejects unsupported formats, duplicate IDs, oversized payloads and malformed note records.
- This is not account sync or encrypted storage. Do not describe it as either.
- No personal data is written to D1, R2, GitHub or CI artifacts.

## Verification still required

- Hosted CI for the exact implementation commit.
- Browser persistence, export/import and responsive accessibility checks in a real browser.
- Cross-browser and private-browsing storage behavior.
- No production deployment is included or authorised by this change.
