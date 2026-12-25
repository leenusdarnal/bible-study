# 36. Free-Only Infrastructure and Single-Production Decision

- **Status:** Accepted
- **Date:** 25 December 2026
- **Scope:** Hosting, database, file storage, environments, CI and deployment for the Bible Study platform.
- **Supersedes:** Earlier architecture suggestions that assume R2, paid Cloudflare add-ons, preview/staging environments or multiple remote databases are available.

## Decision

The project must use services that are genuinely free for the required usage and do not require the owner to add payment-card details. A free allowance is not sufficient if activation requires a card or payment method.

There will be exactly one remote production environment. Do not create a remote staging, preview or duplicate production environment. Local development and CI are permitted; CI must use synthetic fixtures and disposable local databases only.

Production deployment, subscription activation, paid add-ons and card entry remain unauthorized by this decision. A one-time replacement of the legacy D1 resource was separately and explicitly authorized on 25 December 2026; this is not permission to create further databases or environments.

## Approved baseline

| Concern | Decision |
|---|---|
| Application | Existing SvelteKit application and Cloudflare Workers adapter |
| Production runtime | Cloudflare Workers Free only, provided the account can use it without adding payment details and usage remains within free limits |
| Production database | Use `bible-study-production` (`e28465a5-abd5-423f-bfa6-513792d1b229`) as the sole application database. The prior `bible-study-staging` database is retained temporarily as a verified migration source/rollback copy pending retirement. |
| ORM/schema | Drizzle and checked-in, versioned SQL migrations |
| Project file storage | Use the existing GitHub repository as the canonical, version-controlled store for public-safe source files, documentation, schemas, metadata, static assets and synthetic fixtures; keep large binaries out of Git where possible |
| User-local preferences/offline data | Browser storage where appropriate; clearly identify data as device-local and provide export where practical |
| CI | GitHub Actions with local SQLite/D1-compatible tests and synthetic fixtures |
| User-specific study data | Browser-local storage for now; no server-side personal-data storage until separately designed and approved |\n| File uploads/object storage | No external object storage for now; GitHub repository storage only for suitable, public-safe project files |
| Background jobs/cache/realtime | Defer until a concrete requirement exists and a no-card free option is verified |

D1 resource history: the original database `bible-study-staging` (ID `0d805b79-01c6-4789-ab5a-7efbbf93610f`) was replaced through a separately authorized export/import migration on 25 December 2026. The new `bible-study-production` database (ID `e28465a5-abd5-423f-bfa6-513792d1b229`) is the sole application binding. The old database is retained temporarily as a rollback source and is not referenced by the application. Do not create further remote databases or environments.

## Explicit exclusions

- Cloudflare R2: excluded because activation requires a subscription/payment setup that the owner does not want to complete.
- Paid Workers plans, paid add-ons, paid storage, paid databases and paid third-party services.
- Any provider workflow that asks for a payment card, even if it advertises a free trial or free allowance.
- Remote staging, preview or development environments.
- Extra D1 databases, buckets, Workers or duplicate production resources without a separately approved need.
- Committing private user data, credentials, tokens, personal information or other secrets to GitHub.\n- Committing original Bible source archives, parsed source archives or translation text to this public repository unless the exact edition and redistribution rights have been explicitly cleared for public distribution.\n- Treating GitHub as a private file store: this repository is public, and every committed file must be assumed publicly accessible.
- Real Scripture import or publication while translation rights, source verification, marker review and versification approval remain unresolved.

## Scripture data handling without object storage

The absence of R2 does not justify weakening content controls.

- Keep source archives and parsed Scripture artefacts out of Git, public CI artifacts and public web assets.
- Continue archive inspection and conversion locally with the existing deterministic tooling.
- CI may use synthetic fixtures only and must emit metadata-only reports.
- Do not add real verse wording to D1 or browser assets until the translation edition has passed the rights, source, marker, versification and publication gates.
- Do not treat browser storage as authoritative storage for Scripture editions or shared content.
- If a future feature genuinely requires file uploads, pause and compare only providers that demonstrably meet the no-card and free-only requirements before implementation.

## Cost and quota safeguards

- Verify current plan eligibility and quotas from official provider documentation before enabling a service or designing around a limit.
- Do not enable a paid feature, paid usage tier, trial or subscription.
- Add no-card/free-tier assumptions to deployment documentation and CI checks where practical.
- Prefer bounded queries, pagination, caching of public catalogue responses and small static assets.
- Avoid introducing services that add operational complexity without a user-visible requirement.
- If a quota is exhausted, fail safely and explain the limit; never silently upgrade or move to a paid service.

## Deployment gate

Production deployment remains a separate action and requires explicit owner approval. Before asking for approval, provide:
1. exact service and plan;
2. confirmation that no card/payment method is required for activation;
3. current free quota and likely usage;
4. exact resources and changes to be made;
5. rollback procedure and data-impact statement.

If any part is unclear or requires a payment method, stop and do not proceed.

## Implementation consequences

1. Keep the application bound only to `bible-study-production`; retire the legacy source database after the post-migration hold is complete.
2. Use GitHub as the canonical store for public-safe project files; keep R2 and other object storage out of the near-term roadmap. Preserve the import pipeline's storage and rights gates so real imports remain blocked.
3. Keep the Worker deployment workflow manual and approval-gated; do not deploy automatically on pushes.
4. Continue building and validating the reader/catalogue, accessible UI, local study features and synthetic import tooling.
5. Track free-tier quota verification as a release prerequisite, not as permission to activate paid services.

## Acceptance criteria

- No repository workflow creates a remote staging environment or a second D1 database.
- GitHub is the canonical version-controlled store for public-safe project files; no required feature depends on R2, paid storage or payment-card activation.\n- No secrets, private user data or uncleared Scripture text are committed to the public repository.
- CI uses synthetic content and does not publish real Scripture text or import artefacts.
- The production binding points to `bible-study-production`; no additional remote database or environment may be created without separate approval.
- No production deployment occurs without explicit approval.
- Any service with uncertain card requirements is excluded until verified.
