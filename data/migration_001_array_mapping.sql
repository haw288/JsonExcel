-- Adds support for mapping items inside a top-level JSON array (e.g. Seikyuusho_SDT)
-- to specific sheets/cells, or flattened across all items into one sheet.
-- Safe to run multiple times.

ALTER TABLE json_keys ADD COLUMN IF NOT EXISTS array_source TEXT;
ALTER TABLE mappings ADD COLUMN IF NOT EXISTS array_index INTEGER;

COMMENT ON COLUMN json_keys.array_source IS 'Name of the top-level array this key lives inside (e.g. Seikyuusho_SDT); NULL = top-level key';
COMMENT ON COLUMN mappings.array_index IS '0-based index into array_source; NULL = not applicable, or "all items" (flattened)';

-- Seed json_keys for the fields found inside each Seikyuusho_SDT item.
-- Uses ON CONFLICT DO NOTHING because key_name is globally UNIQUE:
-- if any of these names already exist as a top-level key from a different
-- JSON shape, that row is left untouched and must be reviewed manually.
INSERT INTO json_keys (key_name, description, array_source) VALUES
    ('seikyuubango',    '請求番号',           'Seikyuusho_SDT'),
    ('koujimei',        '工事名',             'Seikyuusho_SDT'),
    ('koujibango',      '工事番号',           'Seikyuusho_SDT'),
    ('F10URIYMD',       '売上日',             'Seikyuusho_SDT'),
    ('F10SHIKENMEI',    '試験名',             'Seikyuusho_SDT'),
    ('F10SURYO',        '数量',               'Seikyuusho_SDT'),
    ('F10Tani',         '単位',               'Seikyuusho_SDT'),
    ('F10TANKA',        '単価',               'Seikyuusho_SDT'),
    ('F10kingaku',      '金額',               'Seikyuusho_SDT'),
    ('F10BIKO',         '備考',               'Seikyuusho_SDT'),
    ('keiyakukingaku',  '契約金額',           'Seikyuusho_SDT'),
    ('dekikin',         '出来金',             'Seikyuusho_SDT'),
    ('dekizei',         '出来税',             'Seikyuusho_SDT'),
    ('seikin',          '請求金額',           'Seikyuusho_SDT'),
    ('kouji_shimebi',   '工事締日',           'Seikyuusho_SDT'),
    ('genbatantousha',  '現場担当者',         'Seikyuusho_SDT')
ON CONFLICT (key_name) DO NOTHING;
