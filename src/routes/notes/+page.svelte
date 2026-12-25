<script lang="ts">
  import { onMount } from 'svelte';
  import { readInitialSearch } from '$lib/global-search';
  import { readPrefilledReference } from '$lib/reference-prefill';
  import {
    createStudyNote,
    deleteStudyNote,
    parseStudyNotes,
    serializeStudyNotes,
    serializeStudyNotesBackup,
    parseStudyNotesBackup,
    updateStudyNote,
    STUDY_NOTES_STORAGE_KEY,
    type StudyNote
  } from '$lib/study-notes';

  let notes = $state<StudyNote[]>([]);
  let ready = $state(false);
  let storageAvailable = $state(true);
  let search = $state('');
  let editingId = $state<string | null>(null);
  let title = $state('');
  let reference = $state('');
  let content = $state('');
  let error = $state('');
  let backupMessage = $state('');
  let importInput: HTMLInputElement;

  onMount(() => {
    try {
      notes = parseStudyNotes(localStorage.getItem(STUDY_NOTES_STORAGE_KEY));
    } catch {
      storageAvailable = false;
    }
    reference = readPrefilledReference(window.location.search);
    search = readInitialSearch(window.location.search);
    ready = true;
  });

  const filteredNotes = $derived(notes.filter((note) => {
    const term = search.trim().toLowerCase();
    return !term || note.title.toLowerCase().includes(term) ||
      note.reference.toLowerCase().includes(term) || note.content.toLowerCase().includes(term);
  }));

  function persist(next: StudyNote[]) {
    try {
      localStorage.setItem(STUDY_NOTES_STORAGE_KEY, serializeStudyNotes(next));
      notes = next;
      storageAvailable = true;
      error = '';
      return true;
    } catch {
      storageAvailable = false;
      error = 'Your browser could not save this note. Check available device storage and try again.';
      return false;
    }
  }

  function resetForm() {
    editingId = null;
    title = '';
    reference = '';
    content = '';
    error = '';
  }

  function saveNote(event: SubmitEvent) {
    event.preventDefault();
    try {
      const next = editingId
        ? updateStudyNote(notes, editingId, { title, reference, content })
        : [createStudyNote({ title, reference, content }), ...notes];
      if (persist(next)) resetForm();
    } catch (cause) {
      error = cause instanceof Error ? cause.message : 'Unable to save this note.';
    }
  }

  function editNote(note: StudyNote) {
    editingId = note.id;
    title = note.title;
    reference = note.reference;
    content = note.content;
    error = '';
    document.getElementById('note-title')?.focus();
  }

  function removeNote(id: string) {
    if (persist(deleteStudyNote(notes, id))) {
      if (editingId === id) resetForm();
    }
  }

  function cancelEdit() {
    resetForm();
  }
  
  function exportNotes() {
    try {
      const backup = serializeStudyNotesBackup(notes);
      const blob = new Blob([backup], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `bible-study-notes-${new Date().toISOString().slice(0, 10)}.json`;
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
      backupMessage = 'Backup downloaded. Keep it somewhere safe; it contains your private notes.';
      error = '';
    } catch (cause) {
      error = cause instanceof Error ? cause.message : 'Unable to export notes.';
    }
  }

  async function importNotes(event: Event) {
    const input = event.currentTarget as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;
    backupMessage = '';
    try {
      if (file.size > 12_000_000) throw new Error('Backup file is too large.');
      const imported = parseStudyNotesBackup(await file.text());
      const accepted = window.confirm(`Replace your current ${notes.length} notes with ${imported.length} notes from this backup? This cannot be undone.`);
      if (!accepted) return;
      if (persist(imported)) {
        resetForm();
        backupMessage = `Imported ${imported.length} notes successfully.`;
      }
    } catch (cause) {
      error = cause instanceof Error ? cause.message : 'Unable to import this backup.';
    } finally {
      input.value = '';
    }
  }
</script>

<svelte:head>
  <title>Study Notes | Bible Study</title>
  <meta name="description" content="Create, search and back up private Bible study notes stored only in this browser." />
</svelte:head>

<div class="study-notes-workspace workspace-content">
  <header class="tool-page-header">
    <div class="tool-page-heading">
      <span class="tool-page-kicker">YOUR PERSONAL STUDY</span>
      <h1>Study notes</h1>
      <p>Capture questions, observations and reflections as you explore Scripture.</p>
    </div>
    <div class="tool-header-actions">
      <a class="tool-header-link" href="/search">Search <span aria-hidden="true">↗</span></a>
      <a class="tool-header-link" href="/bookmarks">Bookmarks <span aria-hidden="true">↗</span></a>
    </div>
  </header>

  <section class="personal-privacy-strip" aria-label="Privacy information">
    <span class="personal-privacy-icon" aria-hidden="true">⌂</span>
    <div><strong>Your notes stay on this device.</strong><p>They are stored in this browser only, not uploaded to the server or GitHub. Export backups regularly so you can restore them if browser data is cleared.</p></div>
  </section>

  {#if !ready}
    <div class="personal-loading" role="status">Opening your study notes…</div>
  {:else}
    <div class="personal-stat-strip">
      <div><strong>{notes.length}</strong><span>{notes.length === 1 ? 'saved note' : 'saved notes'}</span></div>
      <div><strong>{filteredNotes.length}</strong><span>{search ? 'matching notes' : 'currently shown'}</span></div>
      <div><strong>Local</strong><span>storage location</span></div>
    </div>

    <main class="notes-workspace-layout">
      <section class="notes-editor-panel" aria-labelledby="editor-heading">
        <div class="notes-editor-heading">
          <span class="tool-page-kicker">{editingId ? 'EDIT NOTE' : 'NEW NOTE'}</span>
          <span class="notes-editor-mark" aria-hidden="true">✎</span>
        </div>
        <h2 id="editor-heading">{editingId ? 'Refine your reflection' : 'Capture a thought'}</h2>
        <p class="notes-editor-description">Write what you noticed, what you wonder, or what you want to revisit.</p>
        <form class="notes-entry-form" onsubmit={saveNote}>
          <label for="note-title">Title</label>
          <input id="note-title" bind:value={title} maxlength="120" required placeholder="A thought to remember" />
          <label for="note-reference">Scripture reference <span>OPTIONAL</span></label>
          <input id="note-reference" bind:value={reference} maxlength="160" placeholder="e.g. Romans 8:28–39" />
          <label for="note-content">Your reflection</label>
          <textarea id="note-content" bind:value={content} maxlength="20000" rows="9" required placeholder="Write your observation, question or reflection…"></textarea>
          <div class="notes-editor-footer">
            <span>{content.length.toLocaleString()} / 20,000 characters</span>
            <div>
              {#if editingId}<button class="notes-secondary-button" type="button" onclick={cancelEdit}>Cancel</button>{/if}
              <button class="notes-save-button" type="submit" disabled={!storageAvailable}>{editingId ? 'Save changes' : 'Save note'} <span aria-hidden="true">↗</span></button>
            </div>
          </div>
          {#if error}<p class="personal-error" role="alert">{error}</p>{/if}
        </form>
      </section>

      <section class="notes-collection-panel" aria-labelledby="notes-heading">
        <div class="notes-collection-top">
          <div>
            <span class="tool-page-kicker">YOUR PRIVATE LIBRARY</span>
            <h2 id="notes-heading">Saved notes <span>{notes.length}</span></h2>
          </div>
          <div class="notes-backup-controls">
            <button type="button" onclick={exportNotes} disabled={!storageAvailable}>Export</button>
            <label>Import<input bind:this={importInput} type="file" accept="application/json,.json" onchange={importNotes} /></label>
          </div>
        </div>
        {#if backupMessage}<p class="personal-success" role="status">{backupMessage}</p>{/if}
        <div class="notes-search-control">
          <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.8" cy="10.8" r="6.8"/><path d="m16 16 5 5"/></svg>
          <label class="sr-only" for="notes-search">Search your notes</label>
          <input id="notes-search" bind:value={search} type="search" placeholder="Search titles, references and reflections…" />
          {#if search}<button type="button" aria-label="Clear notes search" onclick={() => search = ''}>×</button>{/if}
        </div>

        {#if !storageAvailable}
          <div class="personal-empty-state" role="alert">
            <span aria-hidden="true">⌂</span><strong>Browser storage unavailable</strong>
            <p>Notes cannot be saved in this browsing context. Open the app in a normal browser tab and allow site storage.</p>
          </div>
        {:else if filteredNotes.length === 0}
          <div class="personal-empty-state">
            <span aria-hidden="true">{notes.length ? '⌕' : '✎'}</span>
            <strong>{notes.length ? 'No notes match your search' : 'Your study library is ready.'}</strong>
            <p>{notes.length ? 'Try another search term or clear the current filter.' : 'Create your first reflection using the form. You can add a Scripture reference even when published text is not yet available.'}</p>
            {#if notes.length && search}<button type="button" onclick={() => search = ''}>Clear search</button>{/if}
          </div>
        {:else}
          <div class="notes-card-list">
            {#each filteredNotes as note (note.id)}
              <article class="personal-note-card">
                <div class="personal-note-card-top">
                  <span class="personal-note-local-tag"><i></i> PRIVATE NOTE</span>
                  <time datetime={note.updatedAt}>{new Date(note.updatedAt).toLocaleDateString()}</time>
                </div>
                <h3>{note.title}</h3>
                {#if note.reference}<p class="personal-note-reference">{note.reference}</p>{/if}
                <p class="personal-note-content">{note.content}</p>
                <div class="personal-note-actions">
                  <button type="button" onclick={() => editNote(note)}>Edit note</button>
                  <button type="button" class="personal-delete-action" onclick={() => removeNote(note.id)}>Delete</button>
                </div>
              </article>
            {/each}
          </div>
        {/if}
      </section>
    </main>
  {/if}

  <footer class="tool-page-footer"><span>Bible Study <i>·</i> Personal notes</span><span>Stored in this browser only</span></footer>
</div>
