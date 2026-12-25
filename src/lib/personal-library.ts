export const PERSONAL_LIBRARY_VERSION = 1;
export const PERSONAL_LIBRARY_KEY = 'bible-study.personal-library.v1';
export const MAX_NOTE_TITLE_LENGTH = 120;
export const MAX_NOTE_BODY_LENGTH = 20_000;
export const MAX_LIBRARY_BYTES = 1_000_000;

export type LibraryNote = {
  id: string;
  title: string;
  body: string;
  createdAt: string;
  updatedAt: string;
};

export type LibraryExport = {
  format: 'bible-study-personal-library';
  version: typeof PERSONAL_LIBRARY_VERSION;
  exportedAt: string;
  notes: LibraryNote[];
};

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function isValidDate(value: unknown): value is string {
  return typeof value === 'string' && Number.isFinite(Date.parse(value));
}

function validateNote(value: unknown): value is LibraryNote {
  if (!isRecord(value)) return false;
  return (
    typeof value.id === 'string' &&
    value.id.length > 0 &&
    value.id.length <= 100 &&
    typeof value.title === 'string' &&
    value.title.trim().length > 0 &&
    value.title.length <= MAX_NOTE_TITLE_LENGTH &&
    typeof value.body === 'string' &&
    value.body.length <= MAX_NOTE_BODY_LENGTH &&
    isValidDate(value.createdAt) &&
    isValidDate(value.updatedAt)
  );
}

export function createLibraryExport(notes: LibraryNote[], exportedAt = new Date().toISOString()): LibraryExport {
  return {
    format: 'bible-study-personal-library',
    version: PERSONAL_LIBRARY_VERSION,
    exportedAt,
    notes: [...notes].sort((a, b) => a.createdAt.localeCompare(b.createdAt))
  };
}

export function serializeLibrary(notes: LibraryNote[]): string {
  return JSON.stringify(createLibraryExport(notes), null, 2);
}

export function parseLibraryImport(raw: string): LibraryNote[] {
  if (new TextEncoder().encode(raw).byteLength > MAX_LIBRARY_BYTES) {
    throw new Error('The import file is too large.');
  }

  let value: unknown;
  try {
    value = JSON.parse(raw);
  } catch {
    throw new Error('The selected file is not valid JSON.');
  }

  if (
    !isRecord(value) ||
    value.format !== 'bible-study-personal-library' ||
    value.version !== PERSONAL_LIBRARY_VERSION ||
    !Array.isArray(value.notes)
  ) {
    throw new Error('This file is not a supported Bible Study library export.');
  }

  if (value.notes.length > 5_000 || !value.notes.every(validateNote)) {
    throw new Error('The library contains invalid or unsupported notes.');
  }

  const ids = new Set<string>();
  for (const note of value.notes) {
    if (ids.has(note.id)) throw new Error('The library contains duplicate note identifiers.');
    ids.add(note.id);
  }

  return value.notes.map((note) => ({ ...note, title: note.title.trim() }));
}

export function parseStoredLibrary(raw: string): LibraryNote[] {
  if (new TextEncoder().encode(raw).byteLength > MAX_LIBRARY_BYTES) {
    throw new Error('Stored library exceeds the supported size.');
  }
  let value: unknown;
  try {
    value = JSON.parse(raw);
  } catch {
    throw new Error('Stored library is not valid JSON.');
  }
  if (!Array.isArray(value) || value.length > 5_000 || !value.every(validateNote)) {
    throw new Error('Stored library contains invalid notes.');
  }
  const ids = new Set<string>();
  for (const note of value) {
    if (ids.has(note.id)) throw new Error('Stored library contains duplicate note identifiers.');
    ids.add(note.id);
  }
  return value.map((note) => ({ ...note, title: note.title.trim() }));
}

export function mergeLibraryNotes(current: LibraryNote[], incoming: LibraryNote[]): LibraryNote[] {
  const merged = new Map(current.map((note) => [note.id, note]));
  for (const note of incoming) {
    const existing = merged.get(note.id);
    if (!existing || Date.parse(note.updatedAt) > Date.parse(existing.updatedAt)) {
      merged.set(note.id, note);
    }
  }
  return [...merged.values()].sort((a, b) => b.updatedAt.localeCompare(a.updatedAt));
}

export function createNoteId(): string {
  return globalThis.crypto?.randomUUID?.() ?? `note-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}
