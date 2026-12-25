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
  <title>Bible Study — A place to dwell in Scripture</title>
  <meta name="description" content="Read, explore and study the Bible in its wider story. Keep your personal notes and bookmarks private on this device." />
</svelte:head>

<div class="app-shell editorial-shell">
  <a class="skip-link" href="#home-content">Skip to main content</a>
  <aside class="sidebar">
    <a class="brand" href="/" aria-label="Bible Study home">
      <span class="brand-mark" aria-hidden="true"><svg viewBox="0 0 32 32" fill="none"><path d="M16 3v26M5 11h22M8 7l8-4 8 4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/><path d="M7 11c1 8 4 13 9 17 5-4 8-9 9-17" stroke="currentColor" stroke-width="1.3"/></svg></span>
      <span><strong>Bible Study</strong><small>READ · TRACE · UNDERSTAND</small></span>
    </a>

    <div class="side-label">YOUR WORKSPACE</div>
    <nav aria-label="Main navigation">
      <a class="nav-item active" href="/" aria-current="page"><span class="nav-symbol"><svg viewBox="0 0 24 24"><path d="m3 10 9-7 9 7v10a1 1 0 0 1-1 1h-5v-7h-6v7H4a1 1 0 0 1-1-1z"/></svg></span>Home</a>
      <a class="nav-item" href="/bible"><span class="nav-symbol"><svg viewBox="0 0 24 24"><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v17H6.5A2.5 2.5 0 0 1 4 17.5z"/><path d="M4 6h13M8 8v6m-3-3h6"/></svg></span>Explore Scripture</a>
      <a class="nav-item" href="/library"><span class="nav-symbol"><svg viewBox="0 0 24 24"><path d="M4 5h16v15H4z"/><path d="M8 5V3h8v2M8 9h8M8 13h6"/></svg></span>My library</a>
      <a class="nav-item" href="/search"><span class="nav-symbol"><svg viewBox="0 0 24 24"><circle cx="10.8" cy="10.8" r="6.8"/><path d="m16 16 5 5"/></svg></span>Search everything</a>
    </nav>
    <div class="side-label side-label-second">PERSONAL STUDY</div>
    <nav aria-label="Personal study navigation">
      <a class="nav-item" href="/notes"><span class="nav-symbol"><svg viewBox="0 0 24 24"><path d="M5 3h14v18H5z"/><path d="M8 8h8M8 12h8M8 16h5"/></svg></span>Study notes</a>
      <a class="nav-item" href="/bookmarks"><span class="nav-symbol"><svg viewBox="0 0 24 24"><path d="M6 3h12v18l-6-4-6 4z"/></svg></span>Bookmarks</a>
    </nav>

    <div class="sidebar-bottom">
      <div class="sidebar-note">
        <span class="note-icon" aria-hidden="true">✧</span>
        <p>“Be still, and know…”</p>
        <small>A quiet invitation to read slowly.</small>
      </div>
      <div class="sidebar-foot"><span class="privacy-dot"></span> YOUR STUDY DATA STAYS ON THIS DEVICE</div>
    </div>
  </aside>

  <main class="main-area" id="home-content" tabindex="-1">
    <header class="topbar">
      <div class="breadcrumb">YOUR SPACE <span>/</span> HOME</div>
      <div class="topbar-right">
        <span class="privacy-label"><span class="privacy-dot"></span> PRIVATE BY DESIGN</span>
        <a class="topbar-library" href="/library">My library <span aria-hidden="true">↗</span></a>
      </div>
    </header>

    <div class="content">
      <section class="welcome-row">
        <div class="welcome-copy">
          <div class="eyebrow"><span class="eyebrow-rule"></span> A SPACE FOR SCRIPTURE</div>
          <h1>Come closer<br/><em>to the story.</em></h1>
          <p class="intro">Explore the Bible book by book. Notice the connections. Make room for thoughtful study.</p>
          <form class="quick-search" action="/search" method="GET">
            <label class="sr-only" for="home-book-search">Search books, notes and bookmarks</label>
            <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.8" cy="10.8" r="6.8"/><path d="m16 16 5 5"/></svg>
            <input id="home-book-search" name="search" type="search" bind:value={query} placeholder="Search a Bible book, note or bookmark…" />
            <button type="submit">Search <span aria-hidden="true">↗</span></button>
          </form>
          <div class="search-hint">66 books <span>·</span> Old and New Testaments</div>
        </div>
        <div class="welcome-art" aria-hidden="true">
          <div class="art-orbit orbit-one"></div>
          <div class="art-orbit orbit-two"></div>
          <div class="art-sun"></div>
          <div class="art-arch"></div>
          <div class="art-book"><span></span><span></span><i></i></div>
          <div class="art-star star-one">✳</div>
          <div class="art-star star-two">✦</div>
          <div class="art-caption">A LIVING LIBRARY</div>
        </div>
      </section>

      <section class="feature-card" aria-labelledby="feature-title">
        <div class="feature-text">
          <div class="eyebrow feature-eyebrow"><span class="feature-mark"></span> BEGIN YOUR EXPLORATION</div>
          <h2 id="feature-title">One story.<br/><em>Many connections.</em></h2>
          <p>Start with a book, follow its place in the wider biblical story, and build understanding at your own pace.</p>
          <a class="feature-button" href="/bible">Enter the Bible library <span aria-hidden="true">↗</span></a>
        </div>
        <div class="feature-art" aria-hidden="true">
          <div class="feature-ring ring-a"></div><div class="feature-ring ring-b"></div>
          <div class="feature-cross">✳</div>
          <div class="feature-lines"><i></i><i></i><i></i></div>
          <span>GENESIS → REVELATION</span>
        </div>
        <div class="feature-index" aria-hidden="true">01</div>
      </section>

      <section class="section-block" aria-labelledby="books-title">
        <div class="section-heading">
          <div>
            <div class="eyebrow"><span class="eyebrow-rule"></span> THE CANON</div>
            <h2 id="books-title">A library of 66 books</h2>
            <p class="section-description">Two testaments, one unfolding story.</p>
          </div>
          <a class="text-link" href="/bible">Browse all books <span aria-hidden="true">↗</span></a>
        </div>
        {#if data.books.length > 0}
          <div class="book-grid">
            {#each data.books.slice(0, 6) as book}
              <a class="book-card" href="/bible?book={encodeURIComponent(book.work_id)}">
                <span class="book-index">{String(book.position).padStart(2, '0')}</span>
                <span class="book-name">{book.display_name}</span>
                <span class="book-meta">{book.testament === 'old' ? 'OLD TESTAMENT' : 'NEW TESTAMENT'}</span>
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

      <section class="bottom-grid" aria-label="Study approach and catalogue">
        <article class="daily-card">
          <div class="eyebrow">A THOUGHTFUL STUDY RHYTHM</div>
          <div class="daily-quote">Read slowly.<br/><em>Look closely.</em><br/>Follow the connections.</div>
          <p>Notice setting, repeated ideas, people and places as you explore the text.</p>
        </article>
        <article class="progress-card">
          <div class="eyebrow">THE COLLECTION</div>
          <h3>One canon, two testaments.</h3>
          <p>The current catalogue connects {oldTestamentCount} Old Testament books and {newTestamentCount} New Testament books.</p>
          <div class="testament-bar" aria-label="{oldTestamentCount} Old Testament books and {newTestamentCount} New Testament books">
            <span style="width:{oldTestamentCount / Math.max(data.books.length, 1) * 100}%"></span>
            <i style="width:{newTestamentCount / Math.max(data.books.length, 1) * 100}%"></i>
          </div>
          <div class="catalogue-stats">
            <span><strong>{oldTestamentCount}</strong> Old Testament</span>
            <span><strong>{newTestamentCount}</strong> New Testament</span>
          </div>
          <a class="text-link" href="/bible">Explore the collection <span aria-hidden="true">↗</span></a>
        </article>
      </section>

      <footer><span>Made for careful reading and meaningful discovery.</span><span>Scripture first <i>·</i> Context always</span></footer>
    </div>
  </main>
</div>
