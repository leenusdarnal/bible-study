<script lang="ts">
  import {
    BOOK_COLLECTIONS,
    filterCanonBooks,
    getBookCollection,
    type BookCollectionFilter,
    type CanonBook
  } from '$lib/bible-catalogue';

  import { CHAPTER_INDEX_STATUS, listBookChapterIdentities } from '$lib/scripture/chapter-index';

  type PageData = {
    books: CanonBook[];
    initialBook: string;
    initialSearch: string;
    databaseAvailable: boolean;
    webpAvailable: boolean;
    sourceNativeChapters: Array<{
      id: string;
      book_code: string;
      chapter_label: string;
      chapter_order: number;
    }>;
  };

  let { data }: { data: PageData } = $props();
  let search = $state(data.initialSearch);
  let testament = $state<'all' | 'old' | 'new'>('all');
  let collection = $state<BookCollectionFilter>('all');
  let selectedId = $state(data.initialBook);

  const filteredBooks = $derived(filterCanonBooks(data.books ?? [], search, testament, collection));
  const selectedBook = $derived(filteredBooks.find((book) => book.work_id === selectedId));
  const selectedCollection = $derived(selectedBook ? getBookCollection(selectedBook.usfm_code) : undefined);
  const selectedChapters = $derived(
    selectedBook
      ? data.webpAvailable
        ? data.sourceNativeChapters
            .filter((chapter) => chapter.book_code === selectedBook.usfm_code)
            .map((chapter) => ({
              id: chapter.id,
              chapterLabel: chapter.chapter_label,
              chapterOrder: chapter.chapter_order
            }))
        : listBookChapterIdentities(selectedBook.usfm_code)
      : []
  );

  $effect(() => {
    if (!selectedId && data.initialBook) selectedId = data.initialBook;
    if (filteredBooks.length > 0 && !filteredBooks.some((book) => book.work_id === selectedId)) {
      selectedId = filteredBooks[0].work_id;
    }
  });
</script>

<svelte:head>
  <title>Explore Scripture | Bible Study</title>
  <meta name="description" content="Explore the 66 books of the Protestant Bible by testament and collection." />
</svelte:head>

