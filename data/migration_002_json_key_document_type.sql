-- Tags each json_key with which document type it applies to, so the mapping
-- screen can show only the relevant keys for the selected template.
-- Safe to run multiple times.

ALTER TABLE json_keys ADD COLUMN IF NOT EXISTS document_type TEXT;

COMMENT ON COLUMN json_keys.document_type IS
    'Which template.type this key applies to (e.g. ''請求書'', ''総括書''); NULL = shared/used by both';

-- All keys seeded so far (migration_001) came from Seikyuusho_SDT, which is
-- the invoice (請求書) payload. Tag them accordingly.
-- Any pre-existing 総括書-only keys already in your DB are NOT covered by
-- this UPDATE (this script has no way to know which rows those are) --
-- tag them manually afterwards, e.g.:
--   UPDATE json_keys SET document_type = '総括書' WHERE key_name IN ('...', '...');
UPDATE json_keys
SET document_type = '請求書'
WHERE array_source = 'Seikyuusho_SDT'
  AND document_type IS NULL;

ALTER TABLE json_keys DROP CONSTRAINT json_keys_key_name_key;
ALTER TABLE json_keys ADD CONSTRAINT json_keys_key_name_doctype_key UNIQUE (key_name, document_type);
