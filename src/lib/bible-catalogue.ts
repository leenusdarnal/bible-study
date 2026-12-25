export type CanonBook = {
  position: number;
  display_name: string;
  work_id: string;
  testament: 'old' | 'new';
  usfm_code: string;
  chapter_count: number;
};

export type TestamentFilter = 'all' | 'old' | 'new';

export const BOOK_COLLECTIONS = [
  {
    id: 'pentateuch',
    label: 'Pentateuch',
    description: 'The five books of Moses.',
    usfmCodes: ['GEN', 'EXO', 'LEV', 'NUM', 'DEU']
  },
  {
    id: 'history',
    label: 'History & Acts',
    description: 'Israel’s history and the beginnings of the early church.',
    usfmCodes: ['JOS', 'JDG', 'RUT', '1SA', '2SA', '1KI', '2KI', '1CH', '2CH', 'EZR', 'NEH', 'EST', 'ACT']
  },
  {
    id: 'poetry',
    label: 'Poetry & Wisdom',
    description: 'Songs, prayers, proverbs and reflective writings.',
    usfmCodes: ['JOB', 'PSA', 'PRO', 'ECC', 'SNG']
  },
  {
    id: 'prophets',
    label: 'Prophets',
    description: 'The prophetic books of the Old Testament.',
    usfmCodes: ['ISA', 'JER', 'LAM', 'EZK', 'DAN', 'HOS', 'JOL', 'AMO', 'OBA', 'JON', 'MIC', 'NAM', 'HAB', 'ZEP', 'HAG', 'ZEC', 'MAL']
  },
  {
    id: 'gospels',
    label: 'Gospels',
    description: 'Four accounts of the life and ministry of Jesus.',
    usfmCodes: ['MAT', 'MRK', 'LUK', 'JHN']
  },
  {
    id: 'letters',
    label: 'Letters',
    description: 'Letters to early Christian communities and individuals.',
    usfmCodes: ['ROM', '1CO', '2CO', 'GAL', 'EPH', 'PHP', 'COL', '1TH', '2TH', '1TI', '2TI', 'TIT', 'PHM', 'HEB', 'JAS', '1PE', '2PE', '1JN', '2JN', '3JN', 'JUD']
  },
  {
    id: 'apocalyptic',
    label: 'Apocalyptic',
    description: 'The final book of the New Testament.',
    usfmCodes: ['REV']
  }
] as const;

export type BookCollectionId = (typeof BOOK_COLLECTIONS)[number]['id'];
export type BookCollectionFilter = 'all' | BookCollectionId;

const COLLECTION_BY_BOOK = new Map<string, (typeof BOOK_COLLECTIONS)[number]>(
  BOOK_COLLECTIONS.flatMap((collection) => collection.usfmCodes.map((code) => [code, collection] as const))
);

export function getBookCollection(usfmCode: string) {
  return COLLECTION_BY_BOOK.get(usfmCode);
}

export function filterCanonBooks(
  books: CanonBook[],
  search: string,
  testament: TestamentFilter,
  collection: BookCollectionFilter = 'all'
): CanonBook[] {
  const term = search.trim().toLowerCase();
  return books.filter((book) => {
    const matchesSearch = book.display_name.toLowerCase().includes(term);
    const matchesTestament = testament === 'all' || book.testament === testament;
    const matchesCollection = collection === 'all' || getBookCollection(book.usfm_code)?.id === collection;
    return matchesSearch && matchesTestament && matchesCollection;
  });
}

export function resolveInitialBook(books: CanonBook[], requestedBook: string | null): string {
  if (requestedBook && books.some((book) => book.work_id === requestedBook)) return requestedBook;
  return books[0]?.work_id ?? '';
}
