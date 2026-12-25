import { describe, expect, it } from 'vitest';
import {
  BOOK_COLLECTIONS,
  filterCanonBooks,
  getBookCollection,
  type CanonBook
} from './bible-catalogue';

const books: CanonBook[] = [
  { position: 1, display_name: 'Genesis', work_id: 'work-gen', testament: 'old', usfm_code: 'GEN', chapter_count: 0 },
  { position: 2, display_name: 'Exodus', work_id: 'work-exo', testament: 'old', usfm_code: 'EXO', chapter_count: 0 },
  { position: 40, display_name: 'Matthew', work_id: 'work-mat', testament: 'new', usfm_code: 'MAT', chapter_count: 0 },
  { position: 45, display_name: 'Romans', work_id: 'work-rom', testament: 'new', usfm_code: 'ROM', chapter_count: 0 },
  { position: 66, display_name: 'Revelation', work_id: 'work-rev', testament: 'new', usfm_code: 'REV', chapter_count: 0 }
];

describe('Bible book collections', () => {
  it('covers the 66-book Protestant canon exactly once', () => {
    const codes = BOOK_COLLECTIONS.flatMap((collection) => collection.usfmCodes);
    expect(codes).toHaveLength(66);
    expect(new Set(codes).size).toBe(66);
    expect(BOOK_COLLECTIONS.map((collection) => collection.usfmCodes.length)).toEqual([5, 13, 5, 17, 4, 21, 1]);
  });

  it('assigns representative books to the intended collections', () => {
    expect(getBookCollection('GEN')?.id).toBe('pentateuch');
    expect(getBookCollection('ACT')?.id).toBe('history');
    expect(getBookCollection('PSA')?.id).toBe('poetry');
    expect(getBookCollection('ISA')?.id).toBe('prophets');
    expect(getBookCollection('MAT')?.id).toBe('gospels');
    expect(getBookCollection('ROM')?.id).toBe('letters');
    expect(getBookCollection('REV')?.id).toBe('apocalyptic');
    expect(getBookCollection('UNKNOWN')).toBeUndefined();
  });

  it('filters by testament, collection and search together', () => {
    expect(filterCanonBooks(books, '', 'all')).toHaveLength(5);
    expect(filterCanonBooks(books, '', 'old').map((book) => book.usfm_code)).toEqual(['GEN', 'EXO']);
    expect(filterCanonBooks(books, '', 'new', 'letters').map((book) => book.usfm_code)).toEqual(['ROM']);
    expect(filterCanonBooks(books, '  GENESIS ', 'old', 'pentateuch').map((book) => book.usfm_code)).toEqual(['GEN']);
    expect(filterCanonBooks(books, 'genesis', 'new')).toEqual([]);
  });

  it('returns all books when the collection filter is unset', () => {
    expect(filterCanonBooks(books, '', 'all')).toEqual(books);
    expect(filterCanonBooks(books, '', 'all', 'all')).toEqual(books);
  });
});
