export type StudyNote = {
  id: string;
  title: string;
  reference: string;
  content: string;
  createdAt: string;
  updatedAt: string;
};

export const STUDY_NOTES_STORAGE_KEY = 'bible-study:study-notes:v1';
export const MAX_STUDY_NOTES = 500;
export const MAX_NOTE_TITLE_LENGTH = 120;
export const MAX_NOTE_REFERENCE_LENGTH = 160;
export const MAX_NOTE_CONTENT_LENGTH = 20000;

export function validateStudyNote(value: unknown): value is StudyNote {
  if (!value || typeof value !== 'object') return false;
  const note = value as Record<string, unknown>;
  return typeof note.id === 'string' && note.id.length > 0 &&
    typeof note.title === 'string' && note.title.trim().length > 0 &&
    note.title.length <= MAX_NOTE_TITLE_LENGTH &&
    typeof note.reference === 'string' && note.reference.length <= MAX_NOTE_REFERENCE_LENGTH &&
    typeof note.content === 'string' && note.content.length <= MAX_NOTE_CONTENT_LENGTH &&
    note.content.trim().length > 0 &&
    typeof note.createdAt === 'string' && Number.isFinite(Date.parse(note.createdAt)) &&
    typeof note.updatedAt === 'string' && Number.isFinite(Date.parse(note.updatedAt));
}

export function parseStudyNotes(serialized: string | null): StudyNote[] {
  if (!serialized) return [];
  try {
    const parsed: unknown = JSON.parse(serialized);
    if (!Array.isArray(parsed) || parsed.length > MAX_STUDY_NOTES || !parsed.every(validateStudyNote)) return [];
    const ids = new Set(parsed.map((note) => note.id));
    if (ids.size !== parsed.length) return [];
    return [...parsed].sort((a, b) => Date.parse(b.updatedAt) - Date.parse(a.updatedAt));
  } catch {
    return [];
  }
}

export function serializeStudyNotes(notes: readonly StudyNote[]): string {
  if (notes.length > MAX_STUDY_NOTES || !notes.every(validateStudyNote)) {
    throw new Error('Study notes are invalid or exceed the storage limit.');
  }
  const ids = new Set(notes.map((note) => note.id));
  if (ids.size !== notes.length) throw new Error('Study note IDs must be unique.');
  return JSON.stringify(notes);
}

export function createStudyNote(input: {
  title: string;
  reference?: string;
  content: string;
}, now = new Date().toISOString(), id: string = crypto.randomUUID()): StudyNote {
  const note: StudyNote = {
    id,
    title: input.title.trim(),
    reference: (input.reference ?? '').trim(),
    content: input.content.trim(),
    createdAt: now,
    updatedAt: now
  };
  if (!validateStudyNote(note)) throw new Error('Enter a title and note content within the allowed length.');
  return note;
}

export function updateStudyNote(
  notes: readonly StudyNote[],
  id: string,
  input: { title: string; reference?: string; content: string },
  now = new Date().toISOString()
): StudyNote[] {
  const existing = notes.find((note) => note.id === id);
  if (!existing) throw new Error('Study note not found.');
  const updated: StudyNote = {
    ...existing,
    title: input.title.trim(),
    reference: (input.reference ?? '').trim(),
    content: input.content.trim(),
    updatedAt: now
  };
  if (!validateStudyNote(updated)) throw new Error('Enter a title and note content within the allowed length.');
  return [updated, ...notes.filter((note) => note.id !== id)];
}

export function deleteStudyNote(notes: readonly StudyNote[], id: string): StudyNote[] {
  return notes.filter((note) => note.id !== id);
}

export type StudyNotesBackup = {
  format: 'bible-study-notes';
  version: 1;
  exportedAt: string;
  notes: StudyNote[];
};

export function createStudyNotesBackup(notes: readonly StudyNote[], exportedAt = new Date().toISOString()): StudyNotesBackup {
  if (!Number.isFinite(Date.parse(exportedAt))) throw new Error('Backup timestamp is invalid.');
  return {
    format: 'bible-study-notes',
    version: 1,
    exportedAt,
    notes: parseStudyNotes(serializeStudyNotes(notes))
  };
}

export function serializeStudyNotesBackup(notes: readonly StudyNote[], exportedAt?: string): string {
  return JSON.stringify(createStudyNotesBackup(notes, exportedAt), null, 2);
}

export function parseStudyNotesBackup(serialized: string): StudyNote[] {
  if (serialized.length > 12_000_000) throw new Error('Backup file is too large.');
  let parsed: unknown;
  try {
    parsed = JSON.parse(serialized);
  } catch {
    throw new Error('This is not a valid JSON backup.');
  }
  if (!parsed || typeof parsed !== 'object') throw new Error('Backup format is not supported.');
  const backup = parsed as Record<string, unknown>;
  if (backup.format !== 'bible-study-notes' || backup.version !== 1 ||
      typeof backup.exportedAt !== 'string' || !Number.isFinite(Date.parse(backup.exportedAt)) ||
      !Array.isArray(backup.notes)) {
    throw new Error('Backup format or version is not supported.');
  }
  const notes = parseStudyNotes(JSON.stringify(backup.notes));
  if (notes.length !== backup.notes.length) throw new Error('Backup contains invalid or duplicate notes.');
  return notes;
}
