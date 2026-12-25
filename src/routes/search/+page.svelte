<script lang="ts">
  import { onMount } from 'svelte';
  import { BOOKMARKS_STORAGE_KEY, parseBookmarks, type ScriptureBookmark } from '$lib/bookmarks';
  import { getBookCollection, type CanonBook } from '$lib/bible-catalogue';
  import { matchesSearch } from '$lib/global-search';
  import { STUDY_NOTES_STORAGE_KEY, parseStudyNotes, type StudyNote } from '$lib/study-notes';

  type SearchBook = Pick<CanonBook, 'position' | 'display_name' | 'work_id' | 'testament' | 'usfm_code'>;
  type SearchCategory = 'all' | 'books' | 'notes' | 'bookmarks';
  type PageData = {
    books: SearchBook[];
    databaseAvailable: boolean;
    initialSearch: string;
  };

  let { data }: { data: PageData } = $props();
  let query = $state(data.initialSearch.slice(0, 160));
  let category = $state<SearchCategory>('all');
  let notes = $state<StudyNote[]>([]);
  let bookmarks = $state<ScriptureBookmark[]>([]);
  let personalDataReady = $state(false);
  let personalStorageAvailable = $state(true);

  onMount(() => {
    try {
      notes = parseStudyNotes(localStorage.getItem(STUDY_NOTES_STORAGE_KEY));
      bookmarks = parseBookmarks(localStorage.getItem(BOOKMARKS_STORAGE_KEY));
    } catch {
      personalStorageAvailable = false;
    }
    personalDataReady = true;
  });

  const hasQuery = $derived(query.trim().length > 0);
  const matchingBooks = $derived((data.books ?? []).filter((book) =>
    matchesSearch(query, book.display_name, book.usfm_code, book.testament)
  ));
  const matchingNotes = $derived(notes.filter((note) =>
    matchesSearch(query, note.title, note.reference, note.content)
  ));
  const matchingBookmarks = $derived(bookmarks.filter((item) =>
    matchesSearch(query, item.reference, item.label, item.note)
  ));
  const resultCount = $derived(matchingBooks.length + matchingNotes.length + matchingBookmarks.length);
  const noResultsCanBeConfirmed = $derived(category === 'books' || personalDataReady);

  function selectCategory(next: SearchCategory) {
    category = next;
  }
</script>

<svelte:head>
  <title>Search | Bible Study</title>
  <meta name="description" content="Search the Bible book catalogue and your private browser-local study notes and bookmarks." />
</svelte:head>

