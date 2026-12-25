<script lang="ts">
  type HomeBook = {
    position: number;
    display_name: string;
    work_id: string;
    testament: 'old' | 'new';
    usfm_code: string;
  };

  let { data }: { data: { books: HomeBook[] } } = $props();
  let query = $state('');
  const oldTestamentCount = $derived(data.books.filter((book) => book.testament === 'old').length);
  const newTestamentCount = $derived(data.books.filter((book) => book.testament === 'new').length);
</script>

<svelte:head>
  <title>Bible Study — Explore Scripture with clarity</title>
  <meta name="description" content="Explore the Bible's book catalogue and build a thoughtful, context-aware study habit." />
</svelte:head>

<div class="app-shell">
  <a class="skip-link" href="#home-content">Skip to main content</a>
  <aside class="sidebar">
    <a class="brand" href="/" aria-label="Bible Study home">
      <span class="brand-mark" aria-hidden="true">✦</span>
      <span><strong>Bible Study</strong><small>YOUR SCRIPTURE WORKSPACE</small></span>
    </a>
    <div class="side-label">WORKSPACE</div>
    <nav aria-label="Main navigation">
      <a class="nav-item active" href="/" aria-current="page"><span class="nav-symbol" aria-hidden="true">⌂</span> Overview</a>
      <a class="nav-item" href="/bible"><span class="nav-symbol" aria-hidden="true">▤</span> Bible library</a>
      <a class="nav-item" href="/notes"><span class="nav-symbol" aria-hidden="true">✎</span> Study notes</a>
      <a class="nav-item" href="/bookmarks"><span class="nav-symbol" aria-hidden="true">☆</span> Bookmarks</a>
      <a class="nav-item" href="/library"><span class="nav-symbol" aria-hidden="true">▣</span> My library</a>
    </nav>
    <div class="sidebar-bottom">
      <div class="sidebar-note">
        <span class="note-icon" aria-hidden="true">✧</span>
        <p>Read with care. Explore the context. Let Scripture speak for itself.</p>
      </div>
      <div class="sidebar-foot">PRIVATE STUDY DATA STAYS ON THIS DEVICE</div>
    </div>
  </aside>

  <main class="main-area" id="home-content" tabindex="-1">
    <header class="topbar">
      <div class="breadcrumb">Workspace <span>/</span> Overview</div>
      <a class="upgrade-button" href="/bible">Explore Bible <span aria-hidden="true">↗</span></a>
    </header>

    <div class="content">
      <section class="welcome-row">
        <div class="welcome-copy">
          <div class="eyebrow"><span class="eyebrow-dot"></span> SCRIPTURE, IN CONTEXT</div>
          <h1>A deeper way<br /><em>to explore the Bible.</em></h1>
          <p class="intro">Start with the book. Follow the story. Build understanding one passage at a time.</p>
          <form class="quick-search" action="/bible" method="GET">
            <label class="sr-only" for="home-book-search">Find a Bible book</label>
            <span aria-hidden="true">⌕</span>
            <input id="home-book-search" name="search" type="search" bind:value={query} placeholder="Find a book — try John, Psalms…" />
            <button type="submit">Search <span aria-hidden="true">→</span></button>
          </form>
        </div>
        <div class="welcome-art" aria-hidden="true">
          <div class="sun"></div><div class="arch"></div>
          <div class="book-shape"><div></div><div></div></div>
          <span class="art-star star-one">✳</span><span class="art-star star-two">✦</span>
        </div>
      </section>

      <section class="continue-card" aria-labelledby="start-title">
        <div class="continue-copy">
          <div class="eyebrow light">START EXPLORING</div>
          <h2 id="start-title">The whole story, book by book.</h2>
          <p>Browse the catalogue, search by title, and move between the Old and New Testaments.</p>
          <a class="primary-button" href="/bible">Open the Bible library <span aria-hidden="true">→</span></a>
        </div>
        <div class="verse-art" aria-hidden="true">
          <span class="verse-number">66</span>
          <span class="verse-caption">BOOKS IN THE CATALOGUE</span>
          <div class="verse-lines"><i></i><i></i><i></i></div>
        </div>
      </section>

      <section class="section-block" aria-labelledby="books-title">
        <div class="section-heading">
          <div><div class="eyebrow">THE CANON</div><h2 id="books-title">Explore the Scriptures</h2></div>
          <a class="text-link" href="/bible">View all books <span aria-hidden="true">→</span></a>
        </div>
        {#if data.books.length > 0}
          <div class="book-grid">
            {#each data.books.slice(0, 6) as book}
              <a class="book-card" href="/bible?book={encodeURIComponent(book.work_id)}">
                <span class="book-index">{String(book.position).padStart(2, '0')}</span>
                <span class="book-name">{book.display_name}</span>
                <span class="book-meta">{book.testament === 'old' ? 'Old Testament' : 'New Testament'}</span>
                <span class="book-arrow" aria-hidden="true">↗</span>
              </a>
            {/each}
          </div>
        {:else}
          <div class="catalogue-empty">
            <strong>The catalogue is temporarily unavailable.</strong>
            <p>Try opening the Bible library again in a moment.</p>
            <a class="text-link" href="/bible">Open Bible library →</a>
          </div>
        {/if}
      </section>

      <section class="bottom-grid" aria-label="Catalogue information">
        <article class="daily-card">
          <div class="eyebrow">A SIMPLE STUDY RHYTHM</div>
          <div class="daily-quote">Read. Observe. Understand. Connect.</div>
          <p>Give each passage time. Notice its setting, repeated ideas and place in the wider biblical story.</p>
        </article>
        <article class="progress-card">
          <div class="eyebrow">THE CATALOGUE</div>
          <h3>{data.books.length} books available</h3>
          <p>{oldTestamentCount} Old Testament books and {newTestamentCount} New Testament books are connected to the catalogue.</p>
          <div class="catalogue-stats">
            <span><strong>{oldTestamentCount}</strong> Old Testament</span>
            <span><strong>{newTestamentCount}</strong> New Testament</span>
          </div>
          <a class="text-link" href="/bible">Browse the collection →</a>
        </article>
      </section>

      <footer>Made for thoughtful reading and careful study. <span>Scripture first · Context always</span></footer>
    </div>
  </main>
</div>
