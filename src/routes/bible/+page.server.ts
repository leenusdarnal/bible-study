import type { PageServerLoad } from './$types';
import { resolveInitialBook, type CanonBook } from '$lib/bible-catalogue';

type SourceNativeChapter = {
  id: string;
  book_code: string;
  chapter_label: string;
  chapter_order: number;
};

type PublishedEdition = {
  id: string;
  versification_scheme_id: string;
};

export const load: PageServerLoad = async ({ platform, url }) => {
  if (!platform?.env?.DB) {
    return {
      books: [] as CanonBook[],
      initialBook: '',
      initialSearch: url.searchParams.get('search') ?? '',
      databaseAvailable: false,
      webpAvailable: false,
      sourceNativeChapters: [] as SourceNativeChapter[]
    };
  }

  const db = platform.env.DB;
  const { results } = await db.prepare(`
    SELECT
      cb.position,
      cb.display_name,
      sw.id AS work_id,
      sw.testament,
      sw.usfm_code,
      COUNT(DISTINCT CASE WHEN ir.status = 'published' THEN sc.id END) AS chapter_count
    FROM canon_books cb
    INNER JOIN scriptural_works sw ON sw.id = cb.work_id
    LEFT JOIN scheme_chapters sc ON sc.work_id = sw.id
    LEFT JOIN versification_schemes vs
      ON vs.id = sc.scheme_id AND vs.status = 'verified'
    LEFT JOIN translation_editions e
      ON e.versification_scheme_id = vs.id AND e.code = 'WEBP' AND e.status = 'available'
    LEFT JOIN scripture_import_runs ir
      ON ir.edition_id = e.id AND ir.versification_scheme_id = vs.id AND ir.status = 'published'
    WHERE cb.canon_id = ? AND cb.is_included = 1
    GROUP BY cb.position, cb.display_name, sw.id, sw.testament, sw.usfm_code
    ORDER BY cb.position ASC
  `).bind('canon-protestant-66').all<CanonBook>();

  const editionResult = await db.prepare(`
    SELECT e.id, e.versification_scheme_id
    FROM translation_editions e
    INNER JOIN scripture_import_runs r
      ON r.edition_id = e.id
      AND r.versification_scheme_id = e.versification_scheme_id
      AND r.status = 'published'
    WHERE e.code = 'WEBP' AND e.status = 'available'
    LIMIT 1
  `).bind().all<PublishedEdition>();

  const edition = editionResult.results[0];
  let sourceNativeChapters: SourceNativeChapter[] = [];

  if (edition) {
    const chapterResult = await db.prepare(`
      SELECT DISTINCT
        sc.id,
        sw.usfm_code AS book_code,
        sc.chapter_label,
        sc.chapter_order
      FROM scheme_chapters sc
      INNER JOIN versification_schemes vs
        ON vs.id = sc.scheme_id AND vs.status = 'verified'
      INNER JOIN translation_editions e
        ON e.versification_scheme_id = vs.id
        AND e.id = ?
        AND e.status = 'available'
      INNER JOIN scripture_import_runs r
        ON r.edition_id = e.id
        AND r.versification_scheme_id = vs.id
        AND r.status = 'published'
      INNER JOIN scriptural_works sw ON sw.id = sc.work_id
      INNER JOIN canon_books cb
        ON cb.work_id = sw.id
        AND cb.canon_id = ?
        AND cb.is_included = 1
      ORDER BY cb.position ASC, sc.chapter_order ASC
    `).bind(edition.id, 'canon-protestant-66').all<SourceNativeChapter>();

    sourceNativeChapters = chapterResult.results;
  }

  const initialBook = resolveInitialBook(results, url.searchParams.get('book'));
  return {
    books: results,
    initialBook,
    initialSearch: url.searchParams.get('search') ?? '',
    databaseAvailable: true,
    webpAvailable: Boolean(edition && sourceNativeChapters.length === 1189),
    sourceNativeChapters
  };
};
