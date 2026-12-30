CREATE TABLE IF NOT EXISTS records (
    id INTEGER PRIMARY KEY,
    kind TEXT NOT NULL,
    title TEXT NOT NULL,
    language TEXT NOT NULL,
    identifier TEXT NOT NULL,
    parent_id INTEGER REFERENCES records(id),
    description TEXT NOT NULL,
    body TEXT NOT NULL,
    details TEXT NOT NULL CHECK (json_valid(details)),
    state TEXT NOT NULL DEFAULT 'draft' CHECK (state IN ('draft','review','verified','disputed')),
    reviewer TEXT NOT NULL DEFAULT '',
    review_note TEXT NOT NULL DEFAULT '',
    reviewed_at TEXT,
    revision INTEGER NOT NULL DEFAULT 1,
    content_revision INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS records_kind ON records(kind, title, id);
CREATE INDEX IF NOT EXISTS records_parent ON records(parent_id);
CREATE UNIQUE INDEX IF NOT EXISTS records_identifier ON records(kind, identifier) WHERE identifier <> '';

CREATE TABLE IF NOT EXISTS names (
    record_id INTEGER NOT NULL REFERENCES records(id),
    language TEXT NOT NULL,
    form TEXT NOT NULL,
    value TEXT NOT NULL,
    scheme TEXT NOT NULL,
    PRIMARY KEY (record_id, language, form, value, scheme)
);

CREATE VIRTUAL TABLE IF NOT EXISTS record_search USING fts5(
    title, variants, content, tokenize = 'unicode61 remove_diacritics 0', prefix = '2 3'
);

CREATE TABLE IF NOT EXISTS citations (
    id INTEGER PRIMARY KEY,
    owner_id INTEGER NOT NULL REFERENCES records(id),
    owner_revision INTEGER NOT NULL,
    source_id INTEGER NOT NULL REFERENCES records(id),
    source_revision INTEGER NOT NULL,
    volume TEXT NOT NULL,
    page TEXT NOT NULL,
    folio TEXT NOT NULL,
    locator TEXT NOT NULL,
    digital_page TEXT NOT NULL,
    url TEXT NOT NULL,
    quotation TEXT NOT NULL,
    reviewer TEXT NOT NULL,
    note TEXT NOT NULL,
    created_at TEXT NOT NULL,
    CHECK (owner_id <> source_id),
    CHECK (page <> '' OR folio <> '' OR locator <> '')
);

CREATE INDEX IF NOT EXISTS citations_owner ON citations(owner_id, id DESC);
CREATE INDEX IF NOT EXISTS citations_source ON citations(source_id);

CREATE VIEW IF NOT EXISTS citation_status AS
SELECT citations.*,
       citations.owner_revision = owner.content_revision AND
       citations.source_revision = source.content_revision AS is_current,
       citations.owner_revision = owner.content_revision AND
       citations.source_revision = source.content_revision AND
       source.state = 'verified' AND citations.reviewer <> '' AS is_checked
FROM citations
JOIN records AS owner ON owner.id = citations.owner_id
JOIN records AS source ON source.id = citations.source_id;

CREATE TABLE IF NOT EXISTS relations (
    id INTEGER PRIMARY KEY,
    subject_id INTEGER NOT NULL REFERENCES records(id),
    predicate TEXT NOT NULL,
    object_id INTEGER NOT NULL REFERENCES records(id),
    evidence_id INTEGER REFERENCES citations(id),
    object_revision INTEGER NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('draft','review','verified','disputed')),
    reviewer TEXT NOT NULL,
    note TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    updated_at TEXT NOT NULL,
    CHECK (subject_id <> object_id),
    UNIQUE (subject_id, predicate, object_id)
);

CREATE INDEX IF NOT EXISTS relations_object ON relations(object_id, id DESC);

CREATE TABLE IF NOT EXISTS chain_steps (
    chain_id INTEGER NOT NULL REFERENCES records(id),
    position INTEGER NOT NULL CHECK (position > 0),
    person_id INTEGER NOT NULL REFERENCES records(id),
    person_revision INTEGER NOT NULL,
    evidence_id INTEGER NOT NULL REFERENCES citations(id),
    wording TEXT NOT NULL,
    note TEXT NOT NULL,
    PRIMARY KEY (chain_id, position)
);

CREATE INDEX IF NOT EXISTS chain_steps_person ON chain_steps(person_id, chain_id);

CREATE TABLE IF NOT EXISTS history (
    id INTEGER PRIMARY KEY,
    record_id INTEGER NOT NULL REFERENCES records(id),
    action TEXT NOT NULL,
    snapshot TEXT NOT NULL CHECK (json_valid(snapshot)),
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS history_record ON history(record_id, id DESC);
