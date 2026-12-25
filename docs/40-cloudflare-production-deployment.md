# 40. Cloudflare Production Deployment

## Status

- **Status:** D1 migration completed and validated; Worker deployment workflow prepared. No production Worker deployment performed.
- **Target:** The single intended production Worker, `bible-study-platform`. No dedicated Bible Study Worker has been deployed yet.
- **Runtime:** Cloudflare Workers with the SvelteKit Cloudflare adapter.
- **Database:** `bible-study-production` (`e28465a5-abd5-423f-bfa6-513792d1b229`) is the application D1 binding. It was populated from the legacy `bible-study-staging` database on 25 December 2026 and structurally validated. The legacy database remains temporarily available as a rollback copy and is not bound to the Worker.
- **Storage:** GitHub for public-safe project assets and browser-local storage for personal study data. No R2 or other object storage.

## Deployment workflow

The manual workflow is `.github/workflows/cloudflare-deploy.yml`.

1. It runs only through **workflow_dispatch**; pushes and pull requests never deploy.
2. It validates dependencies, Svelte/TypeScript checks, unit tests, the application build and Wrangler's deployment dry-run.
3. The normal Application validation workflow also runs `npx wrangler deploy --dry-run` after the build. Its path filters include application code, `wrangler.jsonc`, this deployment workflow and this runbook, so relevant pull requests and main pushes validate the Worker bundle without Cloudflare credentials or production changes.
4. The deployment job is skipped unless the workflow input `deploy_to_production` is explicitly set to `true`.
5. The deploy job targets the GitHub Environment named `production` and serializes production deployments.
6. It deploys the intended single Worker using `wrangler.jsonc`; it does not create another Worker, database, preview or staging environment.
7. D1 migrations are deliberately not run automatically. Database changes require a separately reviewed, explicit operation.

## One-time owner configuration

Before a real deployment is possible:

1. In GitHub repository Settings → Environments, create or inspect the single `production` environment. Add required reviewers if available on the repository plan; do not create preview/staging environments.
2. Add repository/environment secrets:
   - `CLOUDFLARE_API_TOKEN`: a narrowly scoped Cloudflare API token with permission to deploy this Worker.
   - `CLOUDFLARE_ACCOUNT_ID`: the Cloudflare account ID.
3. Confirm the Cloudflare account is eligible for the genuinely free, no-card service tier and that no paid add-on or card-required activation is needed.
4. Review the Worker name, compatibility date, D1 binding and migration state before authorizing deployment.

Never place tokens in repository files, workflow inputs, commits, issue comments or logs. Do not use Global API Keys.

## Explicit deployment gate

A normal manual run with `deploy_to_production=false` performs validation and dry-run only. A production deployment requires the owner to intentionally run the workflow with `deploy_to_production=true`, and any configured GitHub Environment approval must also be satisfied.

This repository change only prepares the workflow. It does not authorize or perform a production deployment.

## Operational safeguards

- One production Worker and one existing remote D1 database only.
- No staging/preview Worker, duplicate D1 database, R2 bucket or paid storage.
- No automatic D1 migration execution.
- Keep GitHub Actions permissions read-only unless a future reviewed requirement needs more.
- Use the workflow run SHA and Wrangler output as deployment evidence.
- For rollback, redeploy a previously reviewed commit through the same gated workflow; assess any schema compatibility separately before rollback.
- Inspect Worker logs and perform a basic application smoke check after an approved deployment.

## Known follow-up checks

- Confirm the repository's current Cloudflare account and API token permissions with the owner; credentials are intentionally not requested in chat.
- Verify whether GitHub Environment required reviewers are available for this repository's plan.
- Confirm a successful hosted Application validation run includes the Wrangler dry-run on the current `main` commit.
- Run the manual workflow with `deploy_to_production=false` once owner-side GitHub access is available to verify manual workflow wiring. Never set the input to `true` as part of validation.
- Document a tested smoke-check URL and rollback commit after the first approved deployment.
