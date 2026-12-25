# 35. ForgeKit Engineering Workflow Adoption

- **Status:** adopted as the repository's engineering operating standard.
- **Adopted:** 25 December 2026.
- **Upstream:** [leenusdarnal/ForgeKit](https://github.com/leenusdarnal/ForgeKit)
- **Pinned source commit:** `beeefcb3349506c6de33624fb88b0365042e92c38bf9c0edbfc7a95c51963e89` (ForgeKit `main`, commit subject: `fix: avoid opacity animation reducing text contrast (#175)`).
- **License:** MIT; the upstream notice is retained at [`third_party/forgekit/LICENSE`](../third_party/forgekit/LICENSE).

## Decision

Adopt ForgeKit's guide-first engineering method and five reusable skills, without importing the whole ForgeKit product, documentation site, runtime, scanners or third-party integrations. Bible Study remains governed by its own approved specifications, architecture decisions, Scripture rights register, import controls and owner decisions.

## Adopted skills

The upstream skill documents are retained unchanged in the canonical `skills/` directory and mirrored byte-for-byte for native agent discovery.

| Skill | Use |
|---|---|
| Research and Documentation | Verify current official sources, versions, licensing and technical claims before consequential choices. |
| Spec-Driven Development | Define outcomes, non-goals, acceptance criteria and testable implementation slices for substantial work. |
| Debug and Verify | Diagnose the first meaningful failure, fix root causes and verify the original failure again. |
| Production Code Review | Review security, correctness, data integrity, reliability, accessibility, performance, maintainability and release risk. |
| Threat Modeling | Map assets, actors, trust boundaries, credible threats, mitigations and verification. |

Locations:
- Canonical source: `skills/<skill-name>/SKILL.md`.
- Codex/agent mirror: `.agents/skills/<skill-name>/SKILL.md`.
- GitHub Copilot mirror: `.github/skills/<skill-name>/SKILL.md`.

`tools/forgekit-skills.json` pins the exact upstream commit and source blob identifiers. `tools/validate_forgekit_adoption.py` verifies the canonical source files against that pin and checks both native mirrors for byte parity. The application validation workflow runs this validator and its unit tests; no network lookup is required in CI.

## Bible Study-specific precedence

ForgeKit is a reusable process, not authority to alter the product. The repository's `AGENTS.md`, approved project specifications and decision records extend the generic skills with these non-negotiable boundaries:

- No R2 enablement, bucket creation, R2 binding or source upload without explicit owner authorisation.
- No real Bible text import, D1/R2 staging or publication without separate authorisation and completed rights, source, marker, versification, review and publication gates.
- No Worker deployment or public release without explicit owner authorisation.
- Translation rights marked review-required remain blocked. Technical validation is not rights approval.
- Synthetic-only staging tests and metadata-only reports remain the permitted default. Real Scripture wording must not enter public repository files or CI artifacts.
- Existing database schema and catalogue metadata do not grant blanket permission for live data mutations.

When generic ForgeKit advice and a project-specific approved decision differ, follow the project decision and record any proposed change through the normal review process.

## Operating rules

1. Read current code, project documentation, existing decisions and tests before editing.
2. Research version-sensitive facts from primary sources and keep uncertainty visible.
3. Specify and implement only the smallest coherent scope; avoid speculative abstractions and unnecessary dependencies.
4. Add or update tests for meaningful behavior, invalid input, boundary conditions and failure handling.
5. Preserve CI gates. Do not suppress, skip or weaken checks merely to obtain a green run.
6. Inspect the complete diff and actual hosted CI results before reporting a change as verified.
7. Distinguish local checks, hosted CI, browser validation, deployment and real-data validation; none implies another.
8. Require explicit owner authorisation for destructive, costly, externally visible, infrastructure-changing or real-data operations.

## Deliberate exclusions

This adoption does not:
- install the ForgeKit repository or a new agent runtime as a dependency;
- copy ForgeKit's entire documentation corpus or website into Bible Study;
- add scanners, external skill managers, MCP servers or third-party CLIs;
- run the ForgeKit independent developer adoption pilot or cross-agent skill revalidation, both of which remain deferred;
- approve R2, real-text ingestion, deployment or publication.

## Updating ForgeKit

Update only when a newer upstream skill materially improves the project workflow. Review the upstream diff and license, pin a specific commit, update canonical skill copies and both mirrors together, update the manifest and this record, then run the validator, unit tests and full relevant CI. Never pull `main` dynamically during a build.
