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
  <title>Bookmarks | Bible Study</title>
  <meta name="description" content="Save, organise and back up Scripture references privately in this browser." />
</svelte:head>

<div class="bookmarks-workspace workspace-content">
  <header class="tool-page-header">
    <div class="tool-page-heading">
      <span class="tool-page-kicker">YOUR PERSONAL STUDY</span>
      <h1>Scripture bookmarks</h1>
      <p>Keep references close so you can return to them in your next study.</p>
    </div>
    <div class="tool-header-actions">
      <a class="tool-header-link" href="/search">Search <span aria-hidden="true">↗</span></a>
      <a class="tool-header-link" href="/notes">Study notes <span aria-hidden="true">↗</span></a>
    </div>
  </header>

  <section class="personal-privacy-strip" aria-label="Privacy information">
    <span class="personal-privacy-icon" aria-hidden="true">⌂</span>
    <div><strong>Your bookmarks stay on this device.</strong><p>References and personal notes are stored in this browser only. They are not uploaded to the server or GitHub. References remain free-form until the Scripture versification index is verified.</p></div>
  </section>

  {#if !ready}
    <div class="personal-loading" role="status">Opening your bookmarks…</div>
  {:else}
    <div class="personal-stat-strip">
      <div><strong>{bookmarks.length}</strong><span>{bookmarks.length === 1 ? 'saved bookmark' : 'saved bookmarks'}</span></div>
      <div><strong>{filtered.length}</strong><span>{search ? 'matching references' : 'currently shown'}</span></div>
      <div><strong>Local</strong><span>storage location</span></div>
    </div>

    <main class="bookmarks-workspace-layout">
      <section class="bookmark-editor-panel" aria-labelledby="bookmark-editor-heading">
        <div class="notes-editor-heading">
          <span class="tool-page-kicker">{editingId ? 'EDIT BOOKMARK' : 'NEW BOOKMARK'}</span>
          <span class="notes-editor-mark" aria-hidden="true">◇</span>
        </div>
        <h2 id="bookmark-editor-heading">{editingId ? 'Update your bookmark' : 'Save a passage'}</h2>
        <p class="notes-editor-description">Add a reference and an optional label or note to remember why it matters.</p>
        <form class="notes-entry-form" onsubmit={save}>
          <label for="bookmark-reference">Scripture reference</label>
          <input id="bookmark-reference" bind:value={reference} maxlength="160" required placeholder="e.g. John 1:1–5" />
          <label for="bookmark-label">Label <span>OPTIONAL</span></label>
          <input id="bookmark-label" bind:value={label} maxlength="120" placeholder="The beginning" />
          <label for="bookmark-note">Personal note <span>OPTIONAL</span></label>
          <textarea id="bookmark-note" bind:value={note} maxlength="2000" rows="5" placeholder="Why this passage matters to you…"></textarea>
          {#if error}<p class="personal-error" role="alert">{error}</p>{/if}
          <div class="notes-editor-footer">
            <span>References are stored as text</span>
            <div>
              {#if editingId}<button class="notes-secondary-button" type="button" onclick={resetForm}>Cancel</button>{/if}
              <button class="notes-save-button" type="submit" disabled={!storageAvailable}>{editingId ? 'Save changes' : 'Save bookmark'} <span aria-hidden="true">↗</span></button>
            </div>
          </div>
        </form>
      </section>

      <section class="bookmark-collection-panel" aria-labelledby="bookmark-list-heading">
        <div class="notes-collection-top">
          <div>
            <span class="tool-page-kicker">YOUR PRIVATE LIBRARY</span>
            <h2 id="bookmark-list-heading">Saved passages <span>{bookmarks.length}</span></h2>
          </div>
          <div class="notes-backup-controls">
            <button type="button" onclick={exportBackup} disabled={!storageAvailable}>Export</button>
            <label>Import<input bind:this={importInput} type="file" accept="application/json,.json" onchange={importBackup} /></label>
          </div>
        </div>
        {#if backupMessage}<p class="personal-success" role="status">{backupMessage}</p>{/if}
        <div class="notes-search-control">
          <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.8" cy="10.8" r="6.8"/><path d="m16 16 5 5"/></svg>
          <label class="sr-only" for="bookmark-search">Search your bookmarks</label>
          <input id="bookmark-search" type="search" aria-label="Search bookmarks" bind:value={search} placeholder="Search references, labels and notes…" />
          {#if search}<button type="button" aria-label="Clear bookmark search" onclick={() => search = ''}>×</button>{/if}
        </div>

        {#if !storageAvailable}
          <div class="personal-empty-state" role="alert">
            <span aria-hidden="true">⌂</span><strong>Browser storage unavailable</strong>
            <p>Bookmarks cannot be saved here. Open the app in a normal browser tab and allow site storage.</p>
          </div>
        {:else if filtered.length === 0}
          <div class="personal-empty-state">
            <span aria-hidden="true">{bookmarks.length ? '⌕' : '◇'}</span>
            <strong>{bookmarks.length ? 'No bookmarks match your search' : 'Save a reference for later.'}</strong>
            <p>{bookmarks.length ? 'Try a different search term or clear the current filter.' : 'Your bookmarks are private to this browser. Add a Scripture reference to start a personal collection.'}</p>
            {#if bookmarks.length && search}<button type="button" onclick={() => search = ''}>Clear search</button>{/if}
          </div>
        {:else}
          <div class="bookmark-card-list">
            {#each filtered as item (item.id)}
              <article class="personal-bookmark-card">
                <div class="personal-bookmark-marker" aria-hidden="true">◇</div>
                <div class="personal-bookmark-copy">
                  <div class="personal-note-card-top">
                    <span class="personal-note-local-tag"><i></i> PRIVATE BOOKMARK</span>
                    <time datetime={item.createdAt}>Saved {new Date(item.createdAt).toLocaleDateString()}</time>
                  </div>
                  <h3>{item.reference}</h3>
                  {#if item.label}<p class="personal-bookmark-label">{item.label}</p>{/if}
                  {#if item.note}<p class="personal-bookmark-note">{item.note}</p>{/if}
                  <div class="personal-note-actions">
                    <button type="button" onclick={() => edit(item)}>Edit bookmark</button>
                    <button type="button" class="personal-delete-action" onclick={() => remove(item.id)}>Delete</button>
                  </div>
                </div>
              </article>
            {/each}
          </div>
        {/if}
      </section>
    </main>
  {/if}

  <footer class="tool-page-footer"><span>Bible Study <i>·</i> Scripture bookmarks</span><span>Stored in this browser only</span></footer>
</div>