<div class="global-search-page">
  <header class="search-page-header">
    <a class="search-back-link" href="/">← Home</a>
    <div>
      <span class="search-eyebrow">DISCOVER & RETURN</span>
      <h1>Search your study</h1>
      <p>Find a Bible book or return to something you saved.</p>
    </div>
    <a class="search-library-link" href="/library">My library ↗</a>
  </header>

  <main class="search-page-main">
    <section class="global-search-panel" aria-label="Search the Bible study workspace">
      <form action="/search" method="GET" class="global-search-form">
        <label class="sr-only" for="global-search-input">Search books, notes and bookmarks</label>
        <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.8" cy="10.8" r="6.8"/><path d="m16 16 5 5"/></svg>
        <input id="global-search-input" name="search" type="search" maxlength="160" bind:value={query} placeholder="Try Genesis, John, prayer, or a saved reference…" autocomplete="off" />
        <button type="submit">Search <span aria-hidden="true">↗</span></button>
      </form>
      <div class="search-source-note">
        <span aria-hidden="true">⌂</span>
        Search includes the public book catalogue and private notes/bookmarks stored in this browser. Personal study data is never sent to the server.
      </div>
    </section>

    {#if !hasQuery}
      <section class="search-empty-start">
        <div class="search-empty-mark" aria-hidden="true">⌕</div>
        <span class="search-eyebrow">ONE PLACE TO LOOK</span>
        <h2>What are you looking for?</h2>
        <p>Search book names and codes, or look through your own saved reflections and passages.</p>
        {#if personalDataReady}
          <div class="search-local-counts">
            <a href="/notes"><strong>{notes.length}</strong><span>Private notes</span></a>
            <a href="/bookmarks"><strong>{bookmarks.length}</strong><span>Bookmarks</span></a>
            <a href="/bible"><strong>{data.books.length}</strong><span>Books in catalogue</span></a>
          </div>
        {/if}
      </section>
    {:else}
      <section class="search-results" aria-live="polite">
        <div class="search-results-heading">
          <div>
            <span class="search-eyebrow">YOUR RESULTS</span>
            <h2>{resultCount} {resultCount === 1 ? 'result' : 'results'} for <em>“{query.trim()}”</em></h2>
          </div>
          <button type="button" class="clear-global-search" onclick={() => { query = ''; category = 'all'; }}>Clear search</button>
        </div>

        <div class="search-category-tabs" aria-label="Filter result types">
          <button class:active={category === 'all'} aria-pressed={category === 'all'} onclick={() => selectCategory('all')}>All <span>{resultCount}</span></button>
          <button class:active={category === 'books'} aria-pressed={category === 'books'} onclick={() => selectCategory('books')}>Bible books <span>{matchingBooks.length}</span></button>
          <button class:active={category === 'notes'} aria-pressed={category === 'notes'} onclick={() => selectCategory('notes')}>My notes <span>{matchingNotes.length}</span></button>
          <button class:active={category === 'bookmarks'} aria-pressed={category === 'bookmarks'} onclick={() => selectCategory('bookmarks')}>Bookmarks <span>{matchingBookmarks.length}</span></button>
        </div>

        {#if category === 'all' || category === 'books'}
          {#if matchingBooks.length}
            <section class="search-result-group">
              <div class="search-group-heading"><h3>Bible books</h3><span>{matchingBooks.length}</span></div>
              <div class="search-result-list">
                {#each matchingBooks as book (book.work_id)}
                  <a class="search-result-card" href={`/bible?book=${encodeURIComponent(book.work_id)}`}>
                    <span class="search-result-icon" aria-hidden="true">▤</span>
                    <span class="search-result-copy">
                      <strong>{book.display_name}</strong>
                      <small>{getBookCollection(book.usfm_code)?.label ?? (book.testament === 'old' ? 'Old Testament' : 'New Testament')} · {book.usfm_code}</small>
                    </span>
                    <span class="search-result-arrow" aria-hidden="true">↗</span>
                  </a>
                {/each}
              </div>
            </section>
          {/if}
        {/if}

        {#if category === 'all' || category === 'notes'}
          {#if matchingNotes.length}
            <section class="search-result-group">
              <div class="search-group-heading"><h3>Private study notes</h3><span>{matchingNotes.length}</span></div>
              <div class="search-result-list">
                {#each matchingNotes as note (note.id)}
                  <a class="search-result-card" href={`/notes?search=${encodeURIComponent(query.trim())}`}>
                    <span class="search-result-icon note-icon" aria-hidden="true">✎</span>
                    <span class="search-result-copy">
                      <strong>{note.title}</strong>
                      <small>{note.reference || 'Personal reflection'} · Updated {new Date(note.updatedAt).toLocaleDateString()}</small>
                      <span>{note.content.slice(0, 150)}{note.content.length > 150 ? '…' : ''}</span>
                    </span>
                    <span class="search-result-arrow" aria-hidden="true">↗</span>
                  </a>
                {/each}
              </div>
            </section>
          {/if}
        {/if}

        {#if category === 'all' || category === 'bookmarks'}
          {#if matchingBookmarks.length}
            <section class="search-result-group">
              <div class="search-group-heading"><h3>Private bookmarks</h3><span>{matchingBookmarks.length}</span></div>
              <div class="search-result-list">
                {#each matchingBookmarks as bookmark (bookmark.id)}
                  <a class="search-result-card" href={`/bookmarks?search=${encodeURIComponent(query.trim())}`}>
                    <span class="search-result-icon bookmark-icon" aria-hidden="true">☆</span>
                    <span class="search-result-copy">
                      <strong>{bookmark.reference}</strong>
                      <small>{bookmark.label || 'Saved Scripture reference'} · Updated {new Date(bookmark.updatedAt).toLocaleDateString()}</small>
                      {#if bookmark.note}<span>{bookmark.note.slice(0, 150)}{bookmark.note.length > 150 ? '…' : ''}</span>{/if}
                    </span>
                    <span class="search-result-arrow" aria-hidden="true">↗</span>
                  </a>
                {/each}
              </div>
            </section>
          {/if}
        {/if}

        {#if noResultsCanBeConfirmed && (resultCount === 0 || (category === 'books' && matchingBooks.length === 0) || (category === 'notes' && matchingNotes.length === 0) || (category === 'bookmarks' && matchingBookmarks.length === 0))}
          <div class="search-no-results">
            <strong>No matching results</strong>
            <p>Try a shorter term, a different spelling, or search another result type.</p>
          </div>
        {/if}

        {#if !personalDataReady}
          <p class="search-loading" role="status">Checking your private notes and bookmarks in this browser…</p>
        {:else if !personalStorageAvailable}
          <p class="search-loading" role="status">Browser storage could not be read. Bible book results are still available.</p>
        {/if}
      </section>
    {/if}

    {#if !data.databaseAvailable}
      <p class="search-loading" role="status">The Bible catalogue could not be loaded. Your private notes and bookmarks can still be searched.</p>
    {/if}
  </main>
</div>
