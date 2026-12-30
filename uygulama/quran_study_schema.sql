CREATE TABLE IF NOT EXISTS quran_study_sources (
    id TEXT PRIMARY KEY,
    metadata TEXT NOT NULL CHECK (json_valid(metadata)),
    sha256 TEXT NOT NULL,
    audit TEXT NOT NULL CHECK (json_valid(audit))
);

CREATE TABLE IF NOT EXISTS quran_meals (
    source_id TEXT NOT NULL REFERENCES quran_study_sources(id),
    unit_id INTEGER NOT NULL REFERENCES quran_units(id),
    text TEXT NOT NULL CHECK (length(trim(text)) > 0),
    PRIMARY KEY (unit_id, source_id)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS quran_glosses (
    source_id TEXT NOT NULL REFERENCES quran_study_sources(id),
    unit_id INTEGER NOT NULL,
    position INTEGER NOT NULL,
    source_form TEXT NOT NULL,
    text TEXT NOT NULL,
    lookup TEXT NOT NULL,
    url TEXT NOT NULL,
    FOREIGN KEY (unit_id, position) REFERENCES quran_words(unit_id, position),
    PRIMARY KEY (unit_id, position, source_id)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS quran_morphology (
    unit_id INTEGER NOT NULL,
    position INTEGER NOT NULL,
    segment INTEGER NOT NULL,
    source_form TEXT NOT NULL,
    tag TEXT NOT NULL,
    features TEXT NOT NULL,
    lemma TEXT NOT NULL,
    lemma_key TEXT NOT NULL,
    root TEXT NOT NULL,
    root_key TEXT NOT NULL,
    FOREIGN KEY (unit_id, position) REFERENCES quran_words(unit_id, position),
    PRIMARY KEY (unit_id, position, segment)
) WITHOUT ROWID;

CREATE INDEX IF NOT EXISTS quran_morph_root ON quran_morphology(root_key, unit_id, position);
CREATE INDEX IF NOT EXISTS quran_morph_lemma ON quran_morphology(lemma_key, unit_id, position);

CREATE TABLE IF NOT EXISTS quran_word_lookup (
    form_key TEXT NOT NULL,
    unit_id INTEGER NOT NULL,
    position INTEGER NOT NULL,
    FOREIGN KEY (unit_id, position) REFERENCES quran_words(unit_id, position),
    PRIMARY KEY (form_key, unit_id, position)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS quran_lexicon (
    id INTEGER PRIMARY KEY,
    word TEXT NOT NULL,
    arabic_key TEXT NOT NULL,
    turkish TEXT NOT NULL,
    turkish_key TEXT NOT NULL,
    root TEXT NOT NULL,
    root_key TEXT NOT NULL,
    note TEXT NOT NULL,
    source TEXT NOT NULL,
    locator TEXT NOT NULL,
    url TEXT NOT NULL,
    UNIQUE (word, turkish, source, locator)
);

CREATE TABLE IF NOT EXISTS quran_tafsir_candidates (
    dataset_line INTEGER PRIMARY KEY,
    origin TEXT NOT NULL CHECK (json_valid(origin)),
    target_id INTEGER NOT NULL REFERENCES quran_units(id),
    occurrences TEXT NOT NULL CHECK (json_valid(occurrences))
);

CREATE TABLE IF NOT EXISTS quran_tafsir_origins (
    unit_id INTEGER NOT NULL REFERENCES quran_units(id),
    dataset_line INTEGER NOT NULL REFERENCES quran_tafsir_candidates(dataset_line),
    PRIMARY KEY (unit_id, dataset_line)
) WITHOUT ROWID;

CREATE INDEX IF NOT EXISTS quran_tafsir_targets ON quran_tafsir_candidates(target_id);

CREATE TABLE IF NOT EXISTS quran_study_notes (
    id INTEGER PRIMARY KEY,
    unit_id INTEGER NOT NULL REFERENCES quran_units(id),
    target_id INTEGER REFERENCES quran_units(id),
    title TEXT NOT NULL,
    note TEXT NOT NULL,
    source TEXT NOT NULL,
    locator TEXT NOT NULL,
    url TEXT NOT NULL,
    relation_kind TEXT NOT NULL CHECK (relation_kind IN ('', 'reference', 'wording', 'topic')),
    state TEXT NOT NULL CHECK (state IN ('draft', 'source_checked')),
    created_at TEXT NOT NULL,
    seed_key TEXT UNIQUE,
    CHECK ((target_id IS NULL) = (relation_kind = '')),
    CHECK (target_id IS NULL OR unit_id <> target_id)
);

CREATE INDEX IF NOT EXISTS quran_study_notes_origin ON quran_study_notes(unit_id, id);
CREATE INDEX IF NOT EXISTS quran_study_notes_target ON quran_study_notes(target_id, id);
