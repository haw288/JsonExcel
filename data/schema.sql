CREATE TABLE IF NOT EXISTS templates (
    template_id SERIAL PRIMARY KEY,
    sekousha_id INTEGER NOT NULL,
    file_name TEXT NOT NULL,
    keiyaku_flag SMALLINT NOT NULL DEFAULT 0,
    type TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sheets (
    sheet_id SERIAL PRIMARY KEY,
    template_id INTEGER NOT NULL,
    sheet_name TEXT NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    FOREIGN KEY (template_id) REFERENCES templates(template_id) ON DELETE CASCADE,
    UNIQUE(template_id, sheet_name)
);

CREATE TABLE IF NOT EXISTS json_keys (
    json_key_id SERIAL PRIMARY KEY,
    key_name TEXT UNIQUE NOT NULL,
    description TEXT,
    array_source TEXT, -- e.g. 'Seikyuusho_SDT'; NULL = top-level key
    document_type TEXT -- which templates.type this key applies to; NULL = shared/both
);

CREATE TABLE IF NOT EXISTS mappings (
    mapping_id SERIAL PRIMARY KEY,
    sheet_id INTEGER NOT NULL,
    cell TEXT NOT NULL,
    cell_array TEXT,
    json_key_id INTEGER,
    kotei_koumoku TEXT,
    array_index INTEGER, -- 0-based index into array_source; NULL = n/a or "all items"
    FOREIGN KEY (sheet_id) REFERENCES sheets(sheet_id) ON DELETE CASCADE,
    FOREIGN KEY (json_key_id) REFERENCES json_keys(json_key_id) ON DELETE CASCADE,
    UNIQUE(sheet_id, cell)
);