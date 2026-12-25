<script lang="ts">
  import {
    BOOK_COLLECTIONS,
    filterCanonBooks,
    getBookCollection,
    type BookCollectionFilter,
    type CanonBook
  } from '$lib/bible-catalogue';

  type PageData = {
    books: CanonBook[];
    initialBook: string;
    initialSearch: string;
    databaseAvailable: boolean;
  };

  let { data }: { data: PageData } = $props();
  let search = $state(data.initialSearch);
  let testament = $state<'all' | 'old' | 'new'>('all');
  let collection = $state<BookCollectionFilter>('all');
  let selectedId = $state(data.initialBook);

  const filteredBooks = $derived(filterCanonBooks(data.books ?? [], search, testament, collection));
  const selectedBook = $derived(filteredBooks.find((book) => book.work_id === selectedId));
  const selectedCollection = $derived(selectedBook ? getBookCollection(selectedBook.usfm_code) : undefined);

  $effect(() => {
    if (!selectedId && data.initialBook) selectedId = data.initialBook;
    if (filteredBooks.length > 0 && !filteredBooks.some((book) => book.work_id === selectedId)) {
      selectedId = filteredBooks[0].work_id;
    }
  });
</script>

<svelte:head>
  <title>Browse the Bible | Bible Study</title>
  <meta name="description" content="Search and browse the 66 books of the Protestant Bible catalogue." />
</svelte:head>

