import type { PageServerLoad } from './$types';

type SearchBook = {
  position: number;
  display_name: string;
  work_id: string;
  testament: 'old' | 'new';
  usfm_code: string;
};

type ScriptureMatch = {
  id: string;
  book_name: string;
  book_code: string;
  chapter_label: string;
  chapter_order: number;
  verse_count: number;
  excerpt: string;
};

export const load: PageServerLoad = async ({ platform, url }) => {
  const initialSearch = (url.searchParams.get('search') ?? '').trim().slice(0, 160);
  if (!platform?.env?.DB) {
    return {
      books: [] as SearchBook[],
      databaseAvailable: false,
      initialSearch,
      scriptureMatches: [] as ScriptureMatch[],
      scriptureSearchAvailable: false
    };
  }

  const db = platform.env.DB;
  const { results: books } = await db.prepare(\`
    SELECT
      cb.position,
      cb.display_name,
      sw.id AS work_id,
      sw.testament,
      sw.usfm_code
    FROM canon_books cb
    INNER JOIN scriptural_works sw ON sw.id = cb.work_id
    WHERE cb.canon_id = ? AND cb.is_included = 1
    ORDER BY cb.position ASC
  \`).bind('canon-protestant-66').all<SearchBook>();

  const editionResult = await db.prepare(\`
    SELECT e.id
    FROM translation_editions e
    INNER JOIN scripture_import_runs r
      ON r.edition_id = e.id AND r.status = 'published'
    WHERE e.code = ? AND e.status = 'available'
    LIMIT 1
  \`).bind('WEBP').all<{ id: string }>();

  const scriptureEdition = editionResult.results[0];
  let scriptureMatches: ScriptureMatch[] = [];

  if (scriptureEdition && initialSearch.length >= 2) {
    const result = await db.prepare(\`
      SELECT
        d.id,
        sw.standard_name AS book_name,
        sw.usfm_code AS book_code,
        d.chapter_label,
        d.chapter_order,
        d.verse_count,
        substr(
          d.search_text,
          CASE
            WHEN instr(lower(d.search_text), lower(?)) > 70
              THEN instr(lower(d.search_text), lower(?)) - 70
            ELSE 1
          END,
          240
        ) AS excerpt
      FROM translation_chapter_documents d
      INNER JOIN scripture_import_runs r
        ON r.id = d.import_run_id AND r.status = 'published'
      INNER JOIN translation_editions e
        ON e.id = d.edition_id AND e.status = 'available'
      INNER JOIN scriptural_works sw ON sw.id = d.work_id
      WHERE e.id = ?
        AND instr(lower(d.search_text), lower(?)) > 0
      ORDER BY sw.usfm_code ASC, d.chapter_order ASC
      LIMIT 24
    \`).bind(initialSearch, initialSearch, scriptureEdition.id, initialSearch).all<ScriptureMatch>();

    scriptureMatches = result.results;
  }

  return {
    books,
    databaseAvailable: true,
    initialSearch,
    scriptureMatches,
    scriptureSearchAvailable: Boolean(scriptureEdition)
  };
};
