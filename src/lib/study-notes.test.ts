import { describe, expect, it } from 'vitest';
import {
  createStudyNote,
  deleteStudyNote,
  parseStudyNotes,
  serializeStudyNotes,
  updateStudyNote
} from './study-notes';

const timestamp = '2026-12-25T10:00:00.000Z';

describe('browser-local study notes', () => {
  it('creates a trimmed note with an optional reference', () => {
    expect(createStudyNote({ title: '  Grace  ', reference: ' Romans 8 ', content: '  Personal reflection  ' }, timestamp, 'note-1')).toEqual({
      id: 'note-1',
      title: 'Grace',
      reference: 'Romans 8',
      content: 'Personal reflection',
      createdAt: timestamp,
      updatedAt: timestamp
    });
  });

  it('requires a title and note content', () => {
    expect(() => createStudyNote({ title: ' ', content: 'A note' }, timestamp, 'note-1')).toThrow();
    expect(() => createStudyNote({ title: 'Title', content: ' ' }, timestamp, 'note-1')).toThrow();
  });

  it('updates a note while preserving its creation timestamp', () => {
    const first = createStudyNote({ title: 'First', content: 'Draft' }, timestamp, 'note-1');
    const later = '2026-12-25T11:00:00.000Z';
    const updated = updateStudyNote([first], 'note-1', { title: 'Revised', reference: 'John 1', content: 'Final' }, later);
    expect(updated[0]).toMatchObject({ title: 'Revised', reference: 'John 1', content: 'Final', createdAt: timestamp, updatedAt: later });
  });

  it('deletes only the requested note', () => {
    const first = createStudyNote({ title: 'One', content: 'A' }, timestamp, 'one');
    const second = createStudyNote({ title: 'Two', content: 'B' }, timestamp, 'two');
    expect(deleteStudyNote([first, second], 'one')).toEqual([second]);
  });

  it('round-trips valid notes and sorts newest first', () => {
    const older = createStudyNote({ title: 'Older', content: 'A' }, timestamp, 'older');
    const newer = createStudyNote({ title: 'Newer', content: 'B' }, '2026-12-25T12:00:00.000Z', 'newer');
    expect(parseStudyNotes(serializeStudyNotes([older, newer])).map((note) => note.id)).toEqual(['newer', 'older']);
  });

  it('fails closed on malformed, duplicate or invalid data', () => {
    expect(parseStudyNotes('{broken')).toEqual([]);
    expect(parseStudyNotes(JSON.stringify([{ id: 'bad' }]))).toEqual([]);
    const note = createStudyNote({ title: 'Valid', content: 'Text' }, timestamp, 'duplicate');
    expect(parseStudyNotes(JSON.stringify([note, note]))).toEqual([]);
  });

  it('rejects updates to missing notes', () => {
    expect(() => updateStudyNote([], 'missing', { title: 'A', content: 'B' }, timestamp)).toThrow(/not found/);
  });
});
