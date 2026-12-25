# 40. Cloudflare Production Deployment

## Status

- **Status:** D1 migration completed and validated; Worker deployment workflow prepared. No production Worker deployment performed.
- **Target:** The single intended production Worker, `bible-study-platform`. No dedicated Bible Study Worker has been deployed yet.
- **Runtime:** Cloudflare Workers Free, subject to confirming the connected account remains on the genuinely free tier and no payment method or paid activation is required.
- **Database:** `bible-study-production` (`e28465a5-abd5-423f-bfa6-513792d1b229`) is the application D1 binding. It was populated from the legacy `bible-study-staging` database on 25 December 2026 and structurally validated. The legacy database was deleted after verification; only `bible-study-production` remains as the application's D1 database.
- **Storage:** GitHub for public-safe project assets and browser-local storage for personal study data. No R2 or other object storage.
- **Deployment evidence:** PR #15's hosted Application validation passed the Svelte/TypeScript checks, tests, production build and Wrangler dry-run. The post-migration main-branch validation also passed these checks. This validates the bundle/configuration only; it is not a production deployment or a runtime smoke test.

## Verified free-tier budget — checked 25 December 2026

Cloudflare's Workers product page advertises free signup without a credit card. Its current Workers Free limits include:

| Resource | Workers Free limit |
|---|---:|
| Worker requests | 100,000 per day across Worker scripts in the account |
| CPU time | 10 ms per HTTP request |
| Memory | 128 MB |
| D1 rows read | 5 million per day |
| D1 rows written | 100,000 per day |
| D1 storage | 5 GB total |

Cloudflare's D1 pricing page states that the Workers Free plan includes D1 at no charge within these limits. Daily free allowances reset at 00:00 UTC. Exceeding a free limit must be treated as a service-capacity blocker: do not upgrade, subscribe, enable a paid feature or add a payment method to recover service.

**Usage forecast limitation:** The Worker has not been deployed, so this project has no production request or D1 row-usage telemetry. Do not claim that a future audience or workload is guaranteed to fit the free limits. Start with a low-traffic pilot only after approval, monitor usage, and pause or reduce usage before any paid-tier prompt.

Official references:
- [Cloudflare Workers product page — free start without a credit card](https://www.cloudflare.com/products/workers/)
- [Workers platform limits](https://developers.cloudflare.com/workers/platform/limits/)
- [D1 pricing and free allowances](https://developers.cloudflare.com/d1/platform/pricing/)

These are published service limits, not confirmation of the connected account's billing state. Check the actual Cloudflare dashboard before the first deployment.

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

1. In GitHub repository Settings → Environments, configure exactly one environment named `production`.
   - Add at least one required reviewer.
   - Restrict deployment branches/tags to `main` only.
   - Keep environment protection enabled; do not create preview/staging environments.
   - GitHub documents required reviewers and deployment-branch restrictions as available for public repositories on GitHub Free, Pro and Team. This repository is public.
2. Add the following as secrets scoped to the `production` environment:
   - `CLOUDFLARE_API_TOKEN`: a narrowly scoped Cloudflare API token with permission to deploy this Worker.
   - `CLOUDFLARE_ACCOUNT_ID`: the Cloudflare account ID.
3. In the Cloudflare dashboard, confirm the account can deploy using Workers Free without entering or adding a payment method. Decline any paid-plan, trial, subscription or card-required prompt.
4. Review the Worker name, compatibility date, D1 binding and migration state before authorizing deployment.

Never place tokens in repository files, workflow inputs, commits, issue comments or logs. Do not use Global API Keys.

## Explicit deployment gate

A normal manual run with `deploy_to_production=false` performs validation and dry-run only. A production deployment requires the owner to intentionally run the workflow with `deploy_to_production=true`, and the required reviewer approval configured on the `production` environment must also be satisfied.

This repository change only documents the free-tier budget and owner-side protection settings. It does not authorize or perform a production deployment.

## Operational safeguards

- One production Worker and one application D1 database only.
- No staging/preview Worker, duplicate D1 database, R2 bucket or paid storage.
- No automatic D1 migration execution.
- Keep GitHub Actions permissions read-only unless a future reviewed requirement needs more.
- Use the workflow run SHA and Wrangler output as deployment evidence.
- Monitor Worker requests/CPU and D1 rows read/written/storage against the free limits; do not silently move to a paid tier.
- For rollback, redeploy a previously reviewed commit through the same gated workflow; assess any schema compatibility separately before rollback.
- Inspect Worker logs and perform a basic application smoke check after an approved deployment.

## Known follow-up checks

- Confirm the actual Cloudflare account billing/plan state and narrowly scoped API token permissions; credentials are intentionally not requested in chat.
- Configure and verify the single `production` GitHub Environment with required reviewer(s), `main`-only deployment branch rules and environment-scoped secrets.
- Confirm a successful hosted Application validation run includes the Wrangler dry-run on the current `main` commit.
- Run the manual workflow with `deploy_to_production=false` to verify manual workflow wiring. Never set the input to `true` as part of validation.
- Record baseline Worker and D1 usage during the approved pilot.
- Document a tested smoke-check URL and rollback commit after the first approved deployment.
