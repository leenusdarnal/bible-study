# 28. Translation Rights Register and Publication Gate

- **Status:** WEBP unchanged-source public-domain use approved for worldwide app display and redistribution based on eBible.org's explicit public-domain statement and authenticated source package. KJV, NIV and NKJV remain unapproved.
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

### API.Bible route checked

API.Bible advertises a $0/month Starter plan for non-commercial apps, with 5,000 API calls per month and up to three eligible copyrighted Bible selections. However, its current [Bible catalogue](https://www.api.bible/bibles) lists the 2011 NIV edition (NIV11) as **Unique License**. API.Bible's [terms](https://www.api.bible/terms-and-conditions) define this as content requiring a direct end-user agreement with the IP holder and explicitly say API.Bible itself does not grant rights to that content. The generic Starter allowance therefore does not establish access to NIV11. A direct Biblica agreement and exact edition/territory terms remain necessary.

API.Bible's current documentation describes Starter express licensing for eligible copyrighted Bibles, but that is not a replacement for a direct unique licence. Confirm the selected edition's status and India availability inside the provider account before considering integration. Do not create an account, accept terms or publish NIV while this remains unresolved.

## 28.6 NKJV candidate — publisher permission required

The register records NKJV only as a candidate. [BibleGateway's NKJV version information](https://www.biblegateway.com/versions/New-King-James-Version-NKJV-Bible/) identifies Thomas Nelson as the publisher and reproduces the limited-quotation conditions: up to 500 verses, not a complete book, below the stated percentage threshold, and not used in a commentary or other biblical reference work.

A Bible study and reference platform must not assume it falls within that limited-use allowance. The [Thomas Nelson rights and licensing page](https://www.thomasnelson.com/about-us/subsidiary-rights/) describes a rights and licensing operation that handles electronic reproduction and application/smart-device licensing requests. It is a route for inquiry, not an approval for this project.

Before any NKJV import or display, obtain written permission for the precise edition and proposed app use, including territories, display, caching/offline behaviour, redistribution, transformation and any additional restrictions.

### Conditional API.Bible Starter route

The current [API.Bible Bible catalogue](https://www.api.bible/bibles) lists the New King James Version as **Standard License**. API.Bible's [express licensing guidance](https://care.api.bible/article/385-how-to-use-an-express-license) says eligible copyrighted Bibles may be selected on its free Starter plan for non-commercial use, up to three translations, at no additional licensing charge. That creates a potential path for NKJV, but it is conditional and has not been activated for this project.

The current provider terms impose all of the following:
- Starter is strictly non-commercial: no advertising, paid subscriptions, in-app purchases, sponsorship, or other revenue-generating use.
- Starter provides 5,000 API calls per month. It has no paid overage; requests fail after the allowance is used.
- NKJV specifically is available on Starter or Pro only if the app is non-commercial and the selected monthly end-user range does not exceed 5,000. Exceeding the limit requires stopping NKJV use or moving to the commercial plan and adding its commercial licence.
- The terms limit each individual/legal entity to one free-tier account or application; free usage cannot be aggregated across multiple accounts.
- A web app must implement the Fair Use Management System (FUMS), unless prohibited by applicable local law. FUMS records Bible/version/book/chapter/verse request usage and anonymous device/session identifiers; a logged-in user identifier is optional and must not contain personal identifiers (the JavaScript tracker hashes it).
- Starter apps must visibly link to API.Bible. Copyrighted Scripture needs the provider-required copyright information and citations. Content cannot be modified or sublicensed.
- If content is stored offline, it must be checked for changes at least every 30 days and must not be more than 30 days out of date. The provider may require removal within 24 hours after notice.

These requirements matter to the app's privacy promise, offline plan, typography/formatting choices, quota strategy and future monetisation. Before enabling NKJV, confirm actual availability for an India-based individual account, review and accept the current provider and translation terms yourself, and update the app's privacy notice to describe FUMS. The $0 Starter rate and a catalogue entry are not themselves a licence approval for this project.

## 28.7 Current boundary

All four records remain unapproved. The API.Bible route is documented only as a conditional candidate, not as access granted to this app. This change adds only rights metadata and documentation: it does not change D1, enable R2, acquire or import translation text, create an API.Bible or publisher account, accept terms, request a licence, submit a permission request or publish any translation.


## 28.8 WEBP approval — unchanged World English Bible Updated (Protestant Edition)

The project owner approved the exact WEBP Protestant Edition on 26 December 2026 after checking the publisher's copyright statement, FAQ and authenticated source package. The eBible.org copyright statement identifies the World English Bible Updated as Public Domain and explicitly permits copying, publication, redistribution and app/digital use. The current source archive is `engwebp_usfm.zip`, SHA-256 `b9d3c346ca744451a0061599d800125107ac5ffbfda0a45cbb3a068e3c00c003`; its GnuPG signature and signed SHA-256 member inventory were verified using the pinned World English Bible editors fingerprint `54D714D76956DA6673DC1EEA5F62009D93505F26`.

Approval is limited to this exact unchanged edition. Keep every source word and punctuation mark unchanged. Formatting into app structure is permitted by the publisher's FAQ, including retention of headings and footnotes. Do not paraphrase, correct, silently normalize punctuation, or mix in another translation. Retain the “World English Bible Updated” name and attribution only while the wording remains unchanged; any changed or adapted text must not be represented as the World English Bible. The approval covers India and worldwide distribution under the public-domain notice, subject to any applicable non-copyright laws. AI training/use is not approved by this project decision.

The source signature proves the identity and integrity of the acquired archive; it is distinct from the publisher's public-domain permission. The owner approval and published licence are recorded in the machine-readable rights entry. This is a project rights decision based on the publisher's express statement, not a legal opinion about other editions.

KJV remains separately blocked due to the UK Letters Patent/crown-territory restriction pending a country-specific publication policy. NIV and NKJV remain blocked pending the exact publisher/provider licence and terms. A free API plan or catalogue listing is not treated as a licence.


### Current source snapshot reconciliation — 26 December 2026

The current eBible.org `engwebp_usfm.zip` package was retrieved on 26 December 2026 and has HTTP Last-Modified `25 December 2026 23:21:27 UTC`. Its SHA-256 is `b9d3c346ca744451a0061599d800125107ac5ffbfda0a45cbb3a068e3c00c003`; its GnuPG signature and all 68 signed USFM member digests verify against the pinned eBible editors key. Metadata-only comparison with the previous 24 December snapshot found 64 of 68 USFM member hashes changed, but all 68 uncompressed byte sizes, the 42-marker source inventory, the 66-book/1,189-chapter/31,103-address totals and the source-native WEBP/KJV address differences remain unchanged. No files were added or removed. The previous raw archive was not retained for a word-level diff, so this record does not claim wording equivalence between the two snapshots. The project will import only the current publisher package, unchanged, and the importer/migration pin this exact SHA-256; the superseded archive hash remains recorded as historical provenance.
