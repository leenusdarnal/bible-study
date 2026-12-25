<script lang="ts">
  import { onMount } from 'svelte';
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
      URL.revokeObjectURL(url);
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
  .notes-page{min-height:100vh;background:#f7f6f1;color:#29372d;padding:0 clamp(18px,5vw,76px);font-family:Arial,Helvetica,sans-serif}
  .page-header{min-height:150px;display:flex;align-items:center;justify-content:space-between;gap:24px;border-bottom:1px solid #e7e5dc}
  .page-header>div{text-align:center}.back-link,.library-link{font-size:12px;color:#62725f;text-decoration:none;white-space:nowrap}
  .eyebrow{display:block;font-size:9px;font-weight:700;letter-spacing:1.7px;color:#92988b}
  h1,h2,h3{font-family:Georgia,'Times New Roman',serif;font-weight:400}
  h1{font-size:clamp(32px,4vw,44px);margin:8px 0 4px;color:#344638}
  .page-header p{font-size:12px;color:#7c857a;margin:0}
  .privacy-banner{max-width:1120px;margin:24px auto 0;padding:15px 18px;display:flex;gap:12px;align-items:flex-start;background:#e9ede4;border:1px solid #dce4d7;border-radius:9px;color:#435742}
  .privacy-banner>span{font-size:20px}.privacy-banner strong{font-size:11px}.privacy-banner p{font-size:10px;line-height:1.6;color:#687767;margin:4px 0 0}
  .notes-layout{max-width:1120px;margin:24px auto;display:grid;grid-template-columns:minmax(280px,.8fr) minmax(0,1.2fr);gap:18px;align-items:start}
  .editor-card,.notes-list{background:#fbfaf6;border:1px solid #e7e5dc;border-radius:11px;padding:22px}
  h2{font-size:25px;color:#344638;margin:7px 0 19px}.editor-card form{display:grid;gap:8px}
  label{font-size:10px;font-weight:700;color:#687568;margin-top:7px}label span{font-weight:400;color:#9a9e93}
  input,textarea{width:100%;border:1px solid #dedfd5;border-radius:7px;background:#fff;padding:11px 12px;font:inherit;font-size:12px;color:#29372d}
  textarea{resize:vertical;line-height:1.65}input:focus-visible,textarea:focus-visible,button:focus-visible,a:focus-visible{outline:3px solid #9b8659;outline-offset:2px}
  .form-footer{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-top:8px}.form-footer>span{font-size:9px;color:#92988b}
  .form-footer>div{display:flex;gap:7px}.save-button,.secondary-button{border:0;border-radius:6px;padding:10px 13px;font-size:10px;font-weight:700}
  .save-button{background:#344d3b;color:white}.save-button:disabled{opacity:.5;cursor:not-allowed}.secondary-button{background:#e9e9e1;color:#596657}
  .error{font-size:11px;color:#a23f35;margin:4px 0}
  .list-heading{display:flex;justify-content:space-between;align-items:end;gap:12px;margin-bottom:17px}.list-heading h2{margin-bottom:0}.list-heading h2 span{font:11px Arial,sans-serif;color:#788475;background:#edf0e9;border-radius:20px;padding:5px 8px;vertical-align:middle}
  .search-wrap{width:min(190px,45%);margin:0}.search-wrap input{padding:9px 10px;font-size:10px}
  .backup-actions{display:flex;justify-content:flex-end;gap:8px;margin:-4px 0 15px}.backup-actions button,.import-button{border:1px solid #dfe2d8;border-radius:6px;background:#f4f5ef;color:#52634f;padding:8px 10px;font-size:10px;font-weight:700;cursor:pointer}.backup-actions button:disabled{opacity:.5;cursor:not-allowed}.import-button input{position:absolute;width:1px;height:1px;opacity:0;pointer-events:none}.backup-message{font-size:10px;color:#526b4e;margin:-5px 0 12px}
  .note-cards{display:grid;gap:10px}.note-card{border:1px solid #e9e7de;border-radius:8px;padding:15px 16px;background:#fffefa}
  .note-meta{display:flex;justify-content:space-between;gap:8px;color:#969b90;font-size:8px;letter-spacing:.6px}.note-card h3{font-size:19px;color:#3a493b;margin:10px 0 4px}
  .reference{font-size:10px;font-weight:700;color:#73836d;margin:0 0 9px}.note-body{font-size:11px;line-height:1.75;color:#737d72;white-space:pre-wrap;overflow-wrap:anywhere;margin:0}
  .note-actions{display:flex;justify-content:flex-end;gap:13px;margin-top:12px}.note-actions button{border:0;background:transparent;color:#5d735a;font-size:10px;font-weight:700;padding:4px}.note-actions .delete-button{color:#9b5148}
  .empty-state{border:1px dashed #d9dbd0;border-radius:8px;padding:28px 20px;text-align:center;color:#687568}.empty-state strong{font:18px Georgia,serif;color:#405342}.empty-state p{font-size:11px;line-height:1.7;color:#899187;max-width:340px;margin:8px auto 0}
  .loading{max-width:1120px;margin:30px auto;color:#7c857a;font-size:12px}.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
  footer{max-width:1120px;border-top:1px solid #e7e5dc;margin:35px auto 0;padding:18px 0;display:flex;justify-content:space-between;gap:12px;font-size:10px;color:#758071}footer span{color:#9a9e93}
  @media(max-width:800px){.notes-layout{grid-template-columns:1fr}.page-header{min-height:130px}.page-header>div{text-align:left}.privacy-banner{margin-top:17px}}
  @media(max-width:520px){.page-header{gap:10px;flex-wrap:wrap;padding:18px 0}.page-header>div{order:3;width:100%}.notes-page{padding-inline:16px}.editor-card,.notes-list{padding:17px}.list-heading{align-items:start;flex-direction:column}.search-wrap{width:100%}footer{flex-direction:column}}
</style>
