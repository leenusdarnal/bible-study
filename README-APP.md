# Bible Study application foundation

This is the application layer for the Bible Study project.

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
- Reuse the existing D1 database and ID. Its legacy name, `bible-study-staging`, does not mean a staging environment should be created.
- GitHub is the canonical storage for public-safe project files, documentation, schemas, metadata, small static assets and synthetic fixtures.
- The repository is public: never commit secrets, private user data, original Bible archives or translation text without explicit public redistribution clearance.
- User-specific notes remain browser-local for now.
- R2, paid add-ons, paid plans and card-required trials are excluded.
- Local development and CI are allowed; CI uses synthetic fixtures and local databases.
- Production deployment requires explicit owner approval.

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

The dashboard and `/bible` catalogue are connected to the existing D1 canon. The Bible page supports searching the 66-book catalogue, filtering by testament, selecting a book and checking for verified chapter structure.

The `/library` route provides guest-local study notes with create, edit, search, delete, JSON export and validated import. Notes are stored in the current browser only; they are not encrypted, backed up remotely or synchronised across devices. Export a backup regularly.

Chapter navigation and verse text remain unavailable until a verified versification scheme and rights-cleared translation edition are approved for publication. Reading trackers, account features, reading plans, offline support and passage search remain future work.

## Storage and Scripture-content boundary

The application currently needs no object-storage service. Static application assets are served through the Worker assets configuration. User-local notes and preferences may use browser storage and must be described as device-local.

Do not put source archives, parsed Bible wording or licensed translation text in this public repository, public web assets or CI artifacts. Continue local conversion and synthetic-only CI. Do not import or publish real Scripture text until the rights, source, marker, versification and publication gates pass.

## Deployment

The Worker configuration is a starting point, not permission to deploy. Do not activate R2, create additional databases/environments, enter payment details or deploy production without explicit owner approval and confirmation that the selected service requires no payment card.
