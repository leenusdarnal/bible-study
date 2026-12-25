import { describe, expect, it } from 'vitest';
import {
  deriveTrackerProgress,
  setBookProgress,
  setChapterProgress,
  setTrackerChapterProgress,
  validateTrackerProgress,
  type BookChapterIndex,
  type ChapterProgressRecord,
  type TrackerConfig
} from './reading-progress';

const books: BookChapterIndex[] = [
  {
    usfmCode: 'GEN',
    name: 'Genesis',
    testament: 'old',
    chapters: [
      { id: 'chapter-protestant-66-gen-001', workUsfmCode: 'GEN', bookName: 'Genesis', chapterLabel: '1', chapterOrder: 1 },
      { id: 'chapter-protestant-66-gen-002', workUsfmCode: 'GEN', bookName: 'Genesis', chapterLabel: '2', chapterOrder: 2 }
    ]
  },
  {
    usfmCode: 'JHN',
    name: 'John',
    testament: 'new',
    chapters: [
      { id: 'chapter-protestant-66-jhn-001', workUsfmCode: 'JHN', bookName: 'John', chapterLabel: '1', chapterOrder: 1 }
    ]
  }
];

const allBooks: TrackerConfig = {
  id: 'tracker-all',
  canonCode: 'protestant-66',
  scopeMode: 'all_books',
  selectedBookCodes: []
};

const selectedGenesis: TrackerConfig = {
  id: 'tracker-genesis',
  canonCode: 'protestant-66',
  scopeMode: 'selected_books',
  selectedBookCodes: ['GEN']
};

const stamp = '2026-12-25T08:00:00.000Z';

describe('reading progress domain', () => {
  it('derives totals from the supplied chapter catalogue, not hard-coded counters', () => {
    const progress: ChapterProgressRecord[] = [
      { chapterId: 'chapter-protestant-66-gen-001', state: 'read', startedAt: stamp, updatedAt: stamp, completedAt: stamp },
      { chapterId: 'chapter-protestant-66-jhn-001', state: 'in_progress', startedAt: stamp, updatedAt: stamp, completedAt: null }
    ];
    const summary = deriveTrackerProgress(allBooks, books, progress);
    expect(summary.totalChapters).toBe(3);
    expect(summary.readChapters).toBe(1);
    expect(summary.inProgressChapters).toBe(1);
    expect(summary.unreadChapters).toBe(1);
    expect(summary.percentRead).toBe(33);
    expect(summary.books.map((book) => book.status)).toEqual(['in_progress', 'in_progress']);
  });

  it('accepts stable chapter IDs from other approved schemes', () => {
    const customBooks: BookChapterIndex[] = [{
      ...books[0],
      chapters: books[0].chapters.map((chapter, index) => ({
        ...chapter,
        id: `custom-scheme-genesis-${index + 1}`
      }))
    }];
    expect(deriveTrackerProgress(allBooks, customBooks, []).totalChapters).toBe(2);
  });

  it('uses only selected books in the denominator', () => {
    const summary = deriveTrackerProgress(selectedGenesis, books, []);
    expect(summary.totalChapters).toBe(2);
    expect(summary.books.map((book) => book.usfmCode)).toEqual(['GEN']);
  });

  it('rejects empty, duplicate and out-of-canon book selections', () => {
    expect(() => deriveTrackerProgress({ ...selectedGenesis, selectedBookCodes: [] }, books, [])).toThrow(/at least one/);
    expect(() => deriveTrackerProgress({ ...selectedGenesis, selectedBookCodes: ['GEN', 'GEN'] }, books, [])).toThrow(/duplicates/);
    expect(() => deriveTrackerProgress({ ...selectedGenesis, selectedBookCodes: ['EXO'] }, books, [])).toThrow(/outside the canon/);
  });

  it('requires valid states and timestamps', () => {
    expect(() => validateTrackerProgress(allBooks, books, [{
      chapterId: 'chapter-protestant-66-gen-001',
      state: 'read',
      startedAt: stamp,
      updatedAt: stamp,
      completedAt: null
    } as ChapterProgressRecord])).toThrow(/completion timestamp/);
    expect(() => validateTrackerProgress(allBooks, books, [{
      chapterId: 'chapter-protestant-66-gen-001',
      state: 'in_progress',
      startedAt: 'invalid',
      updatedAt: stamp,
      completedAt: null
    }])).toThrow(/Invalid progress timestamp/);
  });

  it('retains excluded historical progress but omits it from selected-scope totals', () => {
    const outOfScope: ChapterProgressRecord = {
      chapterId: 'chapter-protestant-66-jhn-001',
      state: 'read',
      startedAt: stamp,
      updatedAt: stamp,
      completedAt: stamp
    };
    const summary = deriveTrackerProgress(selectedGenesis, books, [outOfScope]);
    expect(summary.totalChapters).toBe(2);
    expect(summary.readChapters).toBe(0);
    expect(() => setTrackerChapterProgress(selectedGenesis, books, [], outOfScope.chapterId, 'read', stamp)).toThrow(/outside the active tracker scope/);
  });

  it('marks and resets a whole book without touching other books', () => {
    const john = setChapterProgress([], 'chapter-protestant-66-jhn-001', 'in_progress', stamp);
    const first = setBookProgress(john, books[0], 'read', stamp);
    expect(first).toHaveLength(3);
    expect(first.filter((record) => record.chapterId.startsWith('chapter-protestant-66-gen')).every((record) => record.state === 'read')).toBe(true);
    const reset = setBookProgress(first, books[0], 'unread', '2026-12-25T08:10:00.000Z');
    expect(reset).toHaveLength(1);
    expect(reset[0].chapterId).toBe('chapter-protestant-66-jhn-001');
  });

  it('preserves the original start time when progress changes', () => {
    const started = setChapterProgress([], 'chapter-protestant-66-gen-001', 'in_progress', stamp);
    const completed = setChapterProgress(started, 'chapter-protestant-66-gen-001', 'read', '2026-12-25T08:30:00.000Z');
    expect(completed[0].startedAt).toBe(stamp);
    expect(completed[0].completedAt).toBe('2026-12-25T08:30:00.000Z');
  });

  it('keeps independent trackers independent for the same chapter', () => {
    const read = setChapterProgress([], 'chapter-protestant-66-gen-001', 'read', stamp);
    const started = setChapterProgress([], 'chapter-protestant-66-gen-001', 'in_progress', stamp);
    expect(read[0].state).toBe('read');
    expect(started[0].state).toBe('in_progress');
  });

  it('suggests the most recently updated chapter, then the first unread chapter', () => {
    const summary = deriveTrackerProgress(allBooks, books, []);
    expect(summary.resumeSuggestion?.id).toBe('chapter-protestant-66-gen-001');
    const progress = setChapterProgress([], 'chapter-protestant-66-jhn-001', 'in_progress', stamp);
    expect(deriveTrackerProgress(allBooks, books, progress).resumeSuggestion?.id).toBe('chapter-protestant-66-jhn-001');
  });
});
