export type ChapterProgressState = 'in_progress' | 'read';
export type RequestedChapterState = ChapterProgressState | 'unread';
export type TrackerScopeMode = 'all_books' | 'selected_books';

export type ChapterRef = {
  id: string;
  workUsfmCode: string;
  bookName: string;
  chapterLabel: string;
  chapterOrder: number;
};

export type BookChapterIndex = {
  usfmCode: string;
  name: string;
  testament: 'old' | 'new';
  chapters: readonly ChapterRef[];
};

export type TrackerConfig = {
  id: string;
  canonCode: string;
  scopeMode: TrackerScopeMode;
  selectedBookCodes: readonly string[];
};

export type ChapterProgressRecord = {
  chapterId: string;
  state: ChapterProgressState;
  startedAt: string;
  updatedAt: string;
  completedAt: string | null;
};

export type BookProgressSummary = {
  usfmCode: string;
  bookName: string;
  totalChapters: number;
  readChapters: number;
  inProgressChapters: number;
  unreadChapters: number;
  percentRead: number;
  status: 'untouched' | 'in_progress' | 'complete';
};

export type TrackerProgressSummary = {
  trackerId: string;
  canonCode: string;
  totalChapters: number;
  readChapters: number;
  inProgressChapters: number;
  unreadChapters: number;
  percentRead: number;
  completeBooks: number;
  inProgressBooks: number;
  untouchedBooks: number;
  lastActivity: string | null;
  resumeSuggestion: ChapterRef | null;
  books: BookProgressSummary[];
};

function isValidTimestamp(value: string): boolean {
  return typeof value === 'string' && value.length > 0 && Number.isFinite(Date.parse(value));
}

function getScopedBooks(
  config: TrackerConfig,
  books: readonly BookChapterIndex[]
): readonly BookChapterIndex[] {
  if (!config.id.trim() || !config.canonCode.trim()) {
    throw new Error('Tracker ID and canon code are required.');
  }
  if (config.scopeMode === 'all_books') return books;
  if (config.scopeMode !== 'selected_books') throw new Error('Unsupported tracker scope.');
  if (config.selectedBookCodes.length === 0) {
    throw new Error('A selected-books tracker must include at least one book.');
  }

  const available = new Map(books.map((book) => [book.usfmCode, book]));
  const selected = new Set(config.selectedBookCodes);
  if (selected.size !== config.selectedBookCodes.length) {
    throw new Error('Selected books must not contain duplicates.');
  }
  for (const code of selected) {
    if (!available.has(code)) throw new Error(`Selected book is outside the canon: ${code}`);
  }
  return books.filter((book) => selected.has(book.usfmCode));
}

function validateCatalog(books: readonly BookChapterIndex[]): Map<string, ChapterRef> {
  const bookCodes = new Set<string>();
  const chapters = new Map<string, ChapterRef>();
  for (const book of books) {
    if (!book.usfmCode || !book.name || bookCodes.has(book.usfmCode)) {
      throw new Error('Book codes must be present and unique.');
    }
    bookCodes.add(book.usfmCode);
    const chapterOrders = new Set<number>();
    for (const chapter of book.chapters) {
      if (
        !chapter.id ||
        chapter.workUsfmCode !== book.usfmCode ||
        !Number.isInteger(chapter.chapterOrder) ||
        chapter.chapterOrder < 1 ||
        chapterOrders.has(chapter.chapterOrder) ||
        chapter.bookName !== book.name ||
        !chapter.chapterLabel ||
        chapters.has(chapter.id)
      ) {
        throw new Error(`Invalid or duplicate chapter identity in ${book.usfmCode}.`);
      }
      chapterOrders.add(chapter.chapterOrder);
      chapters.set(chapter.id, chapter);
    }
    const ordered = [...chapterOrders].sort((a, b) => a - b);
    if (ordered.some((order, index) => order !== index + 1)) {
      throw new Error(`Chapter order must be continuous from 1 in ${book.usfmCode}.`);
    }
  }
  return chapters;
}

export function validateTrackerProgress(
  config: TrackerConfig,
  books: readonly BookChapterIndex[],
  progress: readonly ChapterProgressRecord[]
): void {
  validateCatalog(books);
  getScopedBooks(config, books);
  const allChapters = validateCatalog(books);
  const seen = new Set<string>();

  for (const record of progress) {
    if (seen.has(record.chapterId)) throw new Error(`Duplicate progress record: ${record.chapterId}`);
    seen.add(record.chapterId);
    if (!allChapters.has(record.chapterId)) {
      throw new Error(`Progress references an unknown chapter: ${record.chapterId}`);
    }
    if (!isValidTimestamp(record.startedAt) || !isValidTimestamp(record.updatedAt)) {
      throw new Error(`Invalid progress timestamp: ${record.chapterId}`);
    }
    if (record.state === 'read') {
      if (!record.completedAt || !isValidTimestamp(record.completedAt)) {
        throw new Error(`Read chapter requires a completion timestamp: ${record.chapterId}`);
      }
    } else if (record.state === 'in_progress') {
      if (record.completedAt !== null) {
        throw new Error(`In-progress chapter cannot have a completion timestamp: ${record.chapterId}`);
      }
    } else {
      throw new Error(`Unsupported progress state: ${record.chapterId}`);
    }
  }
}

export function setTrackerChapterProgress(
  config: TrackerConfig,
  books: readonly BookChapterIndex[],
  progress: readonly ChapterProgressRecord[],
  chapterId: string,
  state: RequestedChapterState,
  now = new Date().toISOString()
): ChapterProgressRecord[] {
  const scopedChapters = validateCatalog(getScopedBooks(config, books));
  if (!scopedChapters.has(chapterId)) {
    throw new Error(`Chapter is outside the active tracker scope: ${chapterId}`);
  }
  return setChapterProgress(progress, chapterId, state, now);
}

