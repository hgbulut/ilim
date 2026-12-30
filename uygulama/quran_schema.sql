CREATE TABLE IF NOT EXISTS quran_editions (
    id TEXT PRIMARY KEY,
    manifest TEXT NOT NULL CHECK (json_valid(manifest)),
    audit TEXT NOT NULL CHECK (json_valid(audit)),
    imported_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS quran_files (
    edition_id TEXT NOT NULL REFERENCES quran_editions(id),
    kind TEXT NOT NULL CHECK (kind IN ('text', 'numbered', 'metadata')),
    content BLOB NOT NULL,
    PRIMARY KEY (edition_id, kind)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS quran_surahs (
    edition_id TEXT NOT NULL REFERENCES quran_editions(id),
    number INTEGER NOT NULL CHECK (number BETWEEN 1 AND 114),
    arabic_name TEXT NOT NULL,
    transliteration TEXT NOT NULL,
    ayah_count INTEGER NOT NULL CHECK (ayah_count > 0),
    PRIMARY KEY (edition_id, number)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS quran_units (
    id INTEGER PRIMARY KEY,
    edition_id TEXT NOT NULL,
    surah INTEGER NOT NULL,
    ayah INTEGER NOT NULL CHECK (ayah >= 0),
    text TEXT NOT NULL,
    search_text TEXT NOT NULL,
    word_count INTEGER NOT NULL,
    letter_count INTEGER NOT NULL,
    mark_count INTEGER NOT NULL,
    codepoint_count INTEGER NOT NULL,
    FOREIGN KEY (edition_id, surah) REFERENCES quran_surahs(edition_id, number),
    UNIQUE (edition_id, surah, ayah)
);

CREATE TABLE IF NOT EXISTS quran_words (
    unit_id INTEGER NOT NULL REFERENCES quran_units(id),
    position INTEGER NOT NULL,
    start_offset INTEGER NOT NULL,
    end_offset INTEGER NOT NULL,
    text TEXT NOT NULL,
    PRIMARY KEY (unit_id, position)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS quran_characters (
    unit_id INTEGER NOT NULL REFERENCES quran_units(id),
    offset INTEGER NOT NULL,
    codepoint INTEGER NOT NULL,
    kind TEXT NOT NULL,
    word_position INTEGER,
    letter_position INTEGER,
    FOREIGN KEY (unit_id, word_position) REFERENCES quran_words(unit_id, position),
    PRIMARY KEY (unit_id, offset)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS quran_parts (
    edition_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    ordinal INTEGER NOT NULL,
    surah INTEGER NOT NULL,
    ayah INTEGER NOT NULL CHECK (ayah > 0),
    label TEXT NOT NULL,
    FOREIGN KEY (edition_id, surah, ayah) REFERENCES quran_units(edition_id, surah, ayah),
    PRIMARY KEY (edition_id, kind, ordinal)
) WITHOUT ROWID;

CREATE INDEX IF NOT EXISTS quran_parts_address ON quran_parts(edition_id, kind, surah, ayah);

CREATE TABLE IF NOT EXISTS quran_notes (
    unit_id INTEGER PRIMARY KEY REFERENCES quran_units(id),
    record_id INTEGER NOT NULL UNIQUE REFERENCES records(id)
);
