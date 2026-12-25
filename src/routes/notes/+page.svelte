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
  <title>My Study Notes | Bible Study</title>
  <meta name="description" content="Create and manage private Bible study notes stored only in this browser." />
</svelte:head>

<div class="notes-page">
  <header class="page-header">
    <a class="back-link" href="/">← Overview</a>
    <div>
      <span class="eyebrow">PERSONAL LIBRARY</span>
      <h1>Study notes</h1>
      <p>Keep your reflections connected to Scripture references.</p>
    </div>
    <a class="library-link" href="/bible">Browse Bible</a>
    <a class="library-link" href="/search">Search</a>
    <a class="library-link" href="/bookmarks">Bookmarks</a>
  </header>

  <div class="privacy-banner" role="status">
    <span aria-hidden="true">⌂</span>
    <div><strong>Private to this device</strong><p>Your notes are saved in this browser only. They are not uploaded to the Bible Study server or GitHub. Clearing browser data can erase them, so export regular backups to keep your notes safe.</p></div>
  </div>

  {#if !ready}
    <p class="loading" role="status">Loading your notes…</p>
  {:else}
    <main class="notes-layout">
      <section class="editor-card" aria-labelledby="editor-heading">
        <span class="eyebrow">{editingId ? 'EDIT ENTRY' : 'NEW ENTRY'}</span>
        <h2 id="editor-heading">{editingId ? 'Update your note' : 'Capture a thought'}</h2>
        <form onsubmit={saveNote}>
          <label for="note-title">Title</label>
          <input id="note-title" bind:value={title} maxlength="120" required placeholder="A thought to remember" />
          <label for="note-reference">Scripture reference <span>(optional)</span></label>
          <input id="note-reference" bind:value={reference} maxlength="160" placeholder="e.g. Romans 8:28–39" />
          <label for="note-content">Your note</label>
          <textarea id="note-content" bind:value={content} maxlength="20000" rows="8" required placeholder="Write your observation, question or reflection…"></textarea>
          <div class="form-footer">
            <span>{content.length.toLocaleString()} / 20,000</span>
            <div>
              {#if editingId}<button class="secondary-button" type="button" onclick={cancelEdit}>Cancel</button>{/if}
              <button class="save-button" type="submit" disabled={!storageAvailable}>{editingId ? 'Save changes' : 'Save note'}</button>
            </div>
          </div>
          {#if error}<p class="error" role="alert">{error}</p>{/if}
        </form>
      </section>

      <section class="notes-list" aria-labelledby="notes-heading">
        <div class="backup-actions">
          <button type="button" onclick={exportNotes} disabled={!storageAvailable}>Export backup</button>
          <label class="import-button">Import backup<input bind:this={importInput} type="file" accept="application/json,.json" onchange={importNotes} /></label>
        </div>
        {#if backupMessage}<p class="backup-message" role="status">{backupMessage}</p>{/if}
        <div class="list-heading">
          <div><span class="eyebrow">YOUR LIBRARY</span><h2 id="notes-heading">Saved notes <span>{notes.length}</span></h2></div>
          <label class="search-wrap"><span class="sr-only">Search notes</span><input bind:value={search} type="search" placeholder="Search notes…" /></label>
        </div>
        {#if !storageAvailable}
          <div class="empty-state" role="alert"><strong>Browser storage unavailable</strong><p>Notes cannot be saved in this browsing context. Try enabling site storage or opening the app in a normal browser tab.</p></div>
        {:else if filteredNotes.length === 0}
          <div class="empty-state"><strong>{notes.length ? 'No matching notes' : 'Your study library is ready.'}</strong><p>{notes.length ? 'Try another search term.' : 'Create your first note using the form. You can add any Scripture reference without needing published Bible text.'}</p></div>
        {:else}
          <div class="note-cards">
            {#each filteredNotes as note (note.id)}
              <article class="note-card">
                <div class="note-meta"><time datetime={note.updatedAt}>{new Date(note.updatedAt).toLocaleDateString()}</time><span>ON THIS DEVICE</span></div>
                <h3>{note.title}</h3>
                {#if note.reference}<p class="reference">{note.reference}</p>{/if}
                <p class="note-body">{note.content}</p>
                <div class="note-actions">
                  <button type="button" onclick={() => editNote(note)}>Edit</button>
                  <button type="button" class="delete-button" onclick={() => removeNote(note.id)}>Delete</button>
                </div>
              </article>
            {/each}
          </div>
        {/if}
      </section>
    </main>
  {/if}

  <footer>Scripture first · Context always <span>Notes stay in this browser.</span></footer>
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