export function setTrackerBookProgress(
  config: TrackerConfig,
  books: readonly BookChapterIndex[],
  progress: readonly ChapterProgressRecord[],
  workUsfmCode: string,
  state: RequestedChapterState,
  now = new Date().toISOString()
): ChapterProgressRecord[] {
  const scopedBooks = getScopedBooks(config, books);
  const book = scopedBooks.find((item) => item.usfmCode === workUsfmCode);
  if (!book) throw new Error(`Book is outside the active tracker scope: ${workUsfmCode}`);
  return setBookProgress(progress, book, state, now);
}

export function setChapterProgress(
  progress: readonly ChapterProgressRecord[],
  chapterId: string,
  state: RequestedChapterState,
  now = new Date().toISOString()
): ChapterProgressRecord[] {
  if (!chapterId || !isValidTimestamp(now)) throw new Error('A chapter ID and valid timestamp are required.');
  const existing = progress.find((record) => record.chapterId === chapterId);
  const remaining = progress.filter((record) => record.chapterId !== chapterId);
  if (state === 'unread') return remaining;

  const record: ChapterProgressRecord = {
    chapterId,
    state,
    startedAt: existing?.startedAt ?? now,
    updatedAt: now,
    completedAt: state === 'read' ? now : null
  };
  return [record, ...remaining].sort((a, b) => Date.parse(b.updatedAt) - Date.parse(a.updatedAt));
}

export function setBookProgress(
  progress: readonly ChapterProgressRecord[],
  book: BookChapterIndex,
  state: RequestedChapterState,
  now = new Date().toISOString()
): ChapterProgressRecord[] {
  if (!isValidTimestamp(now)) throw new Error('A valid timestamp is required.');
  const chapterIds = new Set(book.chapters.map((chapter) => chapter.id));
  const remaining = progress.filter((record) => !chapterIds.has(record.chapterId));
  if (state === 'unread') return remaining;

  const existing = new Map(progress.map((record) => [record.chapterId, record]));
  const updated = book.chapters.map((chapter) => ({
    chapterId: chapter.id,
    state,
    startedAt: existing.get(chapter.id)?.startedAt ?? now,
    updatedAt: now,
    completedAt: state === 'read' ? now : null
  } satisfies ChapterProgressRecord));
  return [...updated, ...remaining].sort((a, b) => Date.parse(b.updatedAt) - Date.parse(a.updatedAt));
}

export function deriveTrackerProgress(
  config: TrackerConfig,
  books: readonly BookChapterIndex[],
  progress: readonly ChapterProgressRecord[]
): TrackerProgressSummary {
  const scopedBooks = getScopedBooks(config, books);
  validateTrackerProgress(config, books, progress);

  const scopedChapterIds = new Set(scopedBooks.flatMap((book) => book.chapters.map((chapter) => chapter.id)));
  const scopedProgress = progress.filter((record) => scopedChapterIds.has(record.chapterId));
  const progressByChapter = new Map(scopedProgress.map((record) => [record.chapterId, record]));

  const bookSummaries = scopedBooks.map((book): BookProgressSummary => {
    const records = book.chapters.map((chapter) => progressByChapter.get(chapter.id));
    const readChapters = records.filter((record) => record?.state === 'read').length;
    const inProgressChapters = records.filter((record) => record?.state === 'in_progress').length;
    const totalChapters = book.chapters.length;
    const unreadChapters = totalChapters - readChapters - inProgressChapters;
    const status = readChapters === totalChapters && totalChapters > 0
      ? 'complete'
      : readChapters + inProgressChapters > 0
        ? 'in_progress'
        : 'untouched';

    return {
      usfmCode: book.usfmCode,
      bookName: book.name,
      totalChapters,
      readChapters,
      inProgressChapters,
      unreadChapters,
      percentRead: totalChapters ? Math.round((readChapters / totalChapters) * 100) : 0,
      status
    };
  });

  const totalChapters = bookSummaries.reduce((sum, book) => sum + book.totalChapters, 0);
  const readChapters = bookSummaries.reduce((sum, book) => sum + book.readChapters, 0);
  const inProgressChapters = bookSummaries.reduce((sum, book) => sum + book.inProgressChapters, 0);
  const unreadChapters = totalChapters - readChapters - inProgressChapters;
  const latest = [...scopedProgress].sort((a, b) =>
    Date.parse(b.updatedAt) - Date.parse(a.updatedAt) || a.chapterId.localeCompare(b.chapterId)
  )[0];
  const chapterLookup = new Map(scopedBooks.flatMap((book) => book.chapters.map((chapter) => [chapter.id, chapter] as const)));
  const firstUnread = scopedBooks.flatMap((book) => book.chapters)
    .find((chapter) => !progressByChapter.has(chapter.id));

  return {
    trackerId: config.id,
    canonCode: config.canonCode,
    totalChapters,
    readChapters,
    inProgressChapters,
    unreadChapters,
    percentRead: totalChapters ? Math.round((readChapters / totalChapters) * 100) : 0,
    completeBooks: bookSummaries.filter((book) => book.status === 'complete').length,
    inProgressBooks: bookSummaries.filter((book) => book.status === 'in_progress').length,
    untouchedBooks: bookSummaries.filter((book) => book.status === 'untouched').length,
    lastActivity: latest?.updatedAt ?? null,
    resumeSuggestion: (latest && chapterLookup.get(latest.chapterId)) || firstUnread || null,
    books: bookSummaries
  };
}
