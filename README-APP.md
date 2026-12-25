# Bible Study application foundation

This is the initial application layer for the Bible Study project.

## Stack

- SvelteKit 2 and Svelte 5
- TypeScript
- Cloudflare Workers via `@sveltejs/adapter-cloudflare`
- The existing Cloudflare D1 database as the only remote database
- Drizzle ORM (database integration to follow)
- Vitest

## Infrastructure constraints

Follow [the free-only, single-production decision](docs/36-free-only-single-production-decision.md):

- Use only services that are free for the required usage and do not require payment-card details.
- Exactly one remote production environment; no staging or preview environment.
- Use `bible-study-production` (`e28465a5-abd5-423f-bfa6-513792d1b229`) as the sole application D1 database. The legacy `bible-study-staging` database was deleted after the migration was verified on 25 December 2026.
- GitHub is the canonical storage for public-safe project files, documentation, schemas, metadata, small static assets and synthetic fixtures.\n- The repository is public: never commit secrets, private user data, original Bible archives or translation text without explicit public redistribution clearance.\n- User-specific notes, highlights and preferences remain browser-local for now.\n- R2, paid add-ons, paid plans and card-required trials are excluded.
- Local development and CI are allowed. Application tests use synthetic fixtures and local databases; the separate source-audit workflow downloads official archives into an ephemeral runner workspace and publishes metadata-only reports.
- Merging a validated pull request to `main` authorizes deployment of that application build to the existing production Worker. Database migrations and real Scripture import/publication remain separate, explicitly gated operations.

## Local development

```sh
npm install
npm run dev
```

Type-check and build:

```sh
npm run check
npm run build
```

## Current implementation

The production dashboard and `/bible` catalogue are connected to the sole D1 canon. The Bible page supports searching the 66-book catalogue, filtering by testament and selecting a book. The chapter reader route remains a clearly labelled metadata preview, not an approved Bible text reader.

Chapter navigation and verse text are intentionally unavailable until a verified versification scheme and rights-cleared translation edition are approved for publication. Account features, personal library, reading plans, offline support and passage search remain future work.

## Storage and Scripture-content boundary

The application currently needs no object-storage service. Static application assets are served through the Worker assets configuration. User-local preferences may use browser storage where appropriate and must be described as device-local.

Do not put source archives, parsed Bible wording or licensed translation text in this public repository, public web assets or CI artifacts. Continue local conversion and synthetic-only CI. Do not import or publish real Scripture text until the rights, source, marker, versification and publication gates pass.

## Deployment

The production Worker is deployed at `https://bible-study.leenusdarnal.workers.dev`. Do not activate R2, create additional databases/environments, enter payment details or add paid services. The application deployment workflow validates every `main` commit and deploys only the validated artifact to this single production Worker; it never applies D1 migrations or imports Scripture.
