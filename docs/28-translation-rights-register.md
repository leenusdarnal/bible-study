# 28. Translation Rights Register and Publication Gate

- **Status:** Machine-readable register and fail-closed validator implemented; WEBP, KJV, NIV and NKJV remain unapproved.
- **Date:** 25 December 2026
- **Related:** [Licensing and attribution](09-licensing-attribution.md), [Import staging and publication](27-scripture-import-staging-and-publication.md).

## 28.1 Purpose

The register separates source acquisition from permission to publish. A successful download, public source URL, parser round-trip or public-domain statement in one country does not establish worldwide permission to redistribute a complete digital translation.

## 28.2 Implemented files

- `data/rights/translation-rights-register.json` — per-edition source, evidence, territory, permissions and review status.
- `tools/validate_translation_rights.py` — standard-library validator and publication gate.
- `tests/rights/test_validate_translation_rights.py` — regression tests.

## 28.3 Fail-closed rules

An edition can pass a territory-specific publication check only when:
1. `rights_status` is `approved`;
2. the requested territory is explicitly listed;
3. display and caching permissions are explicitly true;
4. supporting evidence is recorded;
5. a named reviewer, review date and decision reference are present.

Redistribution, transformation and AI-use permissions are separate fields. They are not inferred from display permission. Conditional and unknown permissions never count as approval.

## 28.4 Run

```bash
python -m unittest discover -s tests/rights -v
python tools/validate_translation_rights.py data/rights/translation-rights-register.json
python tools/validate_translation_rights.py data/rights/translation-rights-register.json --territory IN
```

The WEBP and KJV records remain deliberately marked `review_required`, with no approved territories and unknown permissions. NIV and NKJV have now been added as explicit future candidates, also `review_required`, with no approved territories and unknown permissions. The candidate records document current publisher guidance but do not assert that a licence has been granted. This is not a legal determination. It is a safe representation of the current evidence gap. The validator is a policy gate, not legal advice or a substitute for review of the exact edition, rights holder, licence and intended uses.

## 28.5 NIV candidate — licensing route remains unresolved

The register records NIV only as a candidate. The current [Biblica permissions guidance](https://www.biblica.com/permissions/) states that full-Bible and complete-New-Testament licences are granted only to registered legal entities. It also describes an express-licensing route for qualifying non-commercial websites and mobile apps that have no sales, subscriptions, advertising or other monetisation and contain no AI/ML functionality; the listed routes are through ministry partners such as API.Bible (American Bible Society) and YouVersion. Those partners may have their own terms or fees.

Important constraints recorded for review:
- Biblica says it generally does not issue licences for products or software still in development.
- Biblica describes the partner express route as a possible route, not automatic permission.
- Its current guidance says digital Bible text is licensed for online display, not uncontrolled downloads or redistribution.
- Its limited-quotation guidance requires all conditions to be met, including no more than 500 verses, no complete book, less than 25% of the product's written content, and the correct acknowledgement. A complete Bible reader does not fit that limited-quotation route.
- Any AI/ML use involving Biblica content requires a licence expressly allowing that use. The project does not plan to add AI to its first release.

The official [Biblica permission request form](https://www.biblica.com/permission-request-form/) states that completing the form is not permission or approval. No NIV text may be imported or published until the exact current edition, applicant eligibility, partner arrangement, territories, display/cache limits and written terms are confirmed.

## 28.6 NKJV candidate — publisher permission required

The register records NKJV only as a candidate. [BibleGateway's NKJV version information](https://www.biblegateway.com/versions/New-King-James-Version-NKJV-Bible/) identifies Thomas Nelson as the publisher and reproduces the limited-quotation conditions: up to 500 verses, not a complete book, below the stated percentage threshold, and not used in a commentary or other biblical reference work.

A Bible study and reference platform must not assume it falls within that limited-use allowance. The [Thomas Nelson rights and licensing page](https://www.thomasnelson.com/about-us/subsidiary-rights/) describes a rights and licensing operation that handles electronic reproduction and application/smart-device licensing requests. It is a route for inquiry, not an approval for this project.

Before any NKJV import or display, obtain written permission for the precise edition and proposed app use, including territories, display, caching/offline behaviour, redistribution, transformation and any additional restrictions.

## 28.7 Current boundary

All four records remain unapproved. This change adds only rights metadata and regression tests: it does not change D1, enable R2, acquire or import translation text, create an account with a licensing partner, submit a permission request or publish any translation.
