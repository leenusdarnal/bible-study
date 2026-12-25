<script lang="ts">
  import { onMount } from 'svelte';

  let notesCount = $state<number | null>(null);
  let bookmarksCount = $state<number | null>(null);
  let storageAvailable = $state(true);

  onMount(() => {
    try {
      const notes = JSON.parse(localStorage.getItem('bible-study:study-notes:v1') ?? '[]');
      const bookmarks = JSON.parse(localStorage.getItem('bible-study:bookmarks:v1') ?? '[]');
      notesCount = Array.isArray(notes) ? notes.length : 0;
      bookmarksCount = Array.isArray(bookmarks) ? bookmarks.length : 0;
    } catch {
      storageAvailable = false;
      notesCount = null;
      bookmarksCount = null;
    }
  });
</script>

<svelte:head>
  <title>My Library | Bible Study</title>
  <meta name="description" content="Your private Bible study notes and Scripture bookmarks." />
</svelte:head>

<div class="mx-auto max-w-5xl space-y-8 px-4 py-8 sm:px-6">
  <header class="space-y-3">
    <a class="text-sm text-stone-500 hover:text-stone-900" href="/">← Overview</a>
    <p class="mt-5 text-xs font-semibold uppercase tracking-[0.2em] text-emerald-700">Personal workspace</p>
    <h1 class="text-3xl font-semibold text-stone-900">My library</h1>
    <p class="max-w-2xl text-sm leading-6 text-stone-600">A private place for the passages you save and the thoughts you record while studying Scripture.</p>
  </header>

  <aside class="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-950">
    <strong>Your study data stays on this device.</strong> Notes and bookmarks are stored in this browser only. They are not uploaded to the Bible Study server or GitHub. Clearing browser data may erase them, so keep a notes backup.
  </aside>

  {#if !storageAvailable}
    <p class="rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900" role="status">Browser storage could not be read. Your saved items may still be available in the individual sections.</p>
  {/if}

  <section class="grid gap-5 sm:grid-cols-2" aria-label="Personal study tools">
    <a href="/notes" class="group rounded-2xl border border-stone-200 bg-white p-6 transition hover:border-emerald-400 hover:shadow-sm">
      <div class="flex items-start justify-between gap-3">
        <span class="grid size-11 place-items-center rounded-xl bg-amber-50 text-xl text-amber-800" aria-hidden="true">✎</span>
        {#if notesCount !== null}<span class="text-sm text-stone-500">{notesCount} saved</span>{/if}
      </div>
      <h2 class="mt-5 text-xl font-semibold text-stone-900 group-hover:text-emerald-800">Study notes</h2>
      <p class="mt-2 text-sm leading-6 text-stone-600">Write personal reflections, organise thoughts, and export or restore a backup of your notes.</p>
      <span class="mt-5 inline-flex text-sm font-semibold text-emerald-800">Open study notes <span aria-hidden="true">→</span></span>
    </a>

    <a href="/bookmarks" class="group rounded-2xl border border-stone-200 bg-white p-6 transition hover:border-emerald-400 hover:shadow-sm">
      <div class="flex items-start justify-between gap-3">
        <span class="grid size-11 place-items-center rounded-xl bg-emerald-50 text-xl text-emerald-800" aria-hidden="true">☆</span>
        {#if bookmarksCount !== null}<span class="text-sm text-stone-500">{bookmarksCount} saved</span>{/if}
      </div>
      <h2 class="mt-5 text-xl font-semibold text-stone-900 group-hover:text-emerald-800">Scripture bookmarks</h2>
      <p class="mt-2 text-sm leading-6 text-stone-600">Save references with optional labels and notes so you can return to important passages.</p>
      <span class="mt-5 inline-flex text-sm font-semibold text-emerald-800">Open bookmarks <span aria-hidden="true">→</span></span>
    </a>
  </section>

  <section class="rounded-xl border border-stone-200 bg-stone-50 p-5">
    <h2 class="font-semibold text-stone-900">Coming as the Scripture foundation is verified</h2>
    <p class="mt-2 text-sm leading-6 text-stone-600">Verse highlights and reading progress need an approved chapter and verse identity scheme. Those tools will be added after the reference structure is reviewed, rather than storing highlights against unverified passage identifiers.</p>
    <a href="/bible" class="mt-4 inline-flex text-sm font-semibold text-emerald-800 hover:underline">Browse the Bible catalogue →</a>
  </section>
</div>
