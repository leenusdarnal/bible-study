import { describe, expect, it } from 'vitest';
import { resolveReaderNavigation } from './reader-navigation';

describe('provisional reader navigation', () => {
  it('resolves a chapter and keeps the index status visible', () => {
    const result = resolveReaderNavigation('GEN', 2);
    expect(result?.current.id).toBe('chapter-protestant-66-gen-002');
    expect(result?.indexStatus).toBe('proposed_not_verified');
  });

  it('provides adjacent chapters without wrapping at the book boundaries', () => {
    const first = resolveReaderNavigation('GEN', 1);
    const last = resolveReaderNavigation('GEN', 50);
    expect(first?.previous).toBeNull();
    expect(first?.next?.chapterOrder).toBe(2);
    expect(last?.previous?.chapterOrder).toBe(49);
    expect(last?.next).toBeNull();
  });

  it('normalises USFM codes and rejects invalid references', () => {
    expect(resolveReaderNavigation('gen', 1)?.current.bookName).toBe('Genesis');
    expect(resolveReaderNavigation('UNKNOWN', 1)).toBeUndefined();
    expect(resolveReaderNavigation('GEN', 0)).toBeUndefined();
    expect(resolveReaderNavigation('GEN', 51)).toBeUndefined();
    expect(resolveReaderNavigation('GEN', 1.5)).toBeUndefined();
    expect(resolveReaderNavigation('G', 1)).toBeUndefined();
  });
});
