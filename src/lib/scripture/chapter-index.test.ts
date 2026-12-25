import { describe, expect, it } from 'vitest';
import {
  CHAPTER_INDEX_STATUS,
  getBookChapterCount,
  getChapterIdentity,
  listBookChapterIdentities
} from './chapter-index';

describe('proposed Protestant chapter identity index', () => {
  it('keeps the scheme explicitly unverified', () => {
    expect(CHAPTER_INDEX_STATUS).toBe('proposed_not_verified');
  });

  it('returns known chapter totals without verse content', () => {
    expect(getBookChapterCount('GEN')).toBe(50);
    expect(getBookChapterCount('PSA')).toBe(150);
    expect(getBookChapterCount('JHN')).toBe(21);
    expect(getBookChapterCount('UNKNOWN')).toBeUndefined();
  });

  it('generates stable translation-independent chapter identities', () => {
    expect(getChapterIdentity('GEN', 1)).toEqual({
      id: 'chapter-protestant-66-gen-001',
      workUsfmCode: 'GEN',
      bookName: 'Genesis',
      testament: 'old',
      chapterLabel: '1',
      chapterOrder: 1
    });
    expect(getChapterIdentity('REV', 22)?.id).toBe('chapter-protestant-66-rev-022');
  });

  it('rejects invalid chapter numbers', () => {
    expect(getChapterIdentity('GEN', 0)).toBeUndefined();
    expect(getChapterIdentity('GEN', 51)).toBeUndefined();
    expect(getChapterIdentity('NOPE', 1)).toBeUndefined();
  });

  it('generates a complete ordered book index', () => {
    const chapters = listBookChapterIdentities('GEN');
    expect(chapters).toHaveLength(50);
    expect(chapters[0].id).toBe('chapter-protestant-66-gen-001');
    expect(chapters[49].id).toBe('chapter-protestant-66-gen-050');
  });
});
