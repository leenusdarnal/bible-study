import { describe, expect, it } from 'vitest';
import { createBookmark, deleteBookmark, parseBookmarks, serializeBookmarks, updateBookmark } from './bookmarks';

const timestamp = '2026-12-25T12:00:00.000Z';

describe('private Scripture bookmarks', () => {
  it('creates, validates and round-trips a bookmark', () => {
    const item = createBookmark({ reference: 'John 1:1', label: 'The Word', note: 'Opening reflection' }, timestamp, 'bookmark-1');
    expect(parseBookmarks(serializeBookmarks([item]))).toEqual([item]);
  });

  it('updates a bookmark while preserving its creation time', () => {
    const item = createBookmark({ reference: 'Psalm 23' }, timestamp, 'bookmark-1');
    const updated = updateBookmark([item], item.id, { reference: 'Psalm 23:1-4', label: 'The Shepherd' }, '2026-12-26T12:00:00.000Z')[0];
    expect(updated.reference).toBe('Psalm 23:1-4');
    expect(updated.createdAt).toBe(timestamp);
    expect(updated.updatedAt).not.toBe(timestamp);
  });

  it('deletes a bookmark and rejects invalid or duplicate records', () => {
    const item = createBookmark({ reference: 'Romans 8' }, timestamp, 'bookmark-1');
    expect(deleteBookmark([item], item.id)).toEqual([]);
    expect(parseBookmarks(JSON.stringify([{ ...item, reference: '' }]))).toEqual([]);
    expect(() => serializeBookmarks([item, item])).toThrow(/invalid/);
  });

  it('rejects empty references and missing updates', () => {
    expect(() => createBookmark({ reference: '  ' }, timestamp, 'bad')).toThrow();
    expect(() => updateBookmark([], 'missing', { reference: 'John 3' }, timestamp)).toThrow(/not found/);
  });
});

describe('private bookmark backups', () => {
  it('exports and restores a versioned backup', async () => {
    const { parseBookmarksBackup, serializeBookmarksBackup } = await import('./bookmarks');
    const item = createBookmark({ reference: 'John 1:1', label: 'The Word' }, timestamp, 'backup-1');
    const backup = serializeBookmarksBackup([item], timestamp);
    expect(parseBookmarksBackup(backup)).toEqual([item]);
    expect(JSON.parse(backup)).toMatchObject({
      format: 'bible-study-bookmarks',
      version: 1,
      exportedAt: timestamp
    });
  });

  it('rejects malformed, unsupported and invalid backups', async () => {
    const { parseBookmarksBackup } = await import('./bookmarks');
    expect(() => parseBookmarksBackup('{bad json')).toThrow(/valid JSON/);
    expect(() => parseBookmarksBackup(JSON.stringify({ format: 'other', version: 1 }))).toThrow(/not supported/);
    expect(() => parseBookmarksBackup(JSON.stringify({
      format: 'bible-study-bookmarks',
      version: 1,
      exportedAt: timestamp,
      bookmarks: [{ id: 'bad', reference: '', label: '', note: '', createdAt: timestamp, updatedAt: timestamp }]
    }))).toThrow(/invalid or duplicate/);
  });

  it('rejects duplicate bookmark IDs and oversized backups', async () => {
    const { MAX_BOOKMARK_BACKUP_LENGTH, parseBookmarksBackup, serializeBookmarksBackup } = await import('./bookmarks');
    const item = createBookmark({ reference: 'Romans 8' }, timestamp, 'duplicate-1');
    expect(() => serializeBookmarksBackup([item, item], timestamp)).toThrow(/invalid/);
    expect(() => parseBookmarksBackup(' '.repeat(MAX_BOOKMARK_BACKUP_LENGTH + 1))).toThrow(/too large/);
  });
});