<div class="library-page">
  <a class="skip-link" href="#reader-content">Skip to selected book</a>
  <header class="reader-header">
    <a class="back-link" href="/">← Overview</a>
    <div class="header-title"><span class="eyebrow">SCRIPTURE LIBRARY</span><h1>Browse the Bible</h1></div>
    <span class="canon-label">Protestant canon · {data.books.length} books · <a href="/search">Search all ↗</a></span>
  </header>

  {#if !data.databaseAvailable}
    <div class="notice" role="status">
      <strong>Catalogue connection unavailable</strong>
      <p>The Bible catalogue could not be loaded. Please try again later.</p>
      <a class="back-link" href="/">Return to overview</a>
    </div>
  {:else}
    <main class="library-layout" id="reader-content" tabindex="-1">
      <aside class="book-browser" aria-label="Bible book catalogue">
        <div class="browser-heading">
          <div><span class="eyebrow">THE CANON</span><h2>Books</h2></div>
          <span class="count">{filteredBooks.length} / {data.books.length}</span>
        </div>

        <label class="search-label" for="book-search">Find a book</label>
        <input id="book-search" class="book-search" type="search" bind:value={search} placeholder="Search books…" autocomplete="off" />

        <p class="filter-caption">BY TESTAMENT</p>
        <div class="filters" aria-label="Filter books by testament">
          <button class:chosen={testament === 'all'} aria-pressed={testament === 'all'} onclick={() => testament = 'all'}>All</button>
          <button class:chosen={testament === 'old'} aria-pressed={testament === 'old'} onclick={() => testament = 'old'}>Old Testament</button>
          <button class:chosen={testament === 'new'} aria-pressed={testament === 'new'} onclick={() => testament = 'new'}>New Testament</button>
        </div>

        <p class="filter-caption">BY COLLECTION</p>
        <div class="filters collection-filters" aria-label="Filter books by collection">
          <button class:chosen={collection === 'all'} aria-pressed={collection === 'all'} onclick={() => collection = 'all'}>All collections</button>
          {#each BOOK_COLLECTIONS as group (group.id)}
            <button
              class:chosen={collection === group.id}
              aria-pressed={collection === group.id}
              onclick={() => collection = group.id}
            >{group.label} <span>{group.usfmCodes.length}</span></button>
          {/each}
        </div>

        <div class="book-list" aria-live="polite">
          {#each filteredBooks as book}
            <button
              class="book-option"
              class:selected={selectedId === book.work_id}
              aria-pressed={selectedId === book.work_id}
              onclick={() => selectedId = book.work_id}
            >
              <span class="book-order">{String(book.position).padStart(2, '0')}</span>
              <span class="book-option-name">{book.display_name}</span>
              <span class="book-testament">{book.testament === 'old' ? 'OT' : 'NT'}</span>
            </button>
          {/each}
          {#if filteredBooks.length === 0}
            <div class="empty-result" role="status">No books match the current filters. <button class="clear-search" onclick={() => { search = ''; testament = 'all'; collection = 'all'; }}>Clear filters</button></div>
          {/if}
        </div>
      </aside>

      <section class="reader-panel" aria-live="polite">
        {#if selectedBook}
          <div class="reader-kicker">{selectedCollection?.label ?? 'BIBLE BOOK'} <span>·</span> {selectedBook.testament === 'old' ? 'OLD TESTAMENT' : 'NEW TESTAMENT'} <span>·</span> BOOK {selectedBook.position}</div>
          <h2>{selectedBook.display_name}</h2>
          {#if selectedCollection}<p class="collection-description">{selectedCollection.description}</p>{/if}
          <p class="book-intro">Explore this book in its place within the wider biblical collection. Chapter navigation will be available when the chapter structure is verified and licensed translation text is ready.</p>
          <div class="context-actions" aria-label="Personal study actions for {selectedBook.display_name}">
            <a href={`/notes?reference=${encodeURIComponent(selectedBook.display_name)}`}>
              <span aria-hidden="true">✎</span>
              <span><strong>Write a study note</strong><small>Start a reflection on {selectedBook.display_name}</small></span>
              <span class="action-arrow" aria-hidden="true">↗</span>
            </a>
            <a href={`/bookmarks?reference=${encodeURIComponent(selectedBook.display_name)}`}>
              <span aria-hidden="true">☆</span>
              <span><strong>Bookmark this book</strong><small>Keep {selectedBook.display_name} in your library</small></span>
              <span class="action-arrow" aria-hidden="true">↗</span>
            </a>
          </div>
          <div class="reader-divider"></div>
          {#if selectedBook.chapter_count > 0}
            <div class="chapter-summary">
              <span class="eyebrow">VERIFIED CHAPTER STRUCTURE</span>
              <strong>{selectedBook.chapter_count} chapters</strong>
              <p>Chapter navigation can be enabled once the approved versification scheme is connected to the reader.</p>
            </div>
          {:else}
            <div class="empty-reader">
              <div class="empty-icon" aria-hidden="true">✧</div>
              <span class="eyebrow">READER CONTENT IN PREPARATION</span>
              <h3>Your reading space is being prepared.</h3>
              <p>The catalogue is connected, but verified chapter structure and licensed translation text have not yet been published. No chapter or verse wording is fabricated.</p>
              <div class="reader-checks">
                <div><span class="check-dot"></span><span>Book catalogue connected</span></div>
                <div><span class="pending-dot"></span><span>Verified chapter data pending</span></div>
                <div><span class="pending-dot"></span><span>Translation publication pending</span></div>
              </div>
            </div>
          {/if}
        {:else}
          <div class="empty-reader"><h3>Select a book</h3><p>Choose a title from the catalogue to view its reader status.</p></div>
        {/if}
      </section>
    </main>
  {/if}

  <footer class="library-footer">Scripture first · Context always <span>Translation text appears only after rights and source review.</span></footer>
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

.context-actions{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:9px;margin-top:23px}
.context-actions a{display:flex;align-items:center;gap:11px;min-height:66px;padding:12px 13px;background:#f8f6ef;border:1px solid #dedacd;color:#344638;text-decoration:none;transition:background .16s,border-color .16s}
.context-actions a:hover{background:#e9ece2;border-color:#b9c4b1}
.context-actions a>span:first-child{width:30px;height:30px;display:grid;place-items:center;background:#e5e9de;color:#52694f;font-size:17px;flex:none}
.context-actions a>span:nth-child(2){display:grid;gap:4px;min-width:0}
.context-actions strong{font-size:10px;font-weight:750}
.context-actions small{font-size:9px;line-height:1.4;color:#878b7d}
.context-actions .action-arrow{margin-left:auto;color:#a18b61;flex:none}
@media(max-width:500px){.context-actions{grid-template-columns:1fr}}
:root[data-theme='dark'] .context-actions a{background:#202d25;border-color:#3b4a40;color:#e6ecdf}
:root[data-theme='dark'] .context-actions a:hover{background:#29392f;border-color:#63755f}
:root[data-theme='dark'] .context-actions a>span:first-child{background:#304236;color:#c7d7bc}
:root[data-theme='dark'] .context-actions small{color:#a5b19f}
:root[data-theme='dark'] .context-actions .action-arrow{color:#c0a779}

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
.filter-caption{margin:14px 0 6px;font-size:8px;font-weight:750;letter-spacing:1.5px;color:#929385}
.collection-filters button span{margin-left:4px;color:#9b9c8e;font-size:8px}
.collection-description{font-family:var(--font-serif);font-size:13px;font-style:italic;line-height:1.6;color:#9a825d;margin:0 0 12px}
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
