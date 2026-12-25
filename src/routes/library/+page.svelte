<script lang="ts">
  import { onMount } from 'svelte';
  import { BOOKMARKS_STORAGE_KEY, parseBookmarks } from '$lib/bookmarks';
  import { STUDY_NOTES_STORAGE_KEY, parseStudyNotes } from '$lib/study-notes';

  let notesCount = $state<number | null>(null);
  let bookmarksCount = $state<number | null>(null);
  let storageAvailable = $state(true);

  onMount(() => {
    try {
      notesCount = parseStudyNotes(localStorage.getItem(STUDY_NOTES_STORAGE_KEY)).length;
      bookmarksCount = parseBookmarks(localStorage.getItem(BOOKMARKS_STORAGE_KEY)).length;
    } catch {
      storageAvailable = false;
      notesCount = null;
      bookmarksCount = null;
    }
  });
</script>

<svelte:head>
  <title>My Library | Bible Study</title>
  <meta name="description" content="A private overview of your Bible study notes and Scripture bookmarks." />
</svelte:head>

<div class="personal-library-workspace workspace-content">
  <header class="tool-page-header">
    <div class="tool-page-heading">
      <span class="tool-page-kicker">YOUR PERSONAL STUDY</span>
      <h1>My library</h1>
      <p>Your saved reflections and Scripture references, gathered in one private place.</p>
    </div>
    <div class="tool-header-actions">
      <a class="tool-header-link" href="/bible">Explore Scripture <span aria-hidden="true">↗</span></a>
      <a class="tool-header-link" href="/search">Search <span aria-hidden="true">↗</span></a>
    </div>
  </header>

  <section class="library-welcome-card">
    <div>
      <span class="tool-page-kicker">A SPACE FOR YOUR OWN STUDY</span>
      <h2>Keep what you discover.</h2>
      <p>Save a reference, write down an observation, and return to your study whenever you need it.</p>
    </div>
    <div class="library-welcome-mark" aria-hidden="true">✧</div>
  </section>

  <section class="library-stats-row" aria-label="Your saved study items">
    <div><strong>{notesCount ?? '—'}</strong><span>Study notes</span></div>
    <div><strong>{bookmarksCount ?? '—'}</strong><span>Scripture bookmarks</span></div>
    <div><strong>On device</strong><span>Storage location</span></div>
  </section>

  {#if !storageAvailable}
    <p class="library-storage-warning" role="status">Browser storage could not be read. Your saved items may still be available in their individual sections.</p>
  {/if}

  <main class="library-tools-grid" aria-label="Personal study tools">
    <a href="/notes" class="library-tool-card library-notes-card">
      <div class="library-tool-top">
        <span class="library-tool-icon" aria-hidden="true">✎</span>
        <span class="library-tool-count">{notesCount ?? '—'} <small>saved</small></span>
      </div>
      <span class="tool-page-kicker">REFLECTIONS AND OBSERVATIONS</span>
      <h2>Study notes</h2>
      <p>Write reflections, capture questions and keep observations connected to Scripture references.</p>
      <span class="library-tool-footer">Open study notes <i aria-hidden="true">↗</i></span>
    </a>
    <a href="/bookmarks" class="library-tool-card library-bookmarks-card">
      <div class="library-tool-top">
        <span class="library-tool-icon" aria-hidden="true">◇</span>
        <span class="library-tool-count">{bookmarksCount ?? '—'} <small>saved</small></span>
      </div>
      <span class="tool-page-kicker">PASSAGES TO RETURN TO</span>
      <h2>Scripture bookmarks</h2>
      <p>Save references with labels and personal context, then find them again when you study.</p>
      <span class="library-tool-footer">Open bookmarks <i aria-hidden="true">↗</i></span>
    </a>
  </main>

  <section class="library-privacy-panel" aria-labelledby="library-privacy-heading">
    <span class="library-privacy-icon" aria-hidden="true">✓</span>
    <div>
      <span class="tool-page-kicker">PRIVATE BY DESIGN</span>
      <h2 id="library-privacy-heading">Your study data stays on this device.</h2>
      <p>Notes and bookmarks are stored in this browser. They are not uploaded to the Bible Study server or GitHub. Export a backup from either section so you can restore your items if browser data is cleared.</p>
      <div class="library-privacy-links">
        <a href="/notes">Notes backup and restore ↗</a>
        <a href="/bookmarks">Bookmarks backup and restore ↗</a>
      </div>
    </div>
  </section>

  <section class="library-coming-panel" aria-labelledby="library-coming-heading">
    <span class="tool-page-kicker">NEXT IN YOUR STUDY SPACE</span>
    <h2 id="library-coming-heading">Highlights and reading progress</h2>
    <p>These features depend on a verified chapter and verse identity scheme. They will be added after that reference structure is reviewed, so saved highlights are attached to the right passage.</p>
    <a href="/bible">Browse the Bible catalogue <span aria-hidden="true">↗</span></a>
  </section>

  <footer class="tool-page-footer"><span>Bible Study <i>·</i> My library</span><span>Personal data stored in this browser</span></footer>
</div>
