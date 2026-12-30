CREATE TABLE IF NOT EXISTS quran_dictionary_articles (
    id INTEGER PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES quran_study_sources(id),
    headword_key TEXT NOT NULL,
    publication TEXT NOT NULL CHECK (json_valid(publication)),
    article TEXT NOT NULL CHECK (json_valid(article))
);

CREATE TABLE IF NOT EXISTS quran_word_articles (
    unit_id INTEGER NOT NULL,
    position INTEGER NOT NULL,
    article_id INTEGER NOT NULL REFERENCES quran_dictionary_articles(id),
    FOREIGN KEY (unit_id, position) REFERENCES quran_words(unit_id, position),
    PRIMARY KEY (unit_id, position, article_id)
) WITHOUT ROWID;

CREATE INDEX IF NOT EXISTS quran_articles_by_headword ON quran_dictionary_articles(headword_key);
CREATE INDEX IF NOT EXISTS quran_articles_by_article ON quran_word_articles(article_id);

CREATE TABLE IF NOT EXISTS quran_verse_witnesses (
    unit_id INTEGER NOT NULL REFERENCES quran_units(id),
    source_id TEXT NOT NULL REFERENCES quran_study_sources(id),
    kind TEXT NOT NULL CHECK (kind IN ('meal-witness', 'gloss-witness')),
    publication TEXT NOT NULL CHECK (json_valid(publication)),
    passage TEXT NOT NULL CHECK (json_valid(passage)),
    PRIMARY KEY (unit_id, source_id)
) WITHOUT ROWID;
