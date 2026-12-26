import { error } from '@sveltejs/kit';
import type { PageServerLoad } from './$types';
import { buildStructuredNodeTree } from '$lib/scripture/content-tree';
import { resolveReaderNavigation } from '$lib/scripture/reader-navigation';

type EditionRow = {
  id: string;
  name: string;
  versification_scheme_id: string;
};

type ChapterRow = {
  id: string;
  chapter_label: string;
  chapter_order: number;
  verse_count: number;
};

type PublishedChapterRow = ChapterRow & {
  chapter_id: string;
  content_json: string;
  content_sha256: string;
  source_member: string;
  source_member_sha256: string;
  work_id: string;
  work_usfm_code: string;
  book_name: string;
  testament: 'old' | 'new';
};

type ChapterDocument = {
  schema_version: number;
  edition: Record<string, unknown>;
  source: Record<string, unknown>;
  book: { id: string; usfm_code: string; name: string };
  chapter: { id: string; label: string; order: number };
  verse_projections: Array<Record<string, unknown>>;
  content_blocks: Array<Record<string, unknown> & { nodes: ReturnType<typeof buildStructuredNodeTree> }>;
  document_events: Array<Record<string, unknown>>;
  source_preservation: Record<string, unknown>;
};

function sha256Hex(value: string): Promise<string> {
  const encoded = new TextEncoder().encode(value);
  const stableBuffer = new ArrayBuffer(encoded.byteLength);
  new Uint8Array(stableBuffer).set(encoded);
  return crypto.subtle.digest('SHA-256', stableBuffer).then((digest) =>
    Array.from(new Uint8Array(digest), (byte) => byte.toString(16).padStart(2, '0')).join('')
  );
}

function parsePublishedChapter(row: PublishedChapterRow): ChapterDocument {
  let parsed: unknown;
  try {
    parsed = JSON.parse(row.content_json);
  } catch {
    error(500, 'Published chapter content is invalid.');
  }

  if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
    error(500, 'Published chapter content is invalid.');
  }

  const document = parsed as Record<string, unknown>;
  const book = document.book as Record<string, unknown> | undefined;
  const chapter = document.chapter as Record<string, unknown> | undefined;
  const preservation = document.source_preservation as Record<string, unknown> | undefined;
  const projections = document.verse_projections;
  const blocks = document.content_blocks;
  const events = document.document_events;

  if (
    document.schema_version !== 1 ||
    book?.usfm_code !== row.work_usfm_code ||
    book?.id !== row.work_id ||
    chapter?.id !== row.chapter_id ||
    chapter?.label !== row.chapter_label ||
    chapter?.order !== row.chapter_order ||
    !Array.isArray(projections) ||
    projections.length !== row.verse_count ||
    !Array.isArray(blocks) ||
    !Array.isArray(events) ||
    preservation?.text_unchanged !== true ||
    preservation?.punctuation_unchanged !== true ||
    preservation?.source_marker_attributes_retained !== true ||
    preservation?.footnote_and_cross_reference_nodes_retained !== true ||
    preservation?.source_order_retained !== true
  ) {
    error(500, 'Published chapter content did not match its source metadata.');
  }

  const contentBlocks = blocks.map((value) => {
    if (!value || typeof value !== 'object' || Array.isArray(value)) {
      error(500, 'Published chapter contains an invalid content block.');
    }
    const block = value as Record<string, unknown>;
    try {
      return {
        ...block,
        nodes: buildStructuredNodeTree(block.nodes)
      };
    } catch {
      error(500, 'Published chapter structure failed validation.');
    }
  });

  return {
    schema_version: 1,
    edition: (document.edition as Record<string, unknown>) ?? {},
    source: (document.source as Record<string, unknown>) ?? {},
    book: book as ChapterDocument['book'],
    chapter: chapter as ChapterDocument['chapter'],
    verse_projections: projections as Array<Record<string, unknown>>,
    content_blocks: contentBlocks as ChapterDocument['content_blocks'],
    document_events: events as Array<Record<string, unknown>>,
    source_preservation: preservation
  };
}

