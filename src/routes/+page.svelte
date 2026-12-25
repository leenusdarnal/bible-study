<script lang="ts">
  import { onMount } from 'svelte';
  import {
    BOOKMARKS_STORAGE_KEY,
    parseBookmarks,
    type ScriptureBookmark
  } from '$lib/bookmarks';
  import {
    STUDY_NOTES_STORAGE_KEY,
    parseStudyNotes,
    type StudyNote
  } from '$lib/study-notes';

  type HomeBook = {
    position: number;
    display_name: string;
    work_id: string;
    testament: 'old' | 'new';
    usfm_code: string;
  };

  let { data }: { data: { books: HomeBook[] } } = $props();
  let query = $state('');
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

  const oldTestamentCount = $derived(data.books.filter((book) => book.testament === 'old').length);
  const newTestamentCount = $derived(data.books.filter((book) => book.testament === 'new').length);
  const featuredPositions = [1, 19, 40, 43, 45, 66];
  const featuredBooks = $derived(
    featuredPositions
      .map((position) => data.books.find((book) => book.position === position))
      .filter((book): book is HomeBook => Boolean(book))
  );
</script>

<svelte:head>
  <title>Bible Study — Your Scripture workspace</title>
  <meta name="description" content="Explore the Bible, organise your study notes and save Scripture references in a private workspace." />
</svelte:head>

