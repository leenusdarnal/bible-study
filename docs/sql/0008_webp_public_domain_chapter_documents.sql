-- Migration 0008: WEBP public-domain chapter documents.
-- This migration supports only the exact, owner-approved unchanged WEBP Protestant Edition.
-- Canonical USX is stored as D1 TEXT in the existing production database; no object storage is created.
-- The migration runner applies the ALTER TABLE statement only when the column is absent.

CREATE TABLE IF NOT EXISTS bible_study_schema_migrations (
  version TEXT PRIMARY KEY NOT NULL,
  checksum_sha256 TEXT NOT NULL
    CHECK (length(checksum_sha256) = 64 AND checksum_sha256 NOT GLOB '*[^0-9a-f]*'),
  applied_at INTEGER NOT NULL
);

ALTER TABLE scripture_import_files
ADD COLUMN canonical_usx_content TEXT
  CHECK (
    canonical_usx_content IS NULL
    OR length(CAST(canonical_usx_content AS BLOB)) <= 1800000
  );

CREATE TABLE IF NOT EXISTS translation_chapter_documents (
  id TEXT PRIMARY KEY NOT NULL,
  import_run_id TEXT NOT NULL,
  edition_id TEXT NOT NULL,
  versification_scheme_id TEXT NOT NULL,
  work_id TEXT NOT NULL,
  chapter_id TEXT NOT NULL,
  source_file_id TEXT NOT NULL,
  source_member TEXT NOT NULL,
  source_member_sha256 TEXT NOT NULL
    CHECK (
      length(source_member_sha256) = 64
      AND source_member_sha256 NOT GLOB '*[^0-9a-f]*'
    ),
  chapter_label TEXT NOT NULL,
  chapter_order INTEGER NOT NULL CHECK (chapter_order > 0),
  verse_count INTEGER NOT NULL CHECK (verse_count > 0),
  content_sha256 TEXT NOT NULL
    CHECK (
      length(content_sha256) = 64
      AND content_sha256 NOT GLOB '*[^0-9a-f]*'
    ),
  content_json TEXT NOT NULL
    CHECK (
      json_valid(content_json)
      AND length(CAST(content_json AS BLOB)) <= 1800000
    ),
  search_text TEXT NOT NULL,
  CHECK (
    length(CAST(content_json AS BLOB))
    + length(CAST(search_text AS BLOB)) <= 1800000
  ),
  created_at INTEGER NOT NULL,
  updated_at INTEGER NOT NULL,
  FOREIGN KEY (import_run_id, edition_id, versification_scheme_id)
    REFERENCES scripture_import_runs(id, edition_id, versification_scheme_id) ON DELETE RESTRICT,
  FOREIGN KEY (edition_id, versification_scheme_id)
    REFERENCES translation_editions(id, versification_scheme_id) ON DELETE RESTRICT,
  FOREIGN KEY (chapter_id, versification_scheme_id, work_id)
    REFERENCES scheme_chapters(id, scheme_id, work_id) ON DELETE RESTRICT,
  FOREIGN KEY (import_run_id, source_file_id)
    REFERENCES scripture_import_files(import_run_id, id) ON DELETE RESTRICT,
  UNIQUE (edition_id, chapter_id),
  UNIQUE (import_run_id, work_id, chapter_id)
);

CREATE INDEX IF NOT EXISTS idx_translation_chapter_documents_lookup
  ON translation_chapter_documents(edition_id, work_id, chapter_order);
CREATE INDEX IF NOT EXISTS idx_translation_chapter_documents_source
  ON translation_chapter_documents(import_run_id, source_file_id);
CREATE TRIGGER IF NOT EXISTS trg_import_files_canonical_usx_content_required
BEFORE INSERT ON scripture_import_files
WHEN NEW.parse_status = 'parsed'
AND (
  NEW.canonical_usx_content IS NULL
  OR length(CAST(NEW.canonical_usx_content AS BLOB)) > 1800000
)
BEGIN
  SELECT RAISE(ABORT, 'parsed WEBP source file requires bounded canonical USX content in D1');
END;

CREATE TRIGGER IF NOT EXISTS trg_import_files_canonical_usx_content_required_update
BEFORE UPDATE OF parse_status, canonical_usx_content ON scripture_import_files
WHEN NEW.parse_status = 'parsed'
AND (
  NEW.canonical_usx_content IS NULL
  OR length(CAST(NEW.canonical_usx_content AS BLOB)) > 1800000
)
BEGIN
  SELECT RAISE(ABORT, 'parsed WEBP source file requires bounded canonical USX content in D1');
END;

