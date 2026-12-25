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
