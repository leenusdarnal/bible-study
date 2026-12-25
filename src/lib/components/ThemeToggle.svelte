<script lang="ts">
  import { onMount } from 'svelte';
  import { resolveTheme, THEME_STORAGE_KEY, type ThemeMode } from '$lib/theme';

  let theme = $state<ThemeMode>('light');

  onMount(() => {
    let savedTheme: string | null = null;
    try {
      savedTheme = localStorage.getItem(THEME_STORAGE_KEY);
    } catch {
      // The current document theme remains available even when storage is blocked.
    }
    theme = resolveTheme(savedTheme, window.matchMedia('(prefers-color-scheme: dark)').matches);
    document.documentElement.dataset.theme = theme;
    updateThemeColor(theme);
  });

  function updateThemeColor(mode: ThemeMode) {
    const color = mode === 'dark' ? '#141b18' : '#f3f0e8';
    document.querySelectorAll('meta[name="theme-color"]').forEach((meta) => meta.setAttribute('content', color));
  }

  function toggleTheme() {
    theme = theme === 'dark' ? 'light' : 'dark';
    document.documentElement.dataset.theme = theme;
    updateThemeColor(theme);
    try {
      localStorage.setItem(THEME_STORAGE_KEY, theme);
    } catch {
      // Keep the selected mode for this page session if storage is unavailable.
    }
  }
</script>

<div class="theme-control">
  <button
    class="theme-toggle"
    type="button"
    aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
    aria-pressed={theme === 'dark'}
    title={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
    onclick={toggleTheme}
  >
    {#if theme === 'dark'}
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <circle cx="12" cy="12" r="3.8"></circle>
        <path d="M12 2v2M12 20v2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M2 12h2m16 0h2M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42"></path>
      </svg>
      <span>Dark</span>
    {:else}
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M20.2 15.2A8.5 8.5 0 0 1 8.8 3.8 8.7 8.7 0 1 0 20.2 15.2Z"></path>
      </svg>
      <span>Light</span>
    {/if}
  </button>
</div>

<style>
  .theme-control {
    position: fixed;
    right: max(18px, env(safe-area-inset-right));
    bottom: max(18px, env(safe-area-inset-bottom));
    z-index: 50;
    pointer-events: none;
  }

  .theme-toggle {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    min-height: 42px;
    padding: 0 13px;
    border: 1px solid var(--theme-control-border, #d8d4c8);
    border-radius: 999px;
    background: var(--theme-control-bg, #fbf9f2);
    color: var(--theme-control-fg, #35483b);
    box-shadow: 0 5px 20px #17251b1c;
    font: 650 11px/1 var(--font-sans, Arial, sans-serif);
    letter-spacing: .2px;
    cursor: pointer;
    pointer-events: auto;
    transition: background .18s ease, border-color .18s ease, transform .18s ease;
  }

  .theme-toggle:hover { transform: translateY(-2px); }
  .theme-toggle:focus-visible { outline: 3px solid #b78a54; outline-offset: 3px; }
  .theme-toggle svg { width: 17px; height: 17px; fill: none; stroke: currentColor; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }

  :global(:root[data-theme='dark']) .theme-toggle {
    --theme-control-bg: #27342e;
    --theme-control-border: #526358;
    --theme-control-fg: #f0eadb;
    box-shadow: 0 5px 20px #0008;
  }

  @media (prefers-reduced-motion: reduce) {
    .theme-toggle { transition: none; }
    .theme-toggle:hover { transform: none; }
  }
</style>
