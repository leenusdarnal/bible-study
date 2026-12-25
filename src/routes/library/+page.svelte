<script lang="ts">
  import { onMount } from 'svelte';

  let notesCount = $state<number | null>(null);
  let bookmarksCount = $state<number | null>(null);
  let storageAvailable = $state(true);

  onMount(() => {
    try {
      const notes = JSON.parse(localStorage.getItem('bible-study:study-notes:v1') ?? '[]');
      const bookmarks = JSON.parse(localStorage.getItem('bible-study:bookmarks:v1') ?? '[]');
      notesCount = Array.isArray(notes) ? notes.length : 0;
      bookmarksCount = Array.isArray(bookmarks) ? bookmarks.length : 0;
    } catch {
      storageAvailable = false;
      notesCount = null;
      bookmarksCount = null;
    }
  });
</script>

<svelte:head>
  <title>My Library | Bible Study</title>
  <meta name="description" content="Your private Bible study notes and Scripture bookmarks." />
</svelte:head>

<div class="mx-auto max-w-5xl space-y-8 px-4 py-8 sm:px-6">
  <header class="space-y-3">
    <div class="flex flex-wrap gap-4"><a class="text-sm text-stone-500 hover:text-stone-900" href="/">← Overview</a><a class="text-sm text-stone-500 hover:text-stone-900" href="/search">Search</a></div>
    <p class="mt-5 text-xs font-semibold uppercase tracking-[0.2em] text-emerald-700">Personal workspace</p>
    <h1 class="text-3xl font-semibold text-stone-900">My library</h1>
    <p class="max-w-2xl text-sm leading-6 text-stone-600">A private place for the passages you save and the thoughts you record while studying Scripture.</p>
  </header>

  <aside class="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-950">
    <strong>Your study data stays on this device.</strong> Notes and bookmarks are stored in this browser only. They are not uploaded to the Bible Study server or GitHub. Clearing browser data may erase them, so keep a notes backup.
  </aside>

  {#if !storageAvailable}
    <p class="rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900" role="status">Browser storage could not be read. Your saved items may still be available in the individual sections.</p>
  {/if}

  <section class="grid gap-5 sm:grid-cols-2" aria-label="Personal study tools">
    <a href="/notes" class="group rounded-2xl border border-stone-200 bg-white p-6 transition hover:border-emerald-400 hover:shadow-sm">
      <div class="flex items-start justify-between gap-3">
        <span class="grid size-11 place-items-center rounded-xl bg-amber-50 text-xl text-amber-800" aria-hidden="true">✎</span>
        {#if notesCount !== null}<span class="text-sm text-stone-500">{notesCount} saved</span>{/if}
      </div>
      <h2 class="mt-5 text-xl font-semibold text-stone-900 group-hover:text-emerald-800">Study notes</h2>
      <p class="mt-2 text-sm leading-6 text-stone-600">Write personal reflections, organise thoughts, and export or restore a backup of your notes.</p>
      <span class="mt-5 inline-flex text-sm font-semibold text-emerald-800">Open study notes <span aria-hidden="true">→</span></span>
    </a>

    <a href="/bookmarks" class="group rounded-2xl border border-stone-200 bg-white p-6 transition hover:border-emerald-400 hover:shadow-sm">
      <div class="flex items-start justify-between gap-3">
        <span class="grid size-11 place-items-center rounded-xl bg-emerald-50 text-xl text-emerald-800" aria-hidden="true">☆</span>
        {#if bookmarksCount !== null}<span class="text-sm text-stone-500">{bookmarksCount} saved</span>{/if}
      </div>
      <h2 class="mt-5 text-xl font-semibold text-stone-900 group-hover:text-emerald-800">Scripture bookmarks</h2>
      <p class="mt-2 text-sm leading-6 text-stone-600">Save references with optional labels and notes, and export or restore a private bookmark backup.</p>
      <span class="mt-5 inline-flex text-sm font-semibold text-emerald-800">Open bookmarks <span aria-hidden="true">→</span></span>
    </a>
  </section>

  <section class="rounded-xl border border-stone-200 bg-stone-50 p-5">
    <h2 class="font-semibold text-stone-900">Coming as the Scripture foundation is verified</h2>
    <p class="mt-2 text-sm leading-6 text-stone-600">Verse highlights and reading progress need an approved chapter and verse identity scheme. Those tools will be added after the reference structure is reviewed, rather than storing highlights against unverified passage identifiers.</p>
    <a href="/bible" class="mt-4 inline-flex text-sm font-semibold text-emerald-800 hover:underline">Browse the Bible catalogue →</a>
  </section>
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
