export const MAX_SCRIPTURE_REFERENCE_LENGTH = 160;

export function readPrefilledReference(search: string): string {
  const value = new URLSearchParams(search).get('reference') ?? '';
  return value.trim().slice(0, MAX_SCRIPTURE_REFERENCE_LENGTH);
}
