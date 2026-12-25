<script lang="ts">
  import { onMount } from 'svelte';
  import {
    createNoteId,
    mergeLibraryNotes,
    parseLibraryImport,
    PERSONAL_LIBRARY_KEY,
    serializeLibrary,
    type LibraryNote
  } from '$lib/personal-library';

  let notes = $state<LibraryNote[]>([]);
  let selectedId = $state('');
  let title = $state('');
  let body = $state('');
  let search = $state('');
  let ready = $state(false);
  let notice = $state('Loading your local library…');
  let error = $state('');
  let fileInput: HTMLInputElement;

  const selectedNote = $derived(notes.find((note) => note.id === selectedId));
  const filteredNotes = $derived(notes.filter((note) => {
    const query = search.trim().toLowerCase();
    return !query || note.title.toLowerCase().includes(query) || note.body.toLowerCase().includes(query);
  }));

  function persist(next: LibraryNote[]) {
    try {
      localStorage.setItem(PERSONAL_LIBRARY_KEY, JSON.stringify(next));
      notes = next;
      notice = 'Saved on this device';
      error = '';
    } catch {
      error = 'Could not save. Your browser storage may be full or unavailable. Export your notes before closing this page.';
    }
  }

  function startNew() {
    selectedId = '';
    title = '';
    body = '';
    error = '';
  }

  function openNote(note: LibraryNote) {
    selectedId = note.id;
    title = note.title;
    body = note.body;
    error = '';
  }

  function saveNote() {
    const cleanTitle = title.trim();
    if (!cleanTitle) {
      error = 'Add a title before saving.';
      return;
    }
    if (cleanTitle.length > 120 || body.length > 20_000) {
      error = 'Keep the title under 120 characters and the note under 20,000 characters.';
      return;
    }

    const now = new Date().toISOString();
    const existing = notes.find((note) => note.id === selectedId);
    const note: LibraryNote = {
      id: existing?.id ?? createNoteId(),
      title: cleanTitle,
      body,
      createdAt: existing?.createdAt ?? now,
      updatedAt: now
    };
    const next = [note, ...notes.filter((item) => item.id !== note.id)]
      .sort((a, b) => b.updatedAt.localeCompare(a.updatedAt));
    persist(next);
    selectedId = note.id;
  }

  function deleteNote() {
    if (!selectedNote || !confirm('Delete this note from this device? This cannot be undone unless you have an export.')) return;
    persist(notes.filter((note) => note.id !== selectedId));
    startNew();
    notice = 'Note deleted';
  }

  function exportNotes() {
    const blob = new Blob([serializeLibrary(notes)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = 'bible-study-library.json';
    anchor.click();
    URL.revokeObjectURL(url);
    notice = 'Library export created';
  }

  async function importNotes(event: Event) {
    const input = event.currentTarget as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;
    try {
      const imported = parseLibraryImport(await file.text());
      const next = mergeLibraryNotes(notes, imported);
      persist(next);
      notice = `Imported ${imported.length} note(s). Existing newer edits were preserved.`;
    } catch (cause) {
      error = cause instanceof Error ? cause.message : 'Could not import this file.';
    } finally {
      input.value = '';
    }
  }

  onMount(() => {
    try {
      const raw = localStorage.getItem(PERSONAL_LIBRARY_KEY);
      if (raw) {
        const parsed: unknown = JSON.parse(raw);
        if (Array.isArray(parsed)) {
          const safe = parsed.filter((item): item is LibraryNote =>
            typeof item?.id === 'string' &&
            typeof item?.title === 'string' &&
            typeof item?.body === 'string' &&
            typeof item?.createdAt === 'string' &&
            typeof item?.updatedAt === 'string'
          );
          notes = safe;
        }
      }
      notice = 'Saved on this device';
    } catch {
      error = 'Your browser could not read local storage. Exported backups remain the safest way to preserve notes.';
    }
    ready = true;
  });
</script>

<svelte:head>
  <title>Personal Library | Bible Study</title>
  <meta name="description" content="Private study notes saved locally in your browser, with portable JSON export and import." />
</svelte:head>

<div class="library">
  <header class="top">
    <a class="brand" href="/">← Bible Study</a>
    <div class="actions">
      <button class="quiet" onclick={exportNotes} disabled={!ready || notes.length === 0}>Export</button>
      <button class="quiet" onclick={() => fileInput?.click()} disabled={!ready}>Import</button>
      <input bind:this={fileInput} class="hidden" type="file" accept="application/json,.json" onchange={importNotes} />
      <button class="primary" onclick={startNew}>＋ New note</button>
    </div>
  </header>

  <main>
    <section class="intro">
      <p class="eyebrow">YOUR PRIVATE STUDY SPACE</p>
      <h1>Personal library</h1>
      <p class="sub">Keep observations, questions and study notes together. Your notes stay in this browser; no account or cloud sync is used.</p>
    </section>

    <div class="storage" role="status"><span></span>{notice}</div>
    {#if error}<p class="error" role="alert">{error}</p>{/if}

    <section class="workspace">
      <aside class="notes">
        <label for="note-search">Search your notes</label>
        <input id="note-search" type="search" placeholder="Search title or content…" bind:value={search} />
        <div class="note-list">
          {#each filteredNotes as note (note.id)}
            <button class:active={selectedId === note.id} class="note-item" onclick={() => openNote(note)}>
              <strong>{note.title}</strong>
              <span>{note.body.trim().slice(0, 88) || 'No additional text'}</span>
              <small>{new Date(note.updatedAt).toLocaleDateString()}</small>
            </button>
          {/each}
          {#if filteredNotes.length === 0}
            <p class="empty">{notes.length ? 'No notes match your search.' : 'Your library is empty. Create your first study note.'}</p>
          {/if}
        </div>
      </aside>

      <section class="editor" aria-label="Note editor">
        <div class="editor-head">
          <span class="eyebrow">{selectedNote ? 'EDIT NOTE' : 'NEW NOTE'}</span>
          {#if selectedNote}<button class="delete" onclick={deleteNote}>Delete</button>{/if}
        </div>
        <label for="note-title">Title</label>
        <input id="note-title" class="title-input" maxlength="120" placeholder="Give this note a title" bind:value={title} />
        <label for="note-body">Your observations</label>
        <textarea id="note-body" maxlength="20000" placeholder="Write your observations, questions, references or reflections…" bind:value={body}></textarea>
        <div class="editor-foot">
          <span>{body.length.toLocaleString()} / 20,000 characters</span>
          <button class="primary" onclick={saveNote} disabled={!ready}>Save note</button>
        </div>
        <p class="privacy">Private by default · Stored only in this browser · Export regularly for backup</p>
      </section>
    </section>
  </main>
</div>

<style>
  :global(body){background:#f7f6f1;color:#29372d}
  .library{min-height:100vh;padding:0 clamp(18px,5vw,72px);font-family:Arial,Helvetica,sans-serif}
  .top{height:76px;display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #e7e5dc;gap:12px}
  .brand{font:16px Georgia,serif;color:#344d3b;text-decoration:none}
  .actions{display:flex;gap:8px;align-items:center}
  button{font:inherit;cursor:pointer}
  .quiet,.primary,.delete{border-radius:7px;padding:10px 13px;font-size:11px}
  .quiet{border:1px solid #dedfd5;background:#fbfaf6;color:#5f6d5e}
  .primary{border:1px solid #344d3b;background:#344d3b;color:#fff}
  button:disabled{opacity:.45;cursor:not-allowed}
  .hidden{display:none}
  main{max-width:1120px;margin:0 auto}
  .intro{padding:48px 0 24px}
  .eyebrow{font-size:9px;letter-spacing:1.7px;font-weight:700;color:#92988b}
  h1{font:42px Georgia,serif;margin:10px 0;color:#344638}
  .sub{max-width:580px;color:#7c857a;font-size:12px;line-height:1.8;margin:0}
  .storage{display:flex;align-items:center;gap:9px;font-size:10px;color:#6e7b6a;margin:4px 0 16px}
  .storage span{width:7px;height:7px;border-radius:50%;background:#71866d}
  .error{background:#f8e9e5;border:1px solid #e9c9bf;color:#8a3e30;border-radius:7px;padding:10px 12px;font-size:11px}
  .workspace{display:grid;grid-template-columns:minmax(220px,310px) minmax(0,1fr);gap:16px;align-items:start}
  .notes,.editor{background:#fbfaf6;border:1px solid #e7e5dc;border-radius:10px;padding:18px}
  label{display:block;font-size:10px;font-weight:700;color:#687568;margin-bottom:7px}
  .notes input,.title-input,textarea{width:100%;border:1px solid #dedfd5;border-radius:7px;background:#fff;padding:11px 12px;font:inherit;font-size:12px;color:#29372d}
  input:focus-visible,textarea:focus-visible,button:focus-visible{outline:3px solid #9b8659;outline-offset:2px}
  .note-list{display:grid;gap:6px;margin-top:12px;max-height:570px;overflow:auto}
  .note-item{display:grid;gap:5px;text-align:left;padding:11px;border:1px solid transparent;background:transparent;border-radius:7px;color:#445044}
  .note-item.active,.note-item:hover{background:#edf0e8;border-color:#dce3d6}
  .note-item strong{font:15px Georgia,serif}
  .note-item span{font-size:10px;line-height:1.5;color:#82897f}
  .note-item small{font-size:9px;color:#a0a397}
  .empty{font-size:11px;line-height:1.7;color:#899084;padding:12px}
  .editor{min-height:420px}
  .editor-head{display:flex;justify-content:space-between;align-items:center;margin-bottom:22px}
  .delete{border:1px solid #e5d4ce;background:#fbf3f0;color:#944d3d}
  .title-input{font:24px Georgia,serif;margin-bottom:22px}
  textarea{min-height:260px;resize:vertical;line-height:1.75}
  .editor-foot{display:flex;justify-content:space-between;align-items:center;margin-top:14px;color:#92988b;font-size:9px}
  .privacy{border-top:1px solid #eeece4;margin-top:22px;padding-top:13px;font-size:9px;color:#93998f}
  @media(max-width:700px){.top{height:65px}.actions{gap:5px}.quiet,.primary{padding:9px 10px;font-size:10px}.intro{padding:34px 0 20px}h1{font-size:35px}.workspace{grid-template-columns:1fr}.note-list{max-height:230px}.editor{min-height:360px}textarea{min-height:200px}}
  @media(prefers-reduced-motion:reduce){*,*::before,*::after{scroll-behavior:auto!important;transition:none!important}}
</style>
