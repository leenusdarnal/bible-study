# Bible Study UI Redesign — Design Brief

## Intent
Make Bible Study feel like one polished, calm, responsive study workspace rather than separate pages with unrelated layouts. The interface should help a person move naturally between Scripture discovery, reading, searching and private study.

## Goals
- A consistent navigation and page frame across Home, Bible, Search, Notes, Bookmarks and My Library.
- A strong reading-first visual hierarchy with legible typography, generous but efficient spacing, restrained colour and clear actions.
- Responsive desktop, tablet and mobile experiences, including safe-area-aware mobile navigation.
- Light and dark themes that remain consistent across all routes and form states.
- Accessible keyboard navigation, visible focus, semantic landmarks and reduced-motion support.
- Keep the existing editorial visual identity: forest green, warm paper, sage, restrained brass and serif display/reading type.
- Preserve current functionality, local-only personal data and existing catalogue/search behavior.

## Non-goals
- No new Bible text or translation imports.
- No chapter/verse navigation assumptions, reading-progress feature or theological content changes.
- No user accounts, analytics, cloud sync or server-side personal data.
- No paid assets, paid services, new UI frameworks or heavyweight animation libraries.
- No redesign that hides primary navigation or makes the reading area smaller on mobile.

## Approaches considered
1. **Shared app shell and design tokens (recommended):** establish one responsive navigation/frame and consistent page primitives, then migrate pages in small groups. Lowest risk, reuses current SvelteKit/Tailwind stack and keeps existing page behavior.
2. Rewrite every route at once: visually broad but high regression risk and difficult to validate.
3. Add a new UI framework/component library: unnecessary dependencies, bundle weight and styling conflicts.

## Chosen direction
Use the shared shell and design tokens. Preserve the current forest-and-paper editorial identity but refine it into a contemporary reading workspace: clear navigation, stronger typographic scale, calmer surfaces, more consistent forms/cards, and deliberate mobile behavior. Use Tailwind utilities for new component structure where practical; retain the existing global stylesheet for shared tokens and legacy route-specific styling while migrating.

## Constraints
- SvelteKit 2 / Svelte 5 / TypeScript / Tailwind CSS 4.
- Do not add runtime dependencies.
- Notes and bookmarks remain in browser localStorage only.
- Keep persistent light/dark mode and respect reduced motion.
- All implementation is through feature branches and PRs; merge only after required CI passes. Each merge triggers the existing Cloudflare production workflow.
- No production deployment action outside the existing post-merge workflow.
