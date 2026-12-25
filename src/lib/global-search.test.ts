import { describe, expect, it } from 'vitest';
import { matchesSearch } from './global-search';

describe('global search matching', () => {
  it('matches text without case sensitivity', () => {
    expect(matchesSearch('GENESIS', 'Genesis')).toBe(true);
  });

  it('matches multiple words across different fields', () => {
    expect(matchesSearch('john reflection', 'John 1', 'A personal reflection')).toBe(true);
    expect(matchesSearch('john wisdom', 'John 1', 'A personal reflection')).toBe(false);
  });

  it('ignores empty fields and trims extra whitespace', () => {
    expect(matchesSearch('  gospel   john ', undefined, 'The Gospel according to John')).toBe(true);
  });

  it('does not match an empty query', () => {
    expect(matchesSearch('', 'Genesis')).toBe(false);
    expect(matchesSearch('   ', 'Genesis')).toBe(false);
  });
});
