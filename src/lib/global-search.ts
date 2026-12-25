export function readInitialSearch(search: string, maxLength = 160): string {
  const value = new URLSearchParams(search).get('search') ?? '';
  return value.trim().slice(0, maxLength);
}

export function matchesSearch(query: string, ...fields: Array<string | null | undefined>): boolean {
  const terms = query.trim().toLowerCase().split(/\s+/).filter(Boolean);
  if (terms.length === 0) return false;

  const searchableText = fields
    .filter((field): field is string => typeof field === 'string' && field.length > 0)
    .join(' ')
    .toLowerCase();

  return terms.every((term) => searchableText.includes(term));
}
