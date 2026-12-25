import {
  CHAPTER_INDEX_STATUS,
  getChapterIdentity,
  listBookChapterIdentities,
  type ChapterIdentity
} from './chapter-index';

export type ReaderNavigation = {
  current: ChapterIdentity;
  chapters: ChapterIdentity[];
  previous: ChapterIdentity | null;
  next: ChapterIdentity | null;
  indexStatus: typeof CHAPTER_INDEX_STATUS;
};

/**
 * Resolve chapter navigation from the proposed metadata index.
 * This is navigation-only and must not be used for Scripture publication
 * or reading-progress calculations while the index is unverified.
 */
export function resolveReaderNavigation(bookCode: string, chapterOrder: number): ReaderNavigation | undefined {
  const normalizedCode = bookCode.trim().toUpperCase();
  if (!/^[A-Z0-9]{3}$/.test(normalizedCode) || !Number.isSafeInteger(chapterOrder)) return undefined;

  const chapters = listBookChapterIdentities(normalizedCode);
  const current = getChapterIdentity(normalizedCode, chapterOrder);
  if (!current || chapters.length === 0) return undefined;

  return {
    current,
    chapters,
    previous: chapters[chapterOrder - 2] ?? null,
    next: chapters[chapterOrder] ?? null,
    indexStatus: CHAPTER_INDEX_STATUS
  };
}