<div class="bible-workspace">
  <a class="skip-link" href="#bible-catalogue">Skip to the Bible catalogue</a>

  <header class="bible-page-heading">
    <div>
      <span class="bible-kicker">THE SCRIPTURE LIBRARY</span>
      <h1>Explore the Bible</h1>
      <p>Move through the books and discover how the biblical library is arranged.</p>
    </div>
    <div class="bible-heading-actions">
      <span class="bible-canon-badge"><strong>{data.books.length}</strong> books <i>·</i> Protestant canon</span>
      <a href="/search" class="bible-search-link"><span aria-hidden="true">⌕</span> Search everything</a>
    </div>
  </header>

  {#if !data.databaseAvailable}
    <main class="bible-unavailable" role="status">
      <span class="bible-empty-symbol" aria-hidden="true">▤</span>
      <h2>The catalogue is unavailable</h2>
      <p>The Bible catalogue could not be loaded just now. Your private notes and bookmarks remain available in your library.</p>
      <a href="/library">Open my library ↗</a>
    </main>
  {:else}
    <main class="bible-explorer-layout" id="bible-catalogue" tabindex="-1">
      <aside class="catalogue-panel" aria-label="Bible book catalogue">
        <div class="catalogue-panel-heading">
          <div>
            <span class="bible-kicker">THE CANON</span>
            <h2>Books</h2>
          </div>
          <span class="catalogue-result-count">{filteredBooks.length}<i>/</i>{data.books.length}</span>
        </div>

        <label class="bible-search-label" for="book-search">Find a book</label>
        <div class="bible-search-field">
          <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.8" cy="10.8" r="6.8"/><path d="m16 16 5 5"/></svg>
          <input id="book-search" type="search" bind:value={search} placeholder="Search by book name…" autocomplete="off" />
          {#if search}
            <button type="button" aria-label="Clear book search" onclick={() => search = ''}>×</button>
          {/if}
        </div>

        <div class="bible-filter-section">
          <span class="bible-filter-label">TESTAMENT</span>
          <div class="bible-segmented-filter" aria-label="Filter by testament">
            <button class:active={testament === 'all'} aria-pressed={testament === 'all'} onclick={() => testament = 'all'}>All</button>
            <button class:active={testament === 'old'} aria-pressed={testament === 'old'} onclick={() => testament = 'old'}>Old</button>
            <button class:active={testament === 'new'} aria-pressed={testament === 'new'} onclick={() => testament = 'new'}>New</button>
          </div>
        </div>

        <div class="bible-filter-section">
          <span class="bible-filter-label">COLLECTIONS</span>
          <div class="bible-collection-filters" aria-label="Filter by collection">
            <button class:active={collection === 'all'} aria-pressed={collection === 'all'} onclick={() => collection = 'all'}>All collections</button>
            {#each BOOK_COLLECTIONS as group (group.id)}
              <button class:active={collection === group.id} aria-pressed={collection === group.id} onclick={() => collection = group.id}>
                <span>{group.label}</span><small>{group.usfmCodes.length}</small>
              </button>
            {/each}
          </div>
        </div>

        <div class="bible-book-list-heading">
          <span>BOOKS</span>
          <span>{filteredBooks.length} shown</span>
        </div>
        <div class="bible-book-list" aria-live="polite">
          {#each filteredBooks as book (book.work_id)}
            <button
              class="bible-book-option"
              class:active={selectedId === book.work_id}
              aria-pressed={selectedId === book.work_id}
              onclick={() => selectedId = book.work_id}
            >
              <span class="bible-book-order">{String(book.position).padStart(2, '0')}</span>
              <span class="bible-book-option-name">{book.display_name}</span>
              <span class="bible-book-testament">{book.testament === 'old' ? 'OT' : 'NT'}</span>
              <span class="bible-book-option-arrow" aria-hidden="true">↗</span>
            </button>
          {/each}
          {#if filteredBooks.length === 0}
            <div class="bible-no-books" role="status">
              <strong>No books found</strong>
              <p>Try another search or clear your filters.</p>
              <button type="button" onclick={() => { search = ''; testament = 'all'; collection = 'all'; }}>Clear all filters</button>
            </div>
          {/if}
        </div>
      </aside>

      <section class="selected-book-panel" aria-live="polite">
        {#if selectedBook}
          <div class="selected-book-topline">
            <span class="bible-kicker">SELECTED BOOK</span>
            <span class="selected-book-number">BOOK {String(selectedBook.position).padStart(2, '0')} <i>·</i> 66</span>
          </div>

          <div class="selected-book-hero">
            <div class="selected-book-identity">
              <div class="selected-book-tags">
                <span>{selectedBook.testament === 'old' ? 'OLD TESTAMENT' : 'NEW TESTAMENT'}</span>
                {#if selectedCollection}<span>{selectedCollection.label.toUpperCase()}</span>{/if}
              </div>
              <h2>{selectedBook.display_name}</h2>
              {#if selectedCollection}
                <p class="selected-book-collection-description">{selectedCollection.description}</p>
              {/if}
            </div>
            <div class="selected-book-monogram" aria-hidden="true">
              <span>{String(selectedBook.position).padStart(2, '0')}</span>
              <i></i>
            </div>
          </div>

          <p class="selected-book-description">
            Explore {selectedBook.display_name} in its place within the wider biblical library. Use the personal study tools to record observations and save this book for later.
          </p>

          <div class="selected-book-actions">
            <a href={`/notes?reference=${encodeURIComponent(selectedBook.display_name)}`} class="selected-book-action primary">
              <span class="selected-book-action-icon" aria-hidden="true">✎</span>
              <span><strong>Start a study note</strong><small>Record an observation about {selectedBook.display_name}</small></span>
              <span class="selected-book-action-arrow" aria-hidden="true">↗</span>
            </a>
            <a href={`/bookmarks?reference=${encodeURIComponent(selectedBook.display_name)}`} class="selected-book-action">
              <span class="selected-book-action-icon" aria-hidden="true">◇</span>
              <span><strong>Save to bookmarks</strong><small>Keep this book in your personal library</small></span>
              <span class="selected-book-action-arrow" aria-hidden="true">↗</span>
            </a>
          </div>

          <section class="mt-7 border border-[var(--line)] bg-[var(--surface-card)] p-4 sm:p-5" aria-labelledby="chapter-preview-heading">
            <div class="flex flex-wrap items-center justify-between gap-3">
              <div>
                <span class="bible-kicker">CHAPTER NAVIGATION</span>
                <h3 id="chapter-preview-heading" class="mt-2 font-serif text-xl font-medium text-[var(--ink)]">Browse chapters</h3>
              </div>
              {#if data.webpAvailable}
                <span class="rounded-full border border-[var(--line)] px-3 py-1 text-[9px] font-bold tracking-wide text-[var(--accent)]">
                  WEBP · SOURCE VERIFIED
                </span>
              {:else}
                <span class="rounded-full border border-[var(--line)] px-3 py-1 text-[9px] font-bold tracking-wide text-[var(--ink-muted)]">
                  {CHAPTER_INDEX_STATUS === 'proposed_not_verified' ? 'PROPOSED · NOT VERIFIED' : 'REVIEW STATUS'}
                </span>
              {/if}
            </div>
            <p class="mt-3 max-w-2xl text-xs leading-6 text-[var(--ink-soft)]">
              {#if data.webpAvailable}
                These chapter identities come directly from the published World English Bible Updated source scheme. They are not mapped to KJV or another translation.
              {:else}
                This chapter map is a navigation preview based on proposed chapter-count metadata. It is not a verified versification scheme and must not be used for Scripture text, verse mapping or reading-progress totals.
              {/if}
            </p>
            <nav class="mt-4 grid grid-cols-[repeat(auto-fill,minmax(2.65rem,1fr))] gap-2" aria-label={selectedBook.display_name + ' chapter navigation preview'}>
              {#each selectedChapters as chapter (chapter.id)}
                <a
                  href={'/read/' + selectedBook.usfm_code + '/' + chapter.chapterOrder}
                  aria-label={'Open ' + selectedBook.display_name + ' chapter ' + chapter.chapterLabel}
                  class="grid min-h-10 place-items-center border border-[var(--line)] bg-[var(--surface-panel)] text-xs font-semibold text-[var(--ink-soft)] transition-colors hover:border-[var(--accent)] hover:bg-[var(--accent-soft)] hover:text-[var(--ink)]"
                >{chapter.chapterLabel}</a>
              {/each}
            </nav>
          </section>

          <div class="selected-book-divider"></div>

          <section class="reader-readiness" aria-labelledby="reader-readiness-heading">
            <div class="reader-readiness-heading">
              <div>
                <span class="bible-kicker">READING SPACE</span>
                <h3 id="reader-readiness-heading">Your reading space</h3>
              </div>
              <span class="reader-readiness-status"><i></i> {data.webpAvailable ? 'WEBP AVAILABLE' : 'IN PREPARATION'}</span>
            </div>

            {#if selectedBook.chapter_count > 0}
              <div class="reader-chapter-count">
                <strong>{selectedBook.chapter_count}</strong>
                <span>{data.webpAvailable ? 'source-native WEBP chapters' : 'chapters in the verified index'}</span>
              </div>
            {/if}

            <p class="reader-readiness-copy">
              {#if data.webpAvailable}
                The published WEBP edition is available in its own source-native chapter scheme. Other editions will use separate rights and versification checks.
              {:else}
                The catalogue entry is ready. Chapter navigation and Scripture text will appear after the chapter identity and translation publication checks are complete.
              {/if}
            </p>
            <div class="reader-readiness-checks">
              <span><i class="ready"></i> Book catalogue connected</span>
              <span><i class={data.webpAvailable ? 'ready' : ''}></i> {data.webpAvailable ? 'WEBP source structure verified' : 'Chapter structure and versification'}</span>
              <span><i class={data.webpAvailable ? 'ready' : ''}></i> {data.webpAvailable ? 'WEBP public-domain edition available' : 'Translation text publication'}</span>
            </div>
            {#if data.webpAvailable && selectedChapters[0]}
              <a class="selected-book-action primary mt-5" href={'/read/' + selectedBook.usfm_code + '/1'}>
                <span class="selected-book-action-icon" aria-hidden="true">▤</span>
                <span><strong>Open {selectedBook.display_name}</strong><small>Read the published WEBP edition · Chapter 1</small></span>
                <span class="selected-book-action-arrow" aria-hidden="true">↗</span>
              </a>
            {/if}
          </section>
        {:else}
          <div class="selected-book-empty">
            <span class="bible-empty-symbol" aria-hidden="true">▤</span>
            <h2>Select a book to explore</h2>
            <p>Choose a title from the catalogue to see its collection and available study actions.</p>
          </div>
        {/if}
      </section>
    </main>
  {/if}

  <footer class="bible-page-footer">
    <span>Scripture first <i>·</i> Context always</span>
    <span>Translation text appears only after rights and source review.</span>
  </footer>
</div>