<div class="home-workspace">
  <a class="skip-link" href="#home-main">Skip to main content</a>

  <main id="home-main" tabindex="-1">
    <section class="home-hero" aria-labelledby="home-title">
      <div class="home-hero-copy">
        <div class="home-eyebrow"><span></span> A SPACE TO READ, TRACE AND UNDERSTAND</div>
        <h1 id="home-title">Study Scripture.<br/><em>See the whole story.</em></h1>
        <p class="home-intro">
          Explore the books of the Bible, notice how the story unfolds, and keep your own reflections close at hand.
        </p>

        <form class="home-search" action="/search" method="GET" role="search">
          <label class="sr-only" for="home-search-input">Search Bible books, notes and bookmarks</label>
          <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.8" cy="10.8" r="6.8"/><path d="m16 16 5 5"/></svg>
          <input id="home-search-input" name="search" type="search" bind:value={query} maxlength="160" placeholder="Search a book, a note or a reference…" />
          <button type="submit">Search <span aria-hidden="true">↗</span></button>
        </form>

        <div class="home-hero-links">
          <a href="/bible" class="home-primary-link">Explore the Bible <span aria-hidden="true">↗</span></a>
          <a href="/library" class="home-secondary-link">Open my library</a>
        </div>
      </div>

      <div class="home-hero-visual" aria-hidden="true">
        <div class="home-visual-orbit orbit-a"></div>
        <div class="home-visual-orbit orbit-b"></div>
        <div class="home-visual-disc"></div>
        <div class="home-visual-arch"></div>
        <div class="home-visual-book">
          <span class="book-page page-left"></span>
          <span class="book-page page-right"></span>
          <span class="book-spine"></span>
        </div>
        <span class="home-visual-caption">FROM GENESIS TO REVELATION</span>
        <span class="home-visual-star star-a">✳</span>
        <span class="home-visual-star star-b">✦</span>
      </div>
    </section>

    <section class="home-stat-row" aria-label="Your Bible study workspace">
      <div class="home-stat"><span class="home-stat-number">{data.books.length}</span><span class="home-stat-label">Books in the catalogue</span></div>
      <div class="home-stat"><span class="home-stat-number">{oldTestamentCount} <i>/</i> {newTestamentCount}</span><span class="home-stat-label">Old and New Testament</span></div>
      <div class="home-stat">
        <span class="home-stat-number">{personalDataReady ? notes.length : '—'}</span>
        <span class="home-stat-label">Private study notes</span>
      </div>
      <div class="home-stat">
        <span class="home-stat-number">{personalDataReady ? bookmarks.length : '—'}</span>
        <span class="home-stat-label">Saved bookmarks</span>
      </div>
    </section>

    <section class="home-section home-explore" aria-labelledby="explore-heading">
      <div class="home-section-heading">
        <div>
          <span class="home-kicker">YOUR NEXT STEP</span>
          <h2 id="explore-heading">Explore your study space</h2>
          <p>Move from discovering Scripture to keeping what you learn.</p>
        </div>
        <a class="home-inline-link" href="/library">View my library <span aria-hidden="true">↗</span></a>
      </div>

      <div class="home-action-grid">
        <a href="/bible" class="home-action-card action-scripture">
          <span class="home-action-icon" aria-hidden="true">▤</span>
          <span class="home-action-meta">66 BOOKS · 7 COLLECTIONS</span>
          <strong>Explore Scripture</strong>
          <span class="home-action-description">Browse the canon by testament, collection or book.</span>
          <span class="home-action-arrow" aria-hidden="true">↗</span>
        </a>
        <a href="/search" class="home-action-card action-search">
          <span class="home-action-icon" aria-hidden="true">⌕</span>
          <span class="home-action-meta">ONE PLACE TO LOOK</span>
          <strong>Search everything</strong>
          <span class="home-action-description">Find book names and return to your saved study.</span>
          <span class="home-action-arrow" aria-hidden="true">↗</span>
        </a>
        <a href="/notes" class="home-action-card action-notes">
          <span class="home-action-icon" aria-hidden="true">✎</span>
          <span class="home-action-meta">YOUR REFLECTIONS</span>
          <strong>Study notes</strong>
          <span class="home-action-description">Record observations and organise your thoughts.</span>
          <span class="home-action-count">{personalDataReady ? notes.length : '—'}</span>
        </a>
        <a href="/bookmarks" class="home-action-card action-bookmarks">
          <span class="home-action-icon" aria-hidden="true">◇</span>
          <span class="home-action-meta">RETURN TO A PASSAGE</span>
          <strong>Bookmarks</strong>
          <span class="home-action-description">Save references with labels and personal context.</span>
          <span class="home-action-count">{personalDataReady ? bookmarks.length : '—'}</span>
        </a>
      </div>
      {#if !personalStorageAvailable}
        <p class="home-storage-warning" role="status">Private browser storage could not be read. Your Bible catalogue is still available.</p>
      {/if}
    </section>

    <section class="home-section home-books" aria-labelledby="featured-books-heading">
      <div class="home-section-heading">
        <div>
          <span class="home-kicker">A FEW PLACES TO BEGIN</span>
          <h2 id="featured-books-heading">Open a book</h2>
          <p>A small selection from across the biblical library.</p>
        </div>
        <a class="home-inline-link" href="/bible">Browse all {data.books.length} books <span aria-hidden="true">↗</span></a>
      </div>

      {#if featuredBooks.length > 0}
        <div class="home-book-grid">
          {#each featuredBooks as book (book.work_id)}
            <a class="home-book-card" href={`/bible?book=${encodeURIComponent(book.work_id)}`}>
              <span class="home-book-number">{String(book.position).padStart(2, '0')}</span>
              <span class="home-book-testament">{book.testament === 'old' ? 'OLD TESTAMENT' : 'NEW TESTAMENT'}</span>
              <strong>{book.display_name}</strong>
              <span class="home-book-open" aria-hidden="true">↗</span>
            </a>
          {/each}
        </div>
      {:else}
        <div class="home-empty-catalogue">
          <strong>The Bible catalogue is temporarily unavailable.</strong>
          <p>Try browsing the full catalogue again.</p>
          <a href="/bible">Open the Bible library ↗</a>
        </div>
      {/if}
    </section>

    <section class="home-bottom-grid" aria-label="Study principles and privacy">
      <article class="home-principle-card">
        <span class="home-kicker">A THOUGHTFUL RHYTHM</span>
        <h2>Read carefully.<br/><em>Notice the connections.</em></h2>
        <p>Start with the book and its setting. Follow repeated ideas and keep observations that help you understand the wider story.</p>
      </article>
      <article class="home-privacy-card">
        <span class="home-privacy-mark" aria-hidden="true">✓</span>
        <div>
          <span class="home-kicker">PRIVATE BY DESIGN</span>
          <h2>Your study stays yours.</h2>
          <p>Your notes and bookmarks stay in this browser. Export backups from their individual pages to keep a copy.</p>
          <a class="home-inline-link" href="/library">Manage my study data <span aria-hidden="true">↗</span></a>
        </div>
      </article>
    </section>

    <footer class="home-footer">
      <span>Bible Study <i>·</i> Scripture first, context always.</span>
      <span>{data.books.length} books <i>·</i> Personal study stored on this device</span>
    </footer>
  </main>
</div>
