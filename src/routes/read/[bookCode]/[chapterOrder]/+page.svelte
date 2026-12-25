<script lang="ts">
  import type { PageData } from './$types';

  let { data }: { data: PageData } = $props();
  const reader = $derived(data.reader);
  const reference = $derived(reader.current.bookName + ' ' + reader.current.chapterLabel);
</script>

<svelte:head>
  <title>{reference} | Bible Study</title>
  <meta name="description" content="Navigate a provisional chapter map while the Scripture publication checks are completed." />
</svelte:head>

<main class="mx-auto min-h-screen w-full max-w-6xl px-4 py-8 sm:px-7 lg:px-10 lg:py-12">
  <a
    class="inline-flex items-center gap-2 text-xs font-semibold text-[var(--accent)] hover:underline"
    href={'/bible?book=' + encodeURIComponent(reader.current.workUsfmCode)}
  >
    <span aria-hidden="true">←</span> Back to {reader.current.bookName}
  </a>

  <header class="mt-8 border border-[var(--line)] bg-[var(--surface-panel)] p-6 sm:p-9">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <span class="text-[9px] font-bold tracking-[0.18em] text-[var(--ink-muted)]">SCRIPTURE READER</span>
      <span class="rounded-full border border-[var(--line)] px-3 py-1.5 text-[9px] font-bold tracking-wide text-[var(--ink-muted)]">
        {reader.indexStatus === 'proposed_not_verified' ? 'PROVISIONAL CHAPTER MAP' : 'CHAPTER MAP REVIEW'}
      </span>
    </div>
    <p class="mt-8 text-sm text-[var(--ink-soft)]">{reader.current.testament === 'old' ? 'OLD TESTAMENT' : 'NEW TESTAMENT'}</p>
    <h1 class="mt-2 font-serif text-4xl font-medium tracking-tight text-[var(--ink)] sm:text-6xl">
      {reader.current.bookName}
    </h1>
    <div class="mt-5 flex flex-wrap items-baseline gap-x-3 gap-y-1">
      <span class="font-serif text-3xl text-[var(--accent)]">Chapter {reader.current.chapterLabel}</span>
      <span class="text-xs text-[var(--ink-muted)]">Chapter {reader.current.chapterOrder} of {reader.chapters.length}</span>
    </div>
    <p class="mt-5 max-w-3xl text-sm leading-7 text-[var(--ink-soft)]">
      This page is a navigation preview only. The chapter map is proposed metadata, not a verified versification scheme.
      It does not establish verse boundaries or a reading-progress denominator.
    </p>
  </header>

  <section class="mt-6 border border-[var(--line)] bg-[var(--surface-card)] p-6 sm:p-8" aria-labelledby="text-unavailable-heading">
    <div class="flex items-start gap-4">
      <span class="grid size-10 shrink-0 place-items-center border border-[var(--line)] bg-[var(--surface-soft)] text-lg text-[var(--accent)]" aria-hidden="true">▤</span>
      <div>
        <h2 id="text-unavailable-heading" class="font-serif text-2xl font-medium text-[var(--ink)]">Scripture text is not available yet</h2>
        <p class="mt-3 max-w-3xl text-sm leading-7 text-[var(--ink-soft)]">
          No translation text is displayed on this preview page. A translation will appear here only after its exact edition,
          publication territory, source structure and import have passed the project’s approval gates.
        </p>
      </div>
    </div>
  </section>

  <section class="mt-6 border border-[var(--line)] bg-[var(--surface-panel)] p-5 sm:p-7" aria-labelledby="chapter-list-heading">
    <div class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <span class="text-[9px] font-bold tracking-[0.18em] text-[var(--ink-muted)]">CHAPTER NAVIGATION</span>
        <h2 id="chapter-list-heading" class="mt-2 font-serif text-2xl font-medium text-[var(--ink)]">All chapters</h2>
      </div>
      <span class="text-xs text-[var(--ink-muted)]">{reader.chapters.length} provisional entries</span>
    </div>

    <nav class="mt-5 grid grid-cols-[repeat(auto-fill,minmax(2.75rem,1fr))] gap-2" aria-label={reader.current.bookName + ' chapter navigation'}>
      {#each reader.chapters as chapter (chapter.id)}
        <a
          href={'/read/' + reader.current.workUsfmCode + '/' + chapter.chapterOrder}
          aria-label={reader.current.bookName + ' chapter ' + chapter.chapterLabel}
          aria-current={chapter.id === reader.current.id ? 'page' : undefined}
          class="grid min-h-11 place-items-center border border-[var(--line)] bg-[var(--surface-card)] text-xs font-semibold text-[var(--ink-soft)] transition-colors hover:border-[var(--accent)] hover:bg-[var(--accent-soft)] hover:text-[var(--ink)] aria-[current=page]:border-[var(--accent)] aria-[current=page]:bg-[var(--accent-soft)] aria-[current=page]:text-[var(--ink)]"
        >{chapter.chapterLabel}</a>
      {/each}
    </nav>
  </section>

  <nav class="mt-6 flex items-center justify-between gap-4" aria-label="Previous and next chapter">
    {#if reader.previous}
      <a
        href={'/read/' + reader.current.workUsfmCode + '/' + reader.previous.chapterOrder}
        class="border border-[var(--line)] bg-[var(--surface-panel)] px-4 py-3 text-xs font-semibold text-[var(--ink)] hover:border-[var(--accent)]"
      >← Chapter {reader.previous.chapterLabel}</a>
    {:else}
      <span></span>
    {/if}
    {#if reader.next}
      <a
        href={'/read/' + reader.current.workUsfmCode + '/' + reader.next.chapterOrder}
        class="border border-[var(--line)] bg-[var(--surface-panel)] px-4 py-3 text-xs font-semibold text-[var(--ink)] hover:border-[var(--accent)]"
      >Chapter {reader.next.chapterLabel} →</a>
    {:else}
      <span></span>
    {/if}
  </nav>

  <div class="mt-8 flex flex-wrap gap-3 border-t border-[var(--line)] pt-6">
    <a
      class="border border-[var(--line)] px-4 py-3 text-xs font-semibold text-[var(--accent)] hover:bg-[var(--accent-soft)]"
      href={'/notes?reference=' + encodeURIComponent(reference)}
    >Write a study note ↗</a>
    <a
      class="border border-[var(--line)] px-4 py-3 text-xs font-semibold text-[var(--accent)] hover:bg-[var(--accent-soft)]"
      href={'/bookmarks?reference=' + encodeURIComponent(reference)}
    >Save this reference ↗</a>
  </div>

  <p class="mt-8 text-center text-[10px] leading-6 text-[var(--ink-muted)]">
    Navigation preview only · Verse mapping, licensed text and reading progress remain gated.
  </p>
</main>
