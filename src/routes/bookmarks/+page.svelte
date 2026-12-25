<script lang="ts">
  import { onMount } from 'svelte';
  import {
    BOOKMARKS_STORAGE_KEY, createBookmark, deleteBookmark, parseBookmarks,
    serializeBookmarks, updateBookmark, type ScriptureBookmark
  } from '$lib/bookmarks';

  let bookmarks = $state<ScriptureBookmark[]>([]);
  let ready = $state(false);
  let storageAvailable = $state(true);
  let search = $state('');
  let editingId = $state<string | null>(null);
  let reference = $state('');
  let label = $state('');
  let note = $state('');
  let error = $state('');

  onMount(() => {
    try { bookmarks = parseBookmarks(localStorage.getItem(BOOKMARKS_STORAGE_KEY)); }
    catch { storageAvailable = false; }
    ready = true;
  });

  const filtered = $derived(bookmarks.filter((item) => {
    const term = search.trim().toLowerCase();
    return !term || item.reference.toLowerCase().includes(term) ||
      item.label.toLowerCase().includes(term) || item.note.toLowerCase().includes(term);
  }));

  function persist(next: ScriptureBookmark[]) {
    try {
      localStorage.setItem(BOOKMARKS_STORAGE_KEY, serializeBookmarks(next));
      bookmarks = next; storageAvailable = true; error = ''; return true;
    } catch {
      storageAvailable = false; error = 'Your browser could not save this bookmark. Check available device storage.'; return false;
    }
  }

  function resetForm() { editingId = null; reference = ''; label = ''; note = ''; error = ''; }
  function save(event: SubmitEvent) {
    event.preventDefault();
    try {
      const next = editingId
        ? updateBookmark(bookmarks, editingId, { reference, label, note })
        : [createBookmark({ reference, label, note }), ...bookmarks];
      if (persist(next)) resetForm();
    } catch (cause) { error = cause instanceof Error ? cause.message : 'Unable to save bookmark.'; }
  }
  function edit(item: ScriptureBookmark) {
    editingId = item.id; reference = item.reference; label = item.label; note = item.note; error = '';
  }
  function remove(id: string) {
    if (persist(deleteBookmark(bookmarks, id)) && editingId === id) resetForm();
  }
</script>

<svelte:head>
  <title>My Bookmarks | Bible Study</title>
  <meta name="description" content="Save Scripture references privately in this browser." />
</svelte:head>

<div class="mx-auto max-w-5xl space-y-8 px-4 py-8 sm:px-6">
  <header class="flex flex-wrap items-end justify-between gap-4">
    <div>
      <a class="text-sm text-stone-500 hover:text-stone-900" href="/">← Overview</a>
      <p class="mt-5 text-xs font-semibold uppercase tracking-[0.2em] text-emerald-700">Personal library</p>
      <h1 class="mt-2 text-3xl font-semibold text-stone-900">Scripture bookmarks</h1>
      <p class="mt-2 text-sm text-stone-600">Keep important passages close for your next study.</p>
    </div>
    <a class="rounded-lg border border-stone-300 px-4 py-2 text-sm font-medium text-stone-700 hover:bg-stone-100" href="/bible">Browse Bible</a>
  </header>

  <aside class="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-950">
    <strong>Private to this device.</strong> Bookmarks stay in this browser and are not uploaded to the server or GitHub. References are free-form until the Scripture versification index is verified.
  </aside>

  {#if !ready}
    <p role="status" class="text-sm text-stone-500">Loading bookmarks…</p>
  {:else}
    <div class="grid gap-6 md:grid-cols-[minmax(0,0.85fr)_minmax(0,1.15fr)]">
      <section class="h-fit rounded-xl border border-stone-200 bg-white p-5">
        <h2 class="text-lg font-semibold text-stone-900">{editingId ? 'Edit bookmark' : 'Save a passage'}</h2>
        <form class="mt-4 space-y-4" onsubmit={save}>
          <div>
            <label class="mb-1 block text-sm font-medium text-stone-700" for="bookmark-reference">Scripture reference</label>
            <input class="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm" id="bookmark-reference" bind:value={reference} maxlength="160" required placeholder="e.g. John 1:1–5" />
          </div>
          <div>
            <label class="mb-1 block text-sm font-medium text-stone-700" for="bookmark-label">Label <span class="font-normal text-stone-400">(optional)</span></label>
            <input class="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm" id="bookmark-label" bind:value={label} maxlength="120" placeholder="The beginning" />
          </div>
          <div>
            <label class="mb-1 block text-sm font-medium text-stone-700" for="bookmark-note">Short note <span class="font-normal text-stone-400">(optional)</span></label>
            <textarea class="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm" id="bookmark-note" bind:value={note} maxlength="2000" rows="3" placeholder="Why this passage matters to you…"></textarea>
          </div>
          {#if error}<p class="text-sm text-red-700" role="alert">{error}</p>{/if}
          <div class="flex gap-2">
            <button class="rounded-lg bg-emerald-800 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50" type="submit" disabled={!storageAvailable}>{editingId ? 'Save changes' : 'Save bookmark'}</button>
            {#if editingId}<button class="rounded-lg border border-stone-300 px-4 py-2 text-sm" type="button" onclick={resetForm}>Cancel</button>{/if}
          </div>
        </form>
      </section>

      <section>
        <div class="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h2 class="text-lg font-semibold text-stone-900">Saved passages <span class="text-sm font-normal text-stone-500">({bookmarks.length})</span></h2>
          <input class="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm sm:w-52" aria-label="Search bookmarks" bind:value={search} placeholder="Search bookmarks…" />
        </div>
        {#if filtered.length}
          <ul class="space-y-3">
            {#each filtered as item (item.id)}
              <li class="rounded-xl border border-stone-200 bg-white p-4">
                <div class="flex flex-wrap items-start justify-between gap-3">
                  <div class="min-w-0">
                    <p class="font-semibold text-emerald-900">{item.reference}</p>
                    {#if item.label}<p class="mt-1 text-sm font-medium text-stone-800">{item.label}</p>{/if}
                    {#if item.note}<p class="mt-2 whitespace-pre-wrap text-sm text-stone-600">{item.note}</p>{/if}
                    <p class="mt-3 text-xs text-stone-400">Saved {new Date(item.createdAt).toLocaleDateString()}</p>
                  </div>
                  <div class="flex gap-3 text-sm">
                    <button class="text-stone-600 underline hover:text-stone-950" type="button" onclick={() => edit(item)}>Edit</button>
                    <button class="text-red-700 underline hover:text-red-900" type="button" onclick={() => remove(item.id)}>Delete</button>
                  </div>
                </div>
              </li>
            {/each}
          </ul>
        {:else}
          <div class="rounded-xl border border-dashed border-stone-300 p-8 text-center text-sm text-stone-500">{bookmarks.length ? 'No bookmarks match your search.' : 'No bookmarks yet. Save a passage to start your personal library.'}</div>
        {/if}
      </section>
    </div>
  {/if}
</div>
