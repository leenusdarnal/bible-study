export type ScriptureBookmark = {
  id: string;
  reference: string;
  label: string;
  note: string;
  createdAt: string;
  updatedAt: string;
};

export const BOOKMARKS_STORAGE_KEY = 'bible-study:bookmarks:v1';
export const MAX_BOOKMARKS = 500;

export function validateBookmark(value: unknown): value is ScriptureBookmark {
  if (!value || typeof value !== 'object') return false;
  const item = value as Record<string, unknown>;
  return typeof item.id === 'string' && item.id.length > 0 &&
    typeof item.reference === 'string' && item.reference.trim().length > 0 && item.reference.length <= 160 &&
    typeof item.label === 'string' && item.label.length <= 120 &&
    typeof item.note === 'string' && item.note.length <= 2000 &&
    typeof item.createdAt === 'string' && Number.isFinite(Date.parse(item.createdAt)) &&
    typeof item.updatedAt === 'string' && Number.isFinite(Date.parse(item.updatedAt));
}

export function parseBookmarks(serialized: string | null): ScriptureBookmark[] {
  if (!serialized) return [];
  try {
    const parsed: unknown = JSON.parse(serialized);
    if (!Array.isArray(parsed) || parsed.length > MAX_BOOKMARKS || !parsed.every(validateBookmark)) return [];
    if (new Set(parsed.map((item) => item.id)).size !== parsed.length) return [];
    return [...parsed].sort((a, b) => Date.parse(b.updatedAt) - Date.parse(a.updatedAt));
  } catch {
    return [];
  }
}

export function serializeBookmarks(items: readonly ScriptureBookmark[]): string {
  if (items.length > MAX_BOOKMARKS || !items.every(validateBookmark) ||
      new Set(items.map((item) => item.id)).size !== items.length) {
    throw new Error('Bookmarks are invalid or exceed the storage limit.');
  }
  return JSON.stringify(items);
}

export function createBookmark(input: { reference: string; label?: string; note?: string },
  now = new Date().toISOString(), id: string = crypto.randomUUID()): ScriptureBookmark {
  const item: ScriptureBookmark = {
    id, reference: input.reference.trim(), label: (input.label ?? '').trim(),
    note: (input.note ?? '').trim(), createdAt: now, updatedAt: now
  };
  if (!validateBookmark(item)) throw new Error('Enter a Scripture reference within the allowed length.');
  return item;
}

export function updateBookmark(items: readonly ScriptureBookmark[], id: string,
  input: { reference: string; label?: string; note?: string }, now = new Date().toISOString()): ScriptureBookmark[] {
  const existing = items.find((item) => item.id === id);
  if (!existing) throw new Error('Bookmark not found.');
  const updated = createBookmark(input, existing.createdAt, existing.id);
  updated.updatedAt = now;
  return [updated, ...items.filter((item) => item.id !== id)];
}

export function deleteBookmark(items: readonly ScriptureBookmark[], id: string): ScriptureBookmark[] {
  return items.filter((item) => item.id !== id);
}
