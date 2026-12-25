# Bible Study UI Redesign — Phase 1 Implementation Plan

> **For agentic workers:** Use the existing SvelteKit, TypeScript and Tailwind CSS 4 stack. Complete the shared shell first, then migrate route groups in follow-up PRs.

**Goal:** Establish a consistent, accessible responsive workspace frame and design tokens without changing route behavior.

**Architecture:** Keep the route content intact. Introduce shared navigation/page-frame components and design tokens in the existing app stylesheet, then mount them through the root layout. Use current Svelte 5 patterns and no new runtime packages.

**Tech Stack:** SvelteKit 2, Svelte 5, TypeScript, Tailwind CSS 4, existing Vitest and GitHub Actions.

**Spec:** `docs/design/bible-study-ui-redesign.md`

## Global Constraints
- No new runtime dependencies.
- Notes/bookmarks stay browser-local.
- Preserve current light/dark theme behavior.
- Preserve existing route URLs, forms, search and catalogue interactions.
- Use semantic landmarks, visible focus, keyboard-accessible links and controls.
- Respect `prefers-reduced-motion`.
- No deployment except automatic workflow after merge.

## Review Focus
- Mobile viewport at 320px and safe-area insets.
- Dark mode contrast and surfaces across shared navigation.
- Keyboard focus order and skip-link target.
- Existing route-specific navigation does not become duplicated or inaccessible.
- No content layout overlap when the fixed theme toggle is present.

---

### Task 1: Shared workspace navigation

**Files:**
- Create: `src/lib/components/WorkspaceNav.svelte`
- Modify: `src/routes/+layout.svelte`
- Test: `src/lib/components/WorkspaceNav.test.ts` (only if a testable pure helper is introduced; otherwise verify with Svelte check and browser audit)

Steps:
- Inspect route structures and choose responsive desktop rail/mobile navigation that does not obscure route content.
- Implement links to Home, Bible, Search, Notes, Bookmarks and My Library; indicate active route from the current URL.
- Add accessible labels, `aria-current`, keyboard focus, and safe-area spacing.
- Mount navigation once from the root layout.
- Run `npm run check`, `npm test`, and `npm run build`.

### Task 2: Shared design tokens and interaction polish

**Files:**
- Modify: `src/app.css`
- Modify: `src/lib/components/ThemeToggle.svelte` only if required by the new frame.

Steps:
- Define consistent semantic tokens for canvas, surfaces, borders, text, accent and navigation in light and dark themes.
- Style shared navigation, focus states, controls, and responsive breakpoints.
- Add reduced-motion overrides.
- Ensure theme control remains accessible and does not overlap mobile navigation.
- Run `npm run check`, `npm test`, and `npm run build`.

### Task 3: Visual verification

- Use the connected browser to inspect Home, Bible, Search, Notes, Bookmarks and My Library at desktop and mobile sizes.
- Verify links, page content, dark/light mode, keyboard navigation and horizontal overflow.
- Fix any critical/important defects before opening the PR.

## Follow-up phases
- Phase 2: Home and Bible catalogue/reader page visual hierarchy.
- Phase 3: Search, Notes, Bookmarks and My Library consistency.
- Phase 4: Accessibility, responsive and performance polish.
