import { describe, expect, it } from 'vitest';
import {
  createLibraryExport,
  mergeLibraryNotes,
  parseLibraryImport,
  parseStoredLibrary,
  serializeLibrary,
  type LibraryNote
} from './personal-library';

const note: LibraryNote = {
  id: 'note-1',
  title: 'Genesis study',
  body: 'Observe the repeated structure.',
  createdAt: '2026-12-25T08:00:00.000Z',
  updatedAt: '2026-12-25T08:10:00.000Z'
};

describe('personal library data', () => {
  it('round-trips a versioned export', () => {
    const parsed = parseLibraryImport(serializeLibrary([note]));
    expect(parsed).toEqual([note]);
  });

  it('rejects unsupported formats and malformed notes', () => {
    expect(() => parseLibraryImport(JSON.stringify({ format: 'other', version: 1, notes: [] }))).toThrow(/supported/);
    expect(() => parseLibraryImport(JSON.stringify(createLibraryExport([{ ...note, title: '' }])))).toThrow(/invalid/);
  });

  it('validates persisted browser data before using it', () => {
    expect(parseStoredLibrary(JSON.stringify([note]))).toEqual([note]);
    expect(() => parseStoredLibrary(JSON.stringify([{ ...note, body: 4 }]))).toThrow(/invalid/);
    expect(() => parseStoredLibrary(JSON.stringify([note, note]))).toThrow(/duplicate/);
  });

  it('rejects duplicate note identifiers', () => {
    const payload = createLibraryExport([note, { ...note, title: 'Duplicate' }]);
    expect(() => parseLibraryImport(JSON.stringify(payload))).toThrow(/duplicate/);
  });

  it('merges imports without replacing a newer local edit', () => {
    const local = { ...note, body: 'Newer local text', updatedAt: '2026-12-25T08:20:00.000Z' };
    const olderImport = { ...note, body: 'Older backup' };
    const newerImport = { ...note, body: 'Newer imported text', updatedAt: '2026-12-25T08:30:00.000Z' };
    expect(mergeLibraryNotes([local], [olderImport])[0].body).toBe('Newer local text');
    expect(mergeLibraryNotes([local], [newerImport])[0].body).toBe('Newer imported text');
  });

  it('preserves unrelated notes when importing', () => {
    const other = { ...note, id: 'note-2', title: 'Other note' };
    expect(mergeLibraryNotes([note], [other])).toHaveLength(2);
  });
});
