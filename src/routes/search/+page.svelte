<script lang="ts">
  import { onMount } from 'svelte';
  import { BOOKMARKS_STORAGE_KEY, parseBookmarks, type ScriptureBookmark } from '$lib/bookmarks';
  import { getBookCollection, type CanonBook } from '$lib/bible-catalogue';
  import { matchesSearch } from '$lib/global-search';
  import { STUDY_NOTES_STORAGE_KEY, parseStudyNotes, type StudyNote } from '$lib/study-notes';

  type SearchBook = Pick<CanonBook, 'position' | 'display_name' | 'work_id' | 'testament' | 'usfm_code'>;
  type SearchCategory = 'all' | 'scripture' | 'books' | 'notes' | 'bookmarks';
  type ScriptureMatch = {
    id: string;
    book_name: string;
    book_code: string;
    chapter_label: string;
    chapter_order: number;
    verse_count: number;
    excerpt: string;
  };
  type PageData = {
    books: SearchBook[];
    databaseAvailable: boolean;
    initialSearch: string;
    scriptureMatches: ScriptureMatch[];
    scriptureSearchAvailable: boolean;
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
  const searchResultsCurrent = $derived(query.trim() === data.initialSearch && query.trim().length >= 2);
  const matchingScripture = $derived(searchResultsCurrent ? (data.scriptureMatches ?? []) : []);
  const matchingBooks = $derived((data.books ?? []).filter((book) =>
    matchesSearch(query, book.display_name, book.usfm_code, book.testament)
  ));
  const matchingNotes = $derived(notes.filter((note) =>
    matchesSearch(query, note.title, note.reference, note.content)
  ));
  const matchingBookmarks = $derived(bookmarks.filter((item) =>
    matchesSearch(query, item.reference, item.label, item.note)
  ));
  const resultCount = $derived(matchingScripture.length + matchingBooks.length + matchingNotes.length + matchingBookmarks.length);
  const noResultsCanBeConfirmed = $derived(category === 'books' || personalDataReady);

  function selectCategory(next: SearchCategory) {
    category = next;
  }
</script>

<svelte:head>
  <title>Search your study | Bible Study</title>
  <meta name="description" content="Search the Bible catalogue and private study notes and bookmarks stored in this browser." />
</svelte:head>

<div class="search-workspace workspace-content">
  <header class="tool-page-header">
    <div class="tool-page-heading">
      <span class="tool-page-kicker">DISCOVER AND RETURN</span>
      <h1>Search your study</h1>
      <p>Find a Bible book or return to something you saved.</p>
    </div>
    <a class="tool-header-link" href="/library">My library <span aria-hidden="true">↗</span></a>
  </header>

  <main class="search-workspace-main">
    <section class="search-command-panel" aria-label="Search the Bible study workspace">
      <form action="/search" method="GET" class="search-command-form" role="search">
        <label class="sr-only" for="global-search-input">Search books, notes and bookmarks</label>
        <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.8" cy="10.8" r="6.8"/><path d="m16 16 5 5"/></svg>
        <input id="global-search-input" name="search" type="search" maxlength="160" bind:value={query} placeholder="Search a book, reference, note or keyword…" autocomplete="off" />
        {#if query}
          <button class="search-clear-input" type="button" aria-label="Clear search" onclick={() => { query = ''; category = 'all'; }}>×</button>
        {/if}
        <button class="search-command-submit" type="submit">Search <span aria-hidden="true">↗</span></button>
      </form>
      <div class="search-command-foot">
        <span><i></i> Catalogue search</span>
        <span><i></i> Private browser-only notes and bookmarks</span>
        <span class="search-command-privacy">Personal data is never sent to the server.</span>
      </div>
    </section>

    {#if !hasQuery}
      <section class="search-welcome" aria-labelledby="search-welcome-heading">
        <div class="search-welcome-symbol" aria-hidden="true">⌕</div>
        <span class="tool-page-kicker">ONE PLACE TO LOOK</span>
        <h2 id="search-welcome-heading">What are you looking for?</h2>
        <p>Search published Scripture, the book catalogue or something from your private study library.</p>
        <div class="search-suggestion-list" aria-label="Suggested searches">
          {#each ['Genesis', 'Psalms', 'John', 'Romans'] as suggestion}
            <button type="button" onclick={() => query = suggestion}>{suggestion}</button>
          {/each}
        </div>
        {#if personalDataReady}
          <div class="search-overview-stats">
            <a href="/notes"><strong>{notes.length}</strong><span>Private notes</span><i>↗</i></a>
            <a href="/bookmarks"><strong>{bookmarks.length}</strong><span>Bookmarks</span><i>↗</i></a>
            <a href="/bible"><strong>{data.books.length}</strong><span>Books in catalogue</span><i>↗</i></a>
          </div>
        {:else}
          <p class="search-local-loading" role="status">Opening your private library…</p>
        {/if}
      </section>
    {:else}
      <section class="search-results-workspace" aria-live="polite">
        <div class="search-results-top">
          <div>
            <span class="tool-page-kicker">SEARCH RESULTS</span>
            <h2>{resultCount} {resultCount === 1 ? 'match' : 'matches'} <em>for “{query.trim()}”</em></h2>
          </div>
          <button class="search-reset-button" type="button" onclick={() => { query = ''; category = 'all'; }}>Clear search</button>
        </div>

        <div class="search-filter-tabs" aria-label="Filter result types">
          <button class:active={category === 'all'} aria-pressed={category === 'all'} onclick={() => selectCategory('all')}>All <span>{resultCount}</span></button>
          <button class:active={category === 'scripture'} aria-pressed={category === 'scripture'} onclick={() => selectCategory('scripture')}>Scripture <span>{matchingScripture.length}</span></button>
          <button class:active={category === 'books'} aria-pressed={category === 'books'} onclick={() => selectCategory('books')}>Bible books <span>{matchingBooks.length}</span></button>
          <button class:active={category === 'notes'} aria-pressed={category === 'notes'} onclick={() => selectCategory('notes')}>My notes <span>{matchingNotes.length}</span></button>
          <button class:active={category === 'bookmarks'} aria-pressed={category === 'bookmarks'} onclick={() => selectCategory('bookmarks')}>Bookmarks <span>{matchingBookmarks.length}</span></button>
        </div>

        {#if category === 'all' || category === 'scripture'}
          {#if matchingScripture.length}
            <section class="search-result-section">
              <div class="search-result-section-heading"><h3>Scripture text · WEBP</h3><span>{matchingScripture.length} results</span></div>
              <div class="search-result-cards">
                {#each matchingScripture as match (match.id)}
                  <a class="search-work-card" href={'/read/' + match.book_code + '/' + match.chapter_order}>
                    <span class="search-work-card-icon" aria-hidden="true">▤</span>
                    <span class="search-work-card-copy">
                      <strong>{match.book_name} {match.chapter_label}</strong>
                      <small>{match.verse_count} source-native verse addresses <i>·</i> WEBP</small>
                      <span>{match.excerpt}</span>
                    </span>
                    <span class="search-work-card-arrow" aria-hidden="true">↗</span>
                  </a>
                {/each}
              </div>
            </section>
          {:else if !data.scriptureSearchAvailable && searchResultsCurrent}
            <p class="search-local-loading" role="status">Scripture text search will be available after the approved WEBP edition is published.</p>
          {:else if searchResultsCurrent && category === 'scripture'}
            <div class="search-empty-results">
              <strong>No Scripture matches</strong>
              <p>Try another word or a shorter phrase.</p>
            </div>
          {/if}
        {/if}

        {#if category === 'all' || category === 'books'}
          {#if matchingBooks.length}
            <section class="search-result-section">
              <div class="search-result-section-heading"><h3>Bible books</h3><span>{matchingBooks.length} results</span></div>
              <div class="search-result-cards">
                {#each matchingBooks as book (book.work_id)}
                  <a class="search-work-card" href={`/bible?book=${encodeURIComponent(book.work_id)}`}>
                    <span class="search-work-card-icon" aria-hidden="true">▤</span>
                    <span class="search-work-card-copy">
                      <strong>{book.display_name}</strong>
                      <small>{getBookCollection(book.usfm_code)?.label ?? (book.testament === 'old' ? 'Old Testament' : 'New Testament')} <i>·</i> {book.usfm_code}</small>
                    </span>
                    <span class="search-work-card-arrow" aria-hidden="true">↗</span>
                  </a>
                {/each}
              </div>
            </section>
          {/if}
        {/if}

        {#if category === 'all' || category === 'notes'}
          {#if matchingNotes.length}
            <section class="search-result-section">
              <div class="search-result-section-heading"><h3>Private study notes</h3><span>{matchingNotes.length} results</span></div>
              <div class="search-result-cards">
                {#each matchingNotes as note (note.id)}
                  <a class="search-work-card" href={`/notes?search=${encodeURIComponent(query.trim())}`}>
                    <span class="search-work-card-icon note" aria-hidden="true">✎</span>
                    <span class="search-work-card-copy">
                      <strong>{note.title}</strong>
                      <small>{note.reference || 'Personal reflection'} <i>·</i> Updated {new Date(note.updatedAt).toLocaleDateString()}</small>
                      <span>{note.content.slice(0, 170)}{note.content.length > 170 ? '…' : ''}</span>
                    </span>
                    <span class="search-work-card-arrow" aria-hidden="true">↗</span>
                  </a>
                {/each}
              </div>
            </section>
          {/if}
        {/if}

        {#if category === 'all' || category === 'bookmarks'}
          {#if matchingBookmarks.length}
            <section class="search-result-section">
              <div class="search-result-section-heading"><h3>Private bookmarks</h3><span>{matchingBookmarks.length} results</span></div>
              <div class="search-result-cards">
                {#each matchingBookmarks as bookmark (bookmark.id)}
                  <a class="search-work-card" href={`/bookmarks?search=${encodeURIComponent(query.trim())}`}>
                    <span class="search-work-card-icon bookmark" aria-hidden="true">◇</span>
                    <span class="search-work-card-copy">
                      <strong>{bookmark.reference}</strong>
                      <small>{bookmark.label || 'Saved Scripture reference'} <i>·</i> Updated {new Date(bookmark.updatedAt).toLocaleDateString()}</small>
                      {#if bookmark.note}<span>{bookmark.note.slice(0, 170)}{bookmark.note.length > 170 ? '…' : ''}</span>{/if}
                    </span>
                    <span class="search-work-card-arrow" aria-hidden="true">↗</span>
                  </a>
                {/each}
              </div>
            </section>
          {/if}
        {/if}

        {#if noResultsCanBeConfirmed && (resultCount === 0 || (category === 'scripture' && searchResultsCurrent && data.scriptureSearchAvailable && matchingScripture.length === 0) || (category === 'books' && matchingBooks.length === 0) || (category === 'notes' && matchingNotes.length === 0) || (category === 'bookmarks' && matchingBookmarks.length === 0))}
          <div class="search-empty-results">
            <strong>No matching results</strong>
            <p>Try a shorter term or switch to another result type.</p>
          </div>
        {/if}

        {#if !personalDataReady}
          <p class="search-local-loading" role="status">Checking private notes and bookmarks in this browser…</p>
        {:else if !personalStorageAvailable}
          <p class="search-local-loading" role="status">Browser storage could not be read. Bible book results are still available.</p>
        {/if}
      </section>
    {/if}

    {#if !data.databaseAvailable}
      <p class="search-local-loading" role="status">The Bible catalogue could not be loaded. Your private notes and bookmarks can still be searched.</p>
    {/if}
  </main>
</div>
