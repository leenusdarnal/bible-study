<script lang="ts">
  import '../app.css';
  import ThemeToggle from '$lib/components/ThemeToggle.svelte';
  import WorkspaceNav from '$lib/components/WorkspaceNav.svelte';

  let { children } = $props();
</script>

<WorkspaceNav />
{@render children()}
<ThemeToggle />
