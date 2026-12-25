<script lang="ts">
  import { onMount } from 'svelte';
  import { readInitialSearch } from '$lib/global-search';
  import { readPrefilledReference } from '$lib/reference-prefill';
  import {
    BOOKMARKS_STORAGE_KEY, createBookmark, deleteBookmark, parseBookmarks,
    serializeBookmarks, updateBookmark, parseBookmarksBackup, serializeBookmarksBackup,
    MAX_BOOKMARK_BACKUP_LENGTH, type ScriptureBookmark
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
  let backupMessage = $state('');
  let importInput: HTMLInputElement;

  onMount(() => {
    try { bookmarks = parseBookmarks(localStorage.getItem(BOOKMARKS_STORAGE_KEY)); }
    catch { storageAvailable = false; }
    reference = readPrefilledReference(window.location.search);
    search = readInitialSearch(window.location.search);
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

  function exportBackup() {
    try {
      const backup = serializeBookmarksBackup(bookmarks);
      const blob = new Blob([backup], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `bible-study-bookmarks-${new Date().toISOString().slice(0, 10)}.json`;
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
      backupMessage = 'Backup downloaded. Keep it somewhere safe; it contains your private bookmarks.';
      error = '';
    } catch (cause) {
      error = cause instanceof Error ? cause.message : 'Unable to export bookmarks.';
    }
  }

  async function importBackup(event: Event) {
    const input = event.currentTarget as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;
    backupMessage = '';
    try {
      if (file.size > MAX_BOOKMARK_BACKUP_LENGTH) throw new Error('Backup file is too large.');
      const imported = parseBookmarksBackup(await file.text());
      const accepted = window.confirm(
        `Replace your current ${bookmarks.length} bookmarks with ${imported.length} bookmarks from this backup? This cannot be undone.`
      );
      if (!accepted) return;
      if (persist(imported)) {
        resetForm();
        backupMessage = `Imported ${imported.length} bookmarks successfully.`;
      }
    } catch (cause) {
      error = cause instanceof Error ? cause.message : 'Unable to import this backup.';
    } finally {
      input.value = '';
    }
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
    <div class="flex gap-2"><a class="rounded-lg border border-stone-300 px-4 py-2 text-sm font-medium text-stone-700 hover:bg-stone-100" href="/search">Search</a><a class="rounded-lg border border-stone-300 px-4 py-2 text-sm font-medium text-stone-700 hover:bg-stone-100" href="/bible">Browse Bible</a></div>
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
        <div class="bookmark-backup-actions">
          <button type="button" onclick={exportBackup} disabled={!storageAvailable}>Export backup</button>
          <label class="bookmark-import-button">Import backup<input bind:this={importInput} type="file" accept="application/json,.json" onchange={importBackup} /></label>
        </div>
        {#if backupMessage}<p class="bookmark-backup-message" role="status">{backupMessage}</p>{/if}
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
<style>

/* Shared editorial navigation and page chrome */
.page-header,.reader-header{display:flex;align-items:center;justify-content:space-between;gap:24px;border-bottom:1px solid #dfdbcf;padding:25px 0 28px;min-height:145px}
.page-header>div,.header-title{text-align:center}
.back-link{color:#526b55;text-decoration:none;font-size:11px;white-space:nowrap}
.back-link:hover,.text-link:hover{color:#9a7548}
.page-header h1,.reader-header h1,.notes-page h1,.library-page h1{font-family:var(--font-serif);font-size:clamp(34px,4.5vw,54px);font-weight:500;letter-spacing:-1.4px;color:#293b31;margin:8px 0 0}
.eyebrow{font-size:9px;letter-spacing:1.7px;font-weight:750;color:#8c8d7e}
.canon-label,.page-meta{font-size:10px;color:#7e8778;white-space:nowrap}
.privacy-banner,.notice{display:flex;align-items:center;gap:11px;background:#e6e9df;border:1px solid #d5dccf;padding:13px 16px;color:#405443;font-size:11px;line-height:1.6;margin:23px 0}
.privacy-banner strong{font-size:11px}
.library-layout,.notes-layout{max-width:1220px;margin:30px auto 0;display:grid;grid-template-columns:minmax(250px,340px) minmax(0,1fr);gap:18px;align-items:start}
.book-browser,.reader-panel,.editor-card,.notes-list,.editor-panel,.notes-panel{background:#f9f7f0;border:1px solid #dfdbcf;border-radius:0;box-shadow:0 8px 22px #263c3408}
.book-browser{padding:22px;max-height:calc(100vh - 205px);overflow:auto}
.reader-panel{min-height:590px;padding:clamp(25px,5vw,58px);background:linear-gradient(145deg,#faf8f1,#efeee5);position:relative;overflow:hidden}
.reader-panel:before{content:"";position:absolute;top:0;right:0;width:34%;height:1px;background:#b28e5b}
.reader-kicker{font-size:9px;font-weight:750;letter-spacing:1.7px;color:#8c8d7e}
.reader-panel>h2{font-family:var(--font-serif);font-size:clamp(40px,5vw,64px);font-weight:500;letter-spacing:-1.7px;color:#2f4336;margin:13px 0}
.book-intro{font-family:var(--font-serif);font-size:16px;line-height:1.7;color:#757b6e;max-width:530px;margin:0}
.reader-divider{height:1px;background:#dfdbcf;margin:35px 0}
.empty-reader{max-width:520px;padding:25px 0}
.empty-icon{width:43px;height:43px;display:grid;place-items:center;background:#e5e9de;color:#74846e;border-radius:50%;font-size:21px;margin-bottom:22px}
.empty-reader h3{font-family:var(--font-serif);font-size:29px;font-weight:500;margin:10px 0;color:#344638}
.empty-reader p,.chapter-summary p{font-size:12px;line-height:1.85;color:#7e877b;max-width:490px}
.reader-checks{display:grid;gap:12px;margin-top:26px;font-size:11px;color:#647263}
.reader-checks>div{display:flex;align-items:center;gap:9px}
.check-dot,.pending-dot{width:7px;height:7px;border-radius:50%;background:#71866d}.pending-dot{background:#bda477}
.browser-heading{display:flex;align-items:center;justify-content:space-between;margin-bottom:18px}
.browser-heading h2{font-family:var(--font-serif);font-size:27px;font-weight:500;margin:5px 0 0;color:#314337}
.count{font-size:10px;color:#526b55;background:#e7eadf;padding:6px 9px;border-radius:1px}
.search-label{display:block;font-size:10px;font-weight:750;color:#687568;margin-bottom:7px}
.book-search{width:100%;border:1px solid #d8d8cb;border-radius:0;background:#fffdf8;padding:12px;font:inherit;font-size:12px;color:#29372d}
.filters{display:flex;gap:5px;margin:13px 0 15px;flex-wrap:wrap}
.filters button{border:1px solid #dedfd4;background:#f2f0e8;border-radius:0;padding:8px 10px;font-size:9px;color:#737d70}
.filters button.chosen{background:#2c4539;border-color:#2c4539;color:white;font-weight:750}
.book-list{display:grid;gap:2px}
.book-option{display:flex;align-items:center;gap:11px;width:100%;text-align:left;border:0;border-radius:0;background:transparent;padding:10px 8px;color:#3d493f}
.book-option:hover{background:#eceee5}.book-option.selected{background:#e3e8dc;color:#304b37;border-left:2px solid #b18c59}
.book-order{font:italic 12px var(--font-serif);color:#ae9163;width:19px}
.book-option-name{font-family:var(--font-serif);font-size:15px;flex:1}
.book-testament{font-size:8px;color:#9a9d91;letter-spacing:.7px}
.empty-result{font-size:12px;color:#858b80;padding:8px;line-height:1.8}
.clear-search{display:block;border:0;background:transparent;color:#405b43;font-weight:750;padding:5px 0;font-size:11px}
.library-footer,footer{max-width:1220px;border-top:1px solid #dfdbcf;margin:34px auto 0;padding:18px 0;display:flex;justify-content:space-between;gap:15px;font-size:10px;color:#758071}
.library-footer span,footer span:last-child{color:#9a9e93;text-align:right}
.notice{display:block;max-width:700px;margin:50px auto;padding:22px}
.notice p{color:#707a6e}

</style>
