<script lang="ts">
  import { page } from '$app/state';

  const items = [
    { href: '/', label: 'Home', short: 'Home', icon: '⌂' },
    { href: '/bible', label: 'Explore Scripture', short: 'Bible', icon: '✧' },
    { href: '/search', label: 'Search everything', short: 'Search', icon: '⌕' },
    { href: '/notes', label: 'Study notes', short: 'Notes', icon: '▤' },
    { href: '/bookmarks', label: 'Bookmarks', short: 'Saved', icon: '◇' },
    { href: '/library', label: 'My library', short: 'Library', icon: '▣' }
  ];

  function isActive(href: string) {
    return href === '/' ? page.url.pathname === '/' : page.url.pathname.startsWith(href);
  }
</script>

<header class="workspace-nav">
  <a class="workspace-brand" href="/" aria-label="Bible Study home">
    <span class="workspace-brand-mark" aria-hidden="true">✧</span>
    <span><strong>Bible Study</strong><small>READ · TRACE · UNDERSTAND</small></span>
  </a>
  <nav aria-label="Workspace navigation">
    {#each items as item}
      <a
        href={item.href}
        class:active={isActive(item.href)}
        aria-current={isActive(item.href) ? 'page' : undefined}
        aria-label={item.label}
      >
        <span class="workspace-nav-icon" aria-hidden="true">{item.icon}</span>
        <span class="workspace-nav-label">{item.short}</span>
      </a>
    {/each}
  </nav>
  <span class="workspace-privacy"><i aria-hidden="true"></i> PRIVATE BY DESIGN</span>
</header>