export const load: PageServerLoad = async ({ params, platform }) => {
  const bookCode = params.bookCode.trim().toUpperCase();
  const chapterOrder = Number(params.chapterOrder);

  if (!/^[A-Z0-9]{3}$/.test(bookCode) || !/^[1-9]\d*$/.test(params.chapterOrder) || !Number.isSafeInteger(chapterOrder)) {
    error(404, 'Chapter not found.');
  }

  const db = platform?.env?.DB;
  if (db) {
    const editionResult = await db.prepare(`
      SELECT
        e.id,
        e.name,
        e.versification_scheme_id
      FROM translation_editions e
      INNER JOIN scripture_import_runs r
        ON r.edition_id = e.id AND r.status = 'published'
      WHERE e.code = ? AND e.status = 'available'
      LIMIT 1
    `).bind('WEBP').all<EditionRow>();

    const edition = editionResult.results[0];
    if (edition) {
      const chapterResult = await db.prepare(`
        SELECT
          d.id,
          d.chapter_id,
          d.chapter_label,
          d.chapter_order,
          d.verse_count,
          d.content_json,
          d.content_sha256,
          d.source_member,
          d.source_member_sha256,
          d.work_id,
          sw.usfm_code AS work_usfm_code,
          sw.standard_name AS book_name,
          sw.testament
        FROM translation_chapter_documents d
        INNER JOIN scripture_import_runs r
          ON r.id = d.import_run_id AND r.status = 'published'
        INNER JOIN translation_editions e
          ON e.id = d.edition_id AND e.status = 'available'
        INNER JOIN scriptural_works sw ON sw.id = d.work_id
        WHERE e.id = ? AND sw.usfm_code = ? AND d.chapter_order = ?
        LIMIT 1
      `).bind(edition.id, bookCode, chapterOrder).all<PublishedChapterRow>();

      const chapter = chapterResult.results[0];
      if (!chapter) error(404, 'Chapter not found.');

      const actualHash = await sha256Hex(chapter.content_json);
      if (actualHash !== chapter.content_sha256) {
        error(500, 'Published chapter integrity verification failed.');
      }

      const navigationResult = await db.prepare(`
        SELECT
          d.id,
          d.chapter_label,
          d.chapter_order,
          d.verse_count
        FROM translation_chapter_documents d
        INNER JOIN scripture_import_runs r
          ON r.id = d.import_run_id AND r.status = 'published'
        INNER JOIN translation_editions e
          ON e.id = d.edition_id AND e.status = 'available'
        WHERE e.id = ? AND d.work_id = ?
        ORDER BY d.chapter_order ASC
      `).bind(edition.id, chapter.work_id).all<ChapterRow>();

      const chapters = navigationResult.results;
      if (
        chapters.length === 0 ||
        chapters[chapterOrder - 1]?.id !== chapter.id ||
        chapters[chapterOrder - 1]?.chapter_order !== chapterOrder
      ) {
        error(500, 'Published chapter navigation did not match the source scheme.');
      }

      const current = {
        id: chapter.id,
        workUsfmCode: chapter.work_usfm_code,
        bookName: chapter.book_name,
        testament: chapter.testament,
        chapterLabel: chapter.chapter_label,
        chapterOrder: chapter.chapter_order
      };
      const reader = {
        current,
        chapters: chapters.map((item) => ({
          id: item.id,
          workUsfmCode: chapter.work_usfm_code,
          bookName: chapter.book_name,
          testament: chapter.testament,
          chapterLabel: item.chapter_label,
          chapterOrder: item.chapter_order
        })),
        previous: chapters[chapterOrder - 2]
          ? {
              id: chapters[chapterOrder - 2].id,
              workUsfmCode: chapter.work_usfm_code,
              bookName: chapter.book_name,
              testament: chapter.testament,
              chapterLabel: chapters[chapterOrder - 2].chapter_label,
              chapterOrder: chapters[chapterOrder - 2].chapter_order
            }
          : null,
        next: chapters[chapterOrder]
          ? {
              id: chapters[chapterOrder].id,
              workUsfmCode: chapter.work_usfm_code,
              bookName: chapter.book_name,
              testament: chapter.testament,
              chapterLabel: chapters[chapterOrder].chapter_label,
              chapterOrder: chapters[chapterOrder].chapter_order
            }
          : null,
        indexStatus: 'source_native_verified' as const
      };

      return {
        reader,
        publishedChapter: parsePublishedChapter(chapter),
        editionName: edition.name,
        sourceMember: chapter.source_member
      };
    }
  }

  const reader = resolveReaderNavigation(bookCode, chapterOrder);
  if (!reader) error(404, 'Chapter not found.');

  return {
    reader,
    publishedChapter: null,
    editionName: null,
    sourceMember: null
  };
};
