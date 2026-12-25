# D1 staging-to-production migration

This runbook migrates the existing Cloudflare D1 database to its production-named replacement.

## Safety boundaries

- Source: `bible-study-staging` (`0d805b79-01c6-4789-ab5a-7efbbf93610f`).
- Target: `bible-study-production` (`e28465a5-abd5-423f-bfa6-513792d1b229`).
- The manually triggered GitHub Actions workflow exports the source, transfers the SQL dump through Cloudflare's temporary upload URL, verifies the upload ETag, and imports into the target.
- It does not alter or delete the source, change application configuration, deploy a Worker, or add a Cloudflare storage product.
- Never print or store the signed export/upload URLs, SQL dump, or credentials in logs or repository files.

## Run

1. Ensure the GitHub Actions secret `CLOUDFLARE_API_TOKEN` is an account token with D1 Edit permission and `CLOUDFLARE_ACCOUNT_ID` is set.
2. Run **Migrate Bible Study D1 database** from Actions, using this branch.
3. Enter `MIGRATE` exactly.
4. Review the job summary and verify the target database independently before changing `wrangler.jsonc`.

The workflow intentionally uses the existing deployment secrets. If the token is missing D1 Edit permission, it fails without changing the source database.

## Post-import verification

Compare source and target table names, row counts for every application table, trigger definitions, indexes, and foreign-key checks. The expected source inventory at preparation time was 23 application tables, 35 triggers, 66 `canon_books` rows, 66 `scriptural_works` rows, and empty translation/import tables. Re-check the source at migration time because the database may have changed.

Only after successful verification should a separate repository change update `wrangler.jsonc` to the production database ID. Production deployment and deletion of the old database require distinct explicit approvals.