CREATE TRIGGER IF NOT EXISTS trg_import_publish_webp_public_domain_scope
BEFORE UPDATE OF status ON scripture_import_runs
WHEN NEW.status = 'published'
AND NEW.edition_id = 'edition-webp-updated'
AND (
  COALESCE(json_extract(NEW.manifest_json, '$.publication_profile'), '') <> 'webp-public-domain-66-v1'
  OR NEW.source_archive_sha256 <> '0f08bed55ed9806c0f49390f824f5b6a05ce9b3de9546c39a190e7fd406b4a10'
  OR COALESCE(json_extract(NEW.manifest_json, '$.owner_approval_reference'), '') <> 'OWNER-APPROVAL-2026-12-26'
  OR COALESCE(json_extract(NEW.manifest_json, '$.source_archive.signature_verification.status'), '') <> 'verified'
  OR COALESCE(json_extract(NEW.manifest_json, '$.source_archive.signature_verification.signer_fingerprint'), '') <> '54D714D76956DA6673DC1EEA5F62009D93505F26'
  OR COALESCE(json_extract(NEW.manifest_json, '$.rights.rights_status'), '') <> 'approved'
  OR COALESCE(json_extract(NEW.manifest_json, '$.rights.permissions.redistribute'), 0) <> 1
  OR COALESCE(json_extract(NEW.manifest_json, '$.storage.mode'), '') <> 'd1_public_domain'
  OR COALESCE(json_extract(NEW.manifest_json, '$.storage.unchanged_source_text'), 0) <> 1
  OR COALESCE(json_extract(NEW.manifest_json, '$.expected.book_count'), 0) <> 66
  OR COALESCE(json_extract(NEW.manifest_json, '$.expected.chapter_count'), 0) <> 1189
  OR COALESCE(json_extract(NEW.manifest_json, '$.expected.verse_address_count'), 0) <> 31103
  OR (SELECT COUNT(*) FROM scripture_import_files WHERE import_run_id = NEW.id) <> 68
  OR (SELECT COUNT(*) FROM scripture_import_files WHERE import_run_id = NEW.id AND parse_status = 'parsed') <> 66
  OR (SELECT COUNT(*) FROM scripture_import_files WHERE import_run_id = NEW.id AND parse_status = 'skipped') <> 2
  OR EXISTS (
    SELECT 1 FROM scripture_import_files
    WHERE import_run_id = NEW.id
      AND parse_status NOT IN ('parsed', 'skipped')
  )
  OR EXISTS (
    SELECT 1 FROM scripture_import_files
    WHERE import_run_id = NEW.id
      AND parse_status = 'parsed'
      AND (
        canonical_usx_content IS NULL
        OR canonical_usx_object_key IS NULL
        OR canonical_usx_sha256 IS NULL
      )
  )
  OR (SELECT COUNT(DISTINCT work_id) FROM scripture_import_files WHERE import_run_id = NEW.id AND parse_status = 'parsed') <> 66
  OR (SELECT COUNT(*) FROM scheme_chapters WHERE scheme_id = NEW.versification_scheme_id) <> 1189
  OR (SELECT COUNT(*) FROM scripture_units WHERE scheme_id = NEW.versification_scheme_id) <> 0
  OR (SELECT COUNT(*) FROM translation_texts WHERE edition_id = NEW.edition_id) <> 0
  OR (SELECT COUNT(*) FROM translation_chapter_documents WHERE import_run_id = NEW.id) <> 1189
  OR (SELECT COALESCE(SUM(verse_count), 0) FROM translation_chapter_documents WHERE import_run_id = NEW.id) <> 31103
  OR (SELECT COUNT(DISTINCT work_id) FROM translation_chapter_documents WHERE import_run_id = NEW.id) <> 66
  OR EXISTS (
    SELECT 1
    FROM translation_chapter_documents d
    LEFT JOIN scripture_import_files f
      ON f.import_run_id = d.import_run_id AND f.id = d.source_file_id
    WHERE d.import_run_id = NEW.id
      AND (f.id IS NULL OR f.parse_status <> 'parsed')
  )
  OR COALESCE(json_extract(NEW.validation_summary_json, '$.preflight.status'), '') <> 'passed'
  OR COALESCE(json_extract(NEW.validation_summary_json, '$.readback.verified'), 0) <> 1
  OR COALESCE(json_extract(NEW.validation_summary_json, '$.readback.canonical_usx_file_count'), 0) <> 66
  OR COALESCE(json_extract(NEW.validation_summary_json, '$.readback.chapter_document_count'), 0) <> 1189
  OR COALESCE(json_extract(NEW.validation_summary_json, '$.readback.verse_address_count'), 0) <> 31103
)
BEGIN
  SELECT RAISE(ABORT, 'WEBP publication requires the exact approved source, 66 books, 1189 chapters, 31103 verses and verified D1 read-back');
END;

CREATE TRIGGER IF NOT EXISTS trg_translation_chapter_documents_no_insert_after_publish
BEFORE INSERT ON translation_chapter_documents
WHEN EXISTS (
  SELECT 1 FROM scripture_import_runs r
  WHERE r.id = NEW.import_run_id AND r.status = 'published'
)
BEGIN
  SELECT RAISE(ABORT, 'published chapter documents are immutable');
END;

CREATE TRIGGER IF NOT EXISTS trg_translation_chapter_documents_no_update_after_publish
BEFORE UPDATE ON translation_chapter_documents
WHEN EXISTS (
  SELECT 1 FROM scripture_import_runs r
  WHERE r.id = OLD.import_run_id AND r.status = 'published'
)
BEGIN
  SELECT RAISE(ABORT, 'published chapter documents are immutable');
