# Bible Study — Repository Instructions

These instructions apply to every contributor and coding agent working in this repository.

## Project purpose

Build a Scripture-centred study platform with traceable sources, clear distinctions between biblical text, historical evidence, scholarship and theological interpretation, and a maintainable application. Keep the first experience simple; introduce advanced capability only when it has a defined user outcome.

## Source of truth and working method

1. Read this file, the relevant project specification and decision records, then inspect the current branch, affected code, tests and workflow configuration before making changes.
2. Treat explicit owner decisions and approved architecture records as authoritative. Record material changes in `decisions/` rather than silently changing established direction.
3. Separate verified facts, assumptions, recommendations and unresolved questions. Check current primary documentation for version-sensitive APIs, platform behavior, licensing and security claims.
4. For substantial work, define the user outcome, non-goals, acceptance criteria, failure cases and verification before implementation. Keep small fixes small.
5. Reuse the existing implementation and dependencies where possible. Do not add services, packages, agent runtimes or abstractions without a concrete need and cost/maintenance justification.
6. Preserve the full diff for review. Never hide test failures, weaken security checks to make CI green, or report a check as passed unless its actual result was inspected.

## Project architecture

- Application: SvelteKit, Svelte 5, TypeScript and Vite.
- Runtime/adapter: Cloudflare Workers with the Cloudflare adapter.
- Structured metadata: Cloudflare D1 and Drizzle ORM; migrations and schema decisions are recorded in the project documentation.
- Engineering utilities and import validators: Python 3 standard library wherever practical.
- Tests: Vitest for application behavior; Python `unittest` for repository and import tooling; existing SQLite/D1 regression checks remain authoritative for their scope.
- Keep runtime features, import tooling and rights/publication governance separated. Do not make app code a shortcut around the import controls.

## Critical Scripture and infrastructure safeguards

These are hard project boundaries, not suggestions:

- **Do not enable Cloudflare R2**, create buckets, add R2 bindings or upload source artefacts unless the owner explicitly authorises that exact work.
- **Do not import, stage or publish real Bible wording** into D1, GitHub, CI artifacts or the application without separate authorisation and all rights/editorial gates. The dedicated source-audit workflow is permitted to parse the selected public WEBP/KJV archives in an ephemeral GitHub Actions runner workspace; it must retain no source wording and upload metadata-only reports.
- **App-only deployment to the existing production Worker** is authorized only by an owner-directed, validated merge to `main`, as documented in `docs/40-cloudflare-production-deployment.md`. Do not deploy from pull-request branches. This does not authorize D1 migrations, new Cloudflare resources, real-text import or publication; each remains separately gated.
- The sole `bible-study-production` D1 database contains catalogue/schema metadata only. Do not assume that permission to change application code grants permission to mutate live data.
- Translation rights remain review-required until documented approval is recorded. Source checksums, parser compatibility and technical validation do not establish copyright permission.
- Preserve the source-native versification labels, annotations, footnote-only anchors, structured content and provenance. Do not silently normalize, discard or fabricate source content.
- Never bypass the rights register, marker review, versification review, reviewer approval or publication state machine.
- Never put credentials, private source archives, licensed Scripture wording or private user study data in this public repository or public CI artifacts.
- The SQLite staging adapter is synthetic-only. Do not add a live D1/R2 mode to it.

## Implementation and verification

- Use the smallest relevant test first, then all affected checks and the production build.
- For a behavior fix, add a regression test where practical and demonstrate the unfixed failure before applying the fix.
- For application changes, run Svelte/TypeScript checks, Vitest and the production build. For Python tooling, run focused `unittest` coverage and the relevant validator. For schema changes, run the existing fresh-SQLite and D1 regression checks.
- Inspect CI against the exact commit. A local pass is not a hosted CI pass. Browser/device testing is only complete when performed against the actual target environment; clearly mark unavailable previews or physical-device checks as not run.
- Merge a validated pull request only when the owner has directed the implementation/continuation. A main merge authorizes only the app deployment described above. Do not enable new infrastructure, run migrations, or run a real import unless the owner explicitly authorizes that exact operation.
- Review security, accessibility, reliability, performance, cost, maintainability and migration/rollback effects proportionately to the change.

## ForgeKit skills

Use the project-pinned skills only when the task matches their purpose:

- `skills/research-and-documentation/SKILL.md` — current external facts, documentation and technical decisions.
- `skills/spec-driven-development/SKILL.md` — substantial features, migrations and architecture changes.
- `skills/debug-and-verify/SKILL.md` — failures, regressions and CI diagnosis.
- `skills/production-code-review/SKILL.md` — review before merge or release.
- `skills/threat-modeling/SKILL.md` — sensitive data, new trust boundaries and internet-exposed features.

Canonical skill files live in `skills/`; `.agents/skills/` and `.github/skills/` are byte-identical discovery mirrors. Do not edit mirrors independently. Run `python3 tools/validate_forgekit_adoption.py` after changing them.

ForgeKit adoption does not authorise installing third-party skills, scanners, MCP servers, CLIs or runtimes. Its independent adoption pilot and controlled cross-agent revalidation remain deferred unless the owner explicitly resumes them.

## Reporting

Separate work into: completed and verified; implemented but partially verified; blocked; and deferred. State the exact revision and checks run, link actual CI results, identify limitations, and never imply that documentation, file presence or a successful build proves live behavior.
