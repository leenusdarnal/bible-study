import { describe, expect, it } from 'vitest';
import { MAX_SCRIPTURE_REFERENCE_LENGTH, readPrefilledReference } from './reference-prefill';

describe('prefilled Scripture references', () => {
  it('reads and trims a reference query parameter', () => {
    expect(readPrefilledReference('?reference=%20Genesis%20')).toBe('Genesis');
  });

  it('returns an empty string when no reference is provided', () => {
    expect(readPrefilledReference('')).toBe('');
    expect(readPrefilledReference('?other=Genesis')).toBe('');
  });

  it('keeps only the supported reference length', () => {
    const longReference = 'A'.repeat(MAX_SCRIPTURE_REFERENCE_LENGTH + 50);
    expect(readPrefilledReference(`?reference=${longReference}`)).toHaveLength(MAX_SCRIPTURE_REFERENCE_LENGTH);
  });

  it('handles encoded punctuation safely as plain text', () => {
    expect(readPrefilledReference('?reference=Song%20of%20Solomon%201%3A1')).toBe('Song of Solomon 1:1');
  });
});