END;

CREATE TRIGGER IF NOT EXISTS trg_translation_chapter_documents_no_delete_after_publish
BEFORE DELETE ON translation_chapter_documents
WHEN EXISTS (
  SELECT 1 FROM scripture_import_runs r
  WHERE r.id = OLD.import_run_id AND r.status = 'published'
)
BEGIN
  SELECT RAISE(ABORT, 'published chapter documents are immutable');
END;

CREATE TRIGGER IF NOT EXISTS trg_scripture_units_no_insert_after_webp_publish
BEFORE INSERT ON scripture_units
WHEN EXISTS (
  SELECT 1 FROM translation_editions e
  JOIN scripture_import_runs r ON r.edition_id = e.id
  WHERE e.id = 'edition-webp-updated'
    AND e.versification_scheme_id = NEW.scheme_id
    AND r.status = 'published'
)
BEGIN
  SELECT RAISE(ABORT, 'published WEBP source-native units are immutable');
END;

CREATE TRIGGER IF NOT EXISTS trg_translation_texts_no_insert_after_webp_publish
BEFORE INSERT ON translation_texts
WHEN NEW.edition_id = 'edition-webp-updated'
AND EXISTS (
  SELECT 1 FROM scripture_import_runs r
  WHERE r.edition_id = NEW.edition_id AND r.status = 'published'
)
BEGIN
  SELECT RAISE(ABORT, 'published WEBP text is immutable');
END;

CREATE TRIGGER IF NOT EXISTS trg_scheme_chapters_no_insert_after_webp_publish
BEFORE INSERT ON scheme_chapters
WHEN EXISTS (
  SELECT 1 FROM translation_editions e
  JOIN scripture_import_runs r ON r.edition_id = e.id
  WHERE e.id = 'edition-webp-updated'
    AND e.versification_scheme_id = NEW.scheme_id
    AND r.status = 'published'
)
BEGIN
  SELECT RAISE(ABORT, 'published WEBP chapter identities are immutable');
END;

CREATE TRIGGER IF NOT EXISTS trg_scheme_chapters_no_update_after_webp_publish
BEFORE UPDATE ON scheme_chapters
WHEN EXISTS (
  SELECT 1 FROM translation_editions e
  JOIN scripture_import_runs r ON r.edition_id = e.id
  WHERE e.id = 'edition-webp-updated'
    AND e.versification_scheme_id = OLD.scheme_id
    AND r.status = 'published'
)
BEGIN
  SELECT RAISE(ABORT, 'published WEBP chapter identities are immutable');
END;

CREATE TRIGGER IF NOT EXISTS trg_scheme_chapters_no_delete_after_webp_publish
BEFORE DELETE ON scheme_chapters
WHEN EXISTS (
  SELECT 1 FROM translation_editions e
  JOIN scripture_import_runs r ON r.edition_id = e.id
  WHERE e.id = 'edition-webp-updated'
    AND e.versification_scheme_id = OLD.scheme_id
    AND r.status = 'published'
)
BEGIN
  SELECT RAISE(ABORT, 'published WEBP chapter identities are immutable');
END;

CREATE TRIGGER IF NOT EXISTS trg_scripture_units_no_update_after_webp_publish
BEFORE UPDATE ON scripture_units
WHEN EXISTS (
  SELECT 1 FROM translation_editions e
  JOIN scripture_import_runs r ON r.edition_id = e.id
  WHERE e.id = 'edition-webp-updated'
    AND e.versification_scheme_id = OLD.scheme_id
    AND r.status = 'published'
)
BEGIN
  SELECT RAISE(ABORT, 'published WEBP source-native units are immutable');
END;

CREATE TRIGGER IF NOT EXISTS trg_scripture_units_no_delete_after_webp_publish
BEFORE DELETE ON scripture_units
WHEN EXISTS (
  SELECT 1 FROM translation_editions e
  JOIN scripture_import_runs r ON r.edition_id = e.id
  WHERE e.id = 'edition-webp-updated'
    AND e.versification_scheme_id = OLD.scheme_id
    AND r.status = 'published'
)
BEGIN
  SELECT RAISE(ABORT, 'published WEBP source-native units are immutable');
END;

CREATE TRIGGER IF NOT EXISTS trg_translation_texts_no_update_after_webp_publish
BEFORE UPDATE ON translation_texts
WHEN OLD.edition_id = 'edition-webp-updated'
AND EXISTS (
  SELECT 1 FROM scripture_import_runs r
  WHERE r.edition_id = OLD.edition_id AND r.status = 'published'
)
BEGIN
  SELECT RAISE(ABORT, 'published WEBP text is immutable');
END;

CREATE TRIGGER IF NOT EXISTS trg_translation_texts_no_delete_after_webp_publish
BEFORE DELETE ON translation_texts
WHEN OLD.edition_id = 'edition-webp-updated'
AND EXISTS (
  SELECT 1 FROM scripture_import_runs r
  WHERE r.edition_id = OLD.edition_id AND r.status = 'published'
)
BEGIN
  SELECT RAISE(ABORT, 'published WEBP text is immutable');
END;
