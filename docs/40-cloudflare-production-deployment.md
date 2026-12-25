# 40. Cloudflare Production Deployment

## Status

- **Status:** Production Worker deployed and serving the application. Automatic deployment after successful validation of every push to `main` is enabled and verified; the latest deployment after PR #47 passed the production homepage smoke test.
- **Target:** The single production Worker, `bible-study`, at [https://bible-study.leenusdarnal.workers.dev](https://bible-study.leenusdarnal.workers.dev). The older `bible-study-platform` Worker is retained temporarily as a rollback fallback.
- **Runtime:** Cloudflare Workers. Do not activate a paid plan, subscription or payment method to maintain this deployment.
- **Database:** `bible-study-production` (`e28465a5-abd5-423f-bfa6-513792d1b229`) is the sole application D1 binding. It was imported and structurally validated on 25 December 2026; the legacy database was deleted after verification.
- **Storage:** GitHub for public-safe project assets and browser-local storage for personal study data. No R2 or other object storage.
- **Deployment evidence:** Production deployment run [#51796390821](https://github.com/leenusdarnal/bible-study/actions/runs/51796390821) succeeded, and the renamed `bible-study` URL was verified in a browser. The editorial redesign and global theme changes were subsequently merged to `main`; this workflow change makes those and all future main commits deploy automatically after validation.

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

The automatic deployment pipeline is `.github/workflows/application-validation.yml`.

1. Pull requests run validation only. They do not receive Cloudflare credentials and cannot deploy.
2. Every push to `main` runs the complete quality gate, regardless of which files changed: ForgeKit and chapter-index validators, Svelte/TypeScript checks, unit tests, production build and Wrangler dry-run.
3. After validation succeeds, the workflow uploads the exact Cloudflare build output as a short-lived GitHub Actions artifact.
4. A separate deploy job downloads that exact artifact and deploys it to the single production Worker. The deploy job uses the GitHub Environment `production` and the environment secrets `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`.
5. The deployment is serialized and finishes with an HTTP smoke test of `https://bible-study.leenusdarnal.workers.dev`. The workflow fails if the homepage does not respond or the expected app title is absent.
6. Pull-request validation remains credential-free. The automatic deploy job only runs for a push to `refs/heads/main`.
7. The manual workflow `.github/workflows/cloudflare-deploy.yml` remains available as a recovery/redeploy path; its explicit `deploy_to_production=true` input is still required.
8. D1 migrations are deliberately not run automatically. Database changes require a separately reviewed, explicit operation.

## One-time owner configuration

Before a real deployment is possible:

1. Keep exactly one GitHub Environment named `production`.
   - Restrict deployment branches/tags to `main` only.
   - Do not add required manual reviewers to this environment: automatic deployment after a successful main merge must not pause for a second approval. Pull requests are already prevented from deploying by the workflow condition.
   - Do not create preview/staging environments.
2. Keep these secrets scoped to the `production` environment:
   - `CLOUDFLARE_API_TOKEN`: narrowly scoped to deploy this Worker.
   - `CLOUDFLARE_ACCOUNT_ID`: the Cloudflare account ID.
3. The existing production workflow has successfully used these credentials. Never print, commit or request their values in chat.
4. Do not activate a paid plan, trial, subscription or card-required feature to deploy. If Cloudflare blocks deployment behind a paid activation, stop and report the blocker.
5. Review the Worker name, compatibility date, D1 binding and migration state when changing deployment configuration.

Never place tokens in repository files, workflow inputs, commits, issue comments or logs. Do not use Global API Keys.

## Explicit deployment gate

For normal development, merging a validated pull request to `main` is the authorization to deploy that merged application version to the existing production Worker. No deployment is attempted from a pull-request branch. The manual fallback still requires `deploy_to_production=true`.

This automation deploys application code only. It never applies D1 migrations, imports Bible text, creates resources or changes billing.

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

- Continue monitoring the automatic `Application validation and production deployment` workflow and its production homepage smoke-test step after every merge.
- Confirm the `production` Environment permits unattended deployments from `main` and that the environment-scoped secrets remain available.
- Monitor Worker requests/CPU and D1 rows read/written/storage against free limits; pause work rather than enabling paid services if limits are reached.
- Keep the previous Worker only until the renamed production deployment has been stable; then consider retirement in a separate explicitly validated change.
- Verify rollback by redeploying a previously reviewed commit through the manual workflow; assess schema compatibility separately.
