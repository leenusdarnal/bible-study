<script lang="ts">
  import type { PageData } from './$types';
  import type { StructuredContentNode } from '$lib/scripture/content-tree';

  let { data }: { data: PageData } = $props();
  const reader = $derived(data.reader);
  const publishedChapter = $derived(data.publishedChapter);
  const reference = $derived(reader.current.bookName + ' ' + reader.current.chapterLabel);

  function sourceMarker(node: StructuredContentNode): string {
    return node.source_marker || 'unknown';
  }
</script>

<svelte:head>
  <title>{reference} | Bible Study</title>
  <meta
    name="description"
    content={publishedChapter
      ? 'Read the World English Bible Updated in its original source-native chapter structure.'
      : 'Navigate a provisional chapter map while Scripture publication checks are completed.'}
  />
</svelte:head>

{#snippet renderNode(node: StructuredContentNode)}
  {#if node.node_type === 'text'}
    {node.text_content}
  {:else if node.node_type === 'milestone'}
    {#if node.attributes._registry_semantic === 'verse_boundary'}
      <sup
        class="mx-0.5 select-none align-super text-[0.68em] font-semibold text-[var(--accent)]"
        data-source-marker={sourceMarker(node)}
      >{String(node.attributes.number ?? node.attributes.sid ?? '')}</sup>
    {/if}
  {:else if node.node_type === 'break'}
    <br />
  {:else if node.node_type === 'footnote'}
    <details class="group mx-0.5 inline align-baseline">
      <summary
        class="inline cursor-pointer list-none rounded px-1 text-[0.7em] font-semibold text-[var(--accent)] underline decoration-dotted underline-offset-2"
        aria-label="Show source footnote"
        title="Show source footnote"
      >†</summary>
      <span class="my-2 block border-l-2 border-[var(--accent)] bg-[var(--surface-soft)] px-3 py-2 text-xs leading-6 text-[var(--ink-soft)]">
        <strong class="mb-1 block text-[10px] uppercase tracking-wide text-[var(--ink-muted)]">Source footnote</strong>
        {#each node.children as child (child.id)}
          {@render renderNode(child)}
        {/each}
      </span>
    </details>
  {:else if node.node_type === 'cross_reference'}
    <details class="group mx-0.5 inline align-baseline">
      <summary
        class="inline cursor-pointer list-none rounded px-1 text-[0.7em] font-semibold text-[var(--accent)] underline decoration-dotted underline-offset-2"
        aria-label="Show source cross-reference"
        title="Show source cross-reference"
      >↗</summary>
      <span class="my-2 block border-l-2 border-[var(--line)] bg-[var(--surface-soft)] px-3 py-2 text-xs leading-6 text-[var(--ink-soft)]">
        <strong class="mb-1 block text-[10px] uppercase tracking-wide text-[var(--ink-muted)]">Cross-reference</strong>
        {#each node.children as child (child.id)}
          {@render renderNode(child)}
        {/each}
      </span>
    </details>
  {:else if node.node_type === 'unknown_marker'}
    <span
      class="decoration-dotted underline decoration-[var(--ink-muted)] underline-offset-2"
      data-source-marker={sourceMarker(node)}
      title={'Preserved source marker: ' + sourceMarker(node)}
    >
      {#each node.children as child (child.id)}
        {@render renderNode(child)}
      {/each}
      {#if node.text_content}{node.text_content}{/if}
    </span>
  {:else if node.node_type === 'span'}
    <span data-source-marker={sourceMarker(node)}>
      {#each node.children as child (child.id)}
        {@render renderNode(child)}
      {/each}
    </span>
  {:else}
    <span data-source-marker={sourceMarker(node)}>
      {#each node.children as child (child.id)}
        {@render renderNode(child)}
      {/each}
    </span>
  {/if}
{/snippet}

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
      {#if publishedChapter}
        <span class="rounded-full border border-[var(--line)] px-3 py-1.5 text-[9px] font-bold tracking-wide text-[var(--accent)]">
          PUBLISHED · SOURCE-NATIVE WEBP
        </span>
      {:else}
        <span class="rounded-full border border-[var(--line)] px-3 py-1.5 text-[9px] font-bold tracking-wide text-[var(--ink-muted)]">
          PROVISIONAL CHAPTER MAP
        </span>
      {/if}
    </div>
    <p class="mt-8 text-sm text-[var(--ink-soft)]">{reader.current.testament === 'old' ? 'OLD TESTAMENT' : 'NEW TESTAMENT'}</p>
    <h1 class="mt-2 font-serif text-4xl font-medium tracking-tight text-[var(--ink)] sm:text-6xl">
      {reader.current.bookName}
    </h1>
    <div class="mt-5 flex flex-wrap items-baseline gap-x-3 gap-y-1">
      <span class="font-serif text-3xl text-[var(--accent)]">Chapter {reader.current.chapterLabel}</span>
      <span class="text-xs text-[var(--ink-muted)]">
        Chapter {reader.current.chapterOrder} of {reader.chapters.length}
      </span>
    </div>
    {#if publishedChapter}
      <p class="mt-5 text-xs leading-6 text-[var(--ink-muted)]">
        {data.editionName} · eBible.org · Public domain · Unchanged source text
      </p>
      <p class="mt-2 text-[10px] leading-5 text-[var(--ink-muted)]">
        Original wording, punctuation, paragraph order, footnotes and cross-references are preserved.
      </p>
    {:else}
      <p class="mt-5 max-w-3xl text-sm leading-7 text-[var(--ink-soft)]">
        This page is a navigation preview only. The chapter map is proposed metadata, not a verified versification scheme.
        It does not establish verse boundaries or a reading-progress denominator.
      </p>
    {/if}
  </header>

  {#if publishedChapter}
    <article class="mt-6 border border-[var(--line)] bg-[var(--surface-card)] px-5 py-7 sm:px-9 sm:py-10" aria-label={reference + ' Scripture text'}>
      <div class="mx-auto max-w-3xl">
        {#each publishedChapter.content_blocks as block (block.id)}
          {#if block.block_type === 'section_heading' || block.block_type === 'chapter_heading'}
            <h2 class="mb-4 mt-8 font-serif text-xl font-semibold leading-snug text-[var(--ink)] first:mt-0">
              {#each block.nodes as node (node.id)}
                {@render renderNode(node)}
              {/each}
            </h2>
          {:else if block.block_type === 'poetry_line_group'}
            <p class="my-4 whitespace-pre-wrap pl-5 font-serif text-base leading-8 text-[var(--ink)] sm:pl-8">
              {#each block.nodes as node (node.id)}
                {@render renderNode(node)}
              {/each}
            </p>
          {:else if block.block_type === 'list'}
            <div class="my-3 pl-5 text-sm leading-8 text-[var(--ink)]">
              {#each block.nodes as node (node.id)}
                {@render renderNode(node)}
              {/each}
            </div>
          {:else if block.block_type === 'book_intro' || block.block_type === 'peripheral'}
            <div class="my-5 border-l-2 border-[var(--line)] pl-4 text-sm leading-7 text-[var(--ink-soft)]">
              {#each block.nodes as node (node.id)}
                {@render renderNode(node)}
              {/each}
            </div>
          {:else}
            <p class="my-3 whitespace-pre-wrap font-serif text-base leading-8 text-[var(--ink)]">
              {#each block.nodes as node (node.id)}
                {@render renderNode(node)}
              {/each}
            </p>
          {/if}
        {/each}
      </div>
      <footer class="mx-auto mt-10 max-w-3xl border-t border-[var(--line)] pt-5 text-[10px] leading-5 text-[var(--ink-muted)]">
        Source: {publishedChapter.source.source_id} · {data.sourceMember} · Chapter integrity verified before display.
      </footer>
    </article>
  {:else}
    <section class="mt-6 border border-[var(--line)] bg-[var(--surface-card)] p-6 sm:p-8" aria-labelledby="text-unavailable-heading">
      <div class="flex items-start gap-4">
        <span class="grid size-10 shrink-0 place-items-center border border-[var(--line)] bg-[var(--surface-soft)] text-lg text-[var(--accent)]" aria-hidden="true">▤</span>
        <div>
          <h2 id="text-unavailable-heading" class="font-serif text-2xl font-medium text-[var(--ink)]">Scripture text is not available yet</h2>
          <p class="mt-3 max-w-3xl text-sm leading-7 text-[var(--ink-soft)]">
            No translation text is displayed on this preview page. The reader will use a published, source-native WEBP edition only after the approved import is complete and verified.
          </p>
        </div>
      </div>
    </section>
  {/if}

  <section class="mt-6 border border-[var(--line)] bg-[var(--surface-panel)] p-5 sm:p-7" aria-labelledby="chapter-list-heading">
    <div class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <span class="text-[9px] font-bold tracking-[0.18em] text-[var(--ink-muted)]">CHAPTER NAVIGATION</span>
        <h2 id="chapter-list-heading" class="mt-2 font-serif text-2xl font-medium text-[var(--ink)]">All chapters</h2>
      </div>
      <span class="text-xs text-[var(--ink-muted)]">
        {reader.chapters.length} {publishedChapter ? 'source-native chapters' : 'provisional entries'}
      </span>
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
    {publishedChapter
      ? 'World English Bible Updated · Source-native WEBP references · Copyright notice: public domain'
      : 'Navigation preview only · Verse mapping and reading-progress totals remain provisional.'}
  </p>
</main>
