import chapterIndex from '../../../data/versification/protestant-66-chapter-index.json';

export type ChapterBook = (typeof chapterIndex.books)[number];

export type ChapterIdentity = {
  id: string;
  workUsfmCode: string;
  bookName: string;
  testament: 'old' | 'new';
  chapterLabel: string;
  chapterOrder: number;
};

/**
 * Metadata-only chapter index. The source scheme remains proposed and must not
 * be used as an approved production denominator until editorial verification.
 */
export const CHAPTER_INDEX_STATUS = chapterIndex.scheme.status;
export const CHAPTER_INDEX_CODE = chapterIndex.scheme.code;

export function getBookChapterCount(usfmCode: string): number | undefined {
  return chapterIndex.books.find((book) => book.usfm_code === usfmCode)?.chapter_count;
}

export function getChapterIdentity(usfmCode: string, chapterOrder: number): ChapterIdentity | undefined {
  const book = chapterIndex.books.find((item) => item.usfm_code === usfmCode);
  if (!book || !Number.isInteger(chapterOrder) || chapterOrder < 1 || chapterOrder > book.chapter_count) {
    return undefined;
  }

  return {
    id: `chapter-protestant-66-${usfmCode.toLowerCase()}-${String(chapterOrder).padStart(3, '0')}`,
    workUsfmCode: book.usfm_code,
    bookName: book.name,
    testament: book.testament as 'old' | 'new',
    chapterLabel: String(chapterOrder),
    chapterOrder
  };
}

export function listBookChapterIdentities(usfmCode: string): ChapterIdentity[] {
  const count = getBookChapterCount(usfmCode);
  if (!count) return [];
  return Array.from({ length: count }, (_, index) => getChapterIdentity(usfmCode, index + 1)!);
}
