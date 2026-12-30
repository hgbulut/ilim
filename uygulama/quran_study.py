import gzip
import json
import re
import unicodedata as unicode
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .archive import ArchiveError, json_text, search_key, timestamp
from .model import RequiredText, validate_url
from .quran import EDITION, parse_numbered

from .paths import study_folder

SOURCES = study_folder()
ORTHOGRAPHY = str.maketrans({"ٱ": "ا", "ـ": "", "ۥ": "", "ۦ": ""})
BUCKWALTER = str.maketrans(
    "'>&<}AbptvjHxd*rzs$SDTZEg_fqklmnhwYyFNKaui~o^#" + chr(96) + '{:@"[;,.!-+%]',
    "ءأؤإئابةتثجحخدذرزسشصضطظعغـفقكلمنهوىيًٌٍَُِّْٰٓٔٱۣۜ۟۠ۢۥۦ۪ۭۨ۫۬",
)
MORPH_ADDRESS = re.compile(r"\((\d+):(\d+):(\d+):(\d+)\)")


def arabic_key(value):
    return "".join(ch for ch in unicode.normalize("NFC", value).translate(ORTHOGRAPHY)
                   if not unicode.category(ch).startswith("M"))


def address(value):
    if not re.fullmatch(r"\d{1,3}:\d{1,3}", value):
        raise ArchiveError("Âyet adresini sûre:âyet biçiminde girin.")
    return tuple(map(int, value.split(":")))


class StudyNote(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: RequiredText
    note: str = Field(min_length=1, max_length=8000)
    source: RequiredText
    locator: RequiredText
    url: str = Field(default="", max_length=1500)
    target: str = Field(default="", max_length=12)
    relation_kind: Literal["", "reference", "wording", "topic"] = ""

    @field_validator("url")
    @classmethod
    def check_url(cls, value):
        return validate_url(value)


class LexiconEntry(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    word: RequiredText
    turkish: RequiredText
    root: str = Field(default="", max_length=30)
    note: str = Field(default="", max_length=3000)
    source: RequiredText
    locator: RequiredText
    url: str = Field(default="", max_length=1500)

    @field_validator("url")
    @classmethod
    def check_url(cls, value):
        return validate_url(value)


class QuranStudy:
    def __init__(self, catalog, folder=SOURCES):
        self.catalog = catalog
        self.archive = catalog.archive
        self.folder = folder

    def load(self):
        manifest = json.loads((self.folder / "manifest.json").read_text(encoding="utf-8"))
        # The public release ships a source catalogue, not the private study packs.
        if self.folder == SOURCES:
            manifest = [s for s in manifest if (self.folder / s["file"]).is_file()]
        start = json.loads((self.folder / "baslangic.json").read_text(encoding="utf-8"))
        with self.archive.connect(write=True) as db:
            units = {(surah, ayah): item for surah, ayah, item in db.execute(
                "SELECT surah, ayah, id FROM quran_units WHERE edition_id = ? AND ayah > 0", (EDITION,))}
            previous = dict(db.execute("SELECT id, sha256 FROM quran_study_sources"))
            words = defaultdict(dict)
            if any(source["id"] not in previous and source["kind"] in {"morphology", "gloss"} for source in manifest):
                for unit, pos, text in db.execute("""
                    SELECT w.unit_id, w.position, w.text FROM quran_words w
                    JOIN quran_units u ON u.id = w.unit_id WHERE u.edition_id = ? AND u.ayah > 0
                    ORDER BY w.unit_id, w.position
                    """, (EDITION,)):
                    words[unit][pos] = text
            for source in manifest:
                identifier = source["id"]
                digest = source["sha256"]
                if identifier in previous:
                    if previous[identifier] != digest:
                        raise ValueError("Çalışma kaynağının kimliği ve özeti uyuşmuyor.")
                    continue
                raw = (self.folder / source["file"]).read_bytes()
                if sha256(raw).hexdigest() != digest:
                    raise ValueError(f"Çalışma dosyasının özeti uyuşmuyor ({identifier}).")
                db.execute("INSERT INTO quran_study_sources VALUES (?,?,?,?)", (identifier, json_text(source), digest, "{}"))
                importer = {"meal": self.load_meal, "gloss": self.load_glosses,
                            "morphology": self.load_morphology, "candidate": self.load_candidates,
                            "dictionary-index": self.load_articles, "meal-witness": self.load_witnesses,
                            "gloss-witness": self.load_witnesses}[source["kind"]]
                audit = importer(db, identifier, raw, units, words)
                db.execute("UPDATE quran_study_sources SET audit = ? WHERE id = ?", (json_text(audit), identifier))
            for word, tr, root, source, locator, url, note in start["lexicon"]:
                db.execute("""
                    INSERT INTO quran_lexicon(word, arabic_key, turkish, turkish_key, root, root_key, note, source, locator, url)
                    VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(word, turkish, source, locator) DO NOTHING
                    """, (word, arabic_key(word), tr, search_key(tr), root, arabic_key(root), note, source, locator, url))
            for entry in start["notes"]:
                key = address(entry["from"])
                data = StudyNote(**{field: entry[field] for field in ("title", "note", "source", "locator", "url", "relation_kind")},
                                 target=entry.get("to", ""))
                self.insert_note(db, units[key], units.get(address(data.target)) if data.target else None,
                                 data, "source_checked", entry["key"])

    @staticmethod
    def load_articles(db, identifier, raw, units, words):
        data = json.loads(raw)
        locations = set()
        for article in data["entries"]:
            publication = data["sources"][article["source"]]
            item = {key: value for key, value in article.items() if key != "words"}
            row = db.execute("""
                INSERT INTO quran_dictionary_articles(source_id, headword_key, publication, article) VALUES (?,?,?,?)
                """, (identifier, arabic_key(article["headword"]), json_text(publication), json_text(item)))
            for location in article["words"]:
                verse, pos = location.rsplit(":", 1)
                db.execute("INSERT INTO quran_word_articles VALUES (?,?,?)",
                           (units[address(verse)], int(pos), row.lastrowid))
                locations.add(location)
        return {"articles": len(data["entries"]), "words": len(locations)}

    @staticmethod
    def load_witnesses(db, identifier, raw, units, words):
        data = json.loads(raw)
        for witness in data["verses"]:
            db.execute("""INSERT INTO quran_verse_witnesses
                SELECT ?, id, json_extract(metadata, '$.kind'), ?, ? FROM quran_study_sources WHERE id = ?""",
                       (units[address(witness["verse"])], json_text(data["source"]), json_text(witness), identifier))
        return {"ayat": len(data["verses"])}

    @staticmethod
    def load_meal(db, identifier, raw, units, words):
        translations = parse_numbered(raw)
        if set(translations) != set(units) or any(not text.strip() for text in translations.values()):
            raise ValueError(f"Meal adresleri veya metinleri eksik ({identifier}).")
        db.executemany("INSERT INTO quran_meals VALUES (?,?,?)",
                       ((identifier, units[key], text) for key, text in translations.items()))
        return {"ayat": len(translations), "check": "Bütün âyet adresleri ve boş metinler denetlendi."}

    @staticmethod
    def load_glosses(db, identifier, raw, units, words):
        skipped, missing, linked = [], [], 0
        for item in json.loads(raw):
            key = address(item["verse"])
            unit = units[key]
            local = words[unit]
            source = item["words"]
            if len(source) != len(local) or any(
                arabic_key(row["arabic"]) != arabic_key(local[pos]) or row["position"] != pos
                for pos, row in enumerate(source, 1)
            ):
                skipped.append(item["verse"])
                continue
            for row in source:
                pos = row["position"]
                if row["text"].strip() in {"", "-", "—"}:
                    missing.append(f"{item['verse']}:{pos}")
                    continue
                db.execute("INSERT INTO quran_glosses VALUES (?,?,?,?,?,?,?)",
                           (identifier, unit, pos, row["arabic"], row["text"], search_key(row["text"]), item["url"]))
                linked += 1
        return {"words": linked, "skipped_verses": skipped, "missing_glosses": missing,
                "check": "Âyet adresi, kelime sayısı, kelime sırası ve sadeleştirilmiş Arapça yazım."}

    @staticmethod
    def load_morphology(db, identifier, raw, units, words):
        by_verse = defaultdict(lambda: defaultdict(list))
        for line in raw.decode("utf-8-sig").splitlines():
            if not line.startswith("("):
                continue
            location, form, tag, features = line.split("\t")
            surah, ayah, position, segment = map(int, MORPH_ADDRESS.fullmatch(location).groups())
            fields = dict(field.split(":", 1) for field in features.split("|") if ":" in field)
            lemma = fields.get("LEM", "").translate(BUCKWALTER)
            root = fields.get("ROOT", "").translate(BUCKWALTER)
            by_verse[surah, ayah][position].append((segment, form.translate(BUCKWALTER), tag, features,
                                                   lemma, arabic_key(lemma), root, arabic_key(root)))
        if set(by_verse) != set(units):
            raise ValueError("Morfoloji dosyasının âyet adresleri uyuşmuyor.")
        db.executemany("INSERT INTO quran_word_lookup VALUES (?,?,?)",
                       ((arabic_key(text), unit, position)
                        for unit, local in words.items() for position, text in local.items()))
        skipped, linked, segments = [], 0, 0
        for key, annotations in by_verse.items():
            unit = units[key]
            local = words[unit]
            if len(local) != len(annotations):
                skipped.append(f"{key[0]}:{key[1]}")
                continue
            for position, rows in annotations.items():
                form = "".join(row[1] for row in rows)
                if arabic_key(form) != arabic_key(local.get(position, "")):
                    skipped.append(f"{key[0]}:{key[1]}:{position}")
                    continue
                db.executemany("INSERT INTO quran_morphology VALUES (?,?,?,?,?,?,?,?,?,?)",
                               ((unit, position, *row) for row in rows))
                linked += 1
                segments += len(rows)
        return {"words": linked, "segments": segments, "skipped_addresses": skipped,
                "check": "Kaynak parçalarının birleştirilmiş Arapçası aynı kelime konumundaki Tanzil yazımıyla karşılaştırıldı."}

    @staticmethod
    def load_candidates(db, identifier, raw, units, words):
        skipped, imported = [], 0
        for entry in json.loads(gzip.decompress(raw)):
            target = units.get(address(entry["target"]))
            origin = [units.get(address(value)) for value in entry["verses"]]
            if not target or not all(origin) or not entry["occurrences"]:
                skipped.append(entry["line"])
                continue
            db.execute("INSERT INTO quran_tafsir_candidates VALUES (?,?,?,?)",
                       (entry["line"], json_text(entry["verses"]), target, json_text(entry["occurrences"])))
            db.executemany("INSERT INTO quran_tafsir_origins VALUES (?,?)",
                           ((unit, entry["line"]) for unit in dict.fromkeys(origin)))
            imported += 1
        return {"candidates": imported, "invalid_locations": skipped,
                "check": "Başlangıç grubunun ve hedefin âyet adresleri denetlendi. Tefsir pasajları editör incelemesine açık."}

    @staticmethod
    def sources(db):
        return {row["id"]: {**json.loads(row["metadata"]), "audit": json.loads(row["audit"])}
                for row in db.execute("SELECT * FROM quran_study_sources ORDER BY rowid")}

    def overview(self):
        with self.archive.connect() as db:
            return list(self.sources(db).values())

    def evidence_file(self, identifier):
        with self.archive.connect() as db:
            row = db.execute("SELECT metadata, sha256 FROM quran_study_sources WHERE id = ?", (identifier,)).fetchone()
        if row is None:
            raise ArchiveError("Kaynak fişi bulunamadı.", 404)
        source = json.loads(row["metadata"])
        if source["kind"] not in {"dictionary-index", "meal-witness", "gloss-witness"}:
            raise ArchiveError("Bu kaynak için ayrı bir tanık fişi bulunmuyor.", 404)
        raw = (self.folder / source["file"]).read_bytes()
        if sha256(raw).hexdigest() != row["sha256"]:
            raise ArchiveError("Kaynak fişi kayıtlı dosya özetiyle uyuşmuyor.", 409)
        return raw

    def coverage(self, surah):
        with self.archive.connect() as db:
            rows = db.execute("""
                SELECT u.ayah, count(*) AS words,
                       sum(EXISTS (SELECT 1 FROM quran_glosses g
                                   WHERE g.unit_id = w.unit_id AND g.position = w.position)) AS glossed,
                       sum(EXISTS (SELECT 1 FROM quran_word_articles a
                                   WHERE a.unit_id = w.unit_id AND a.position = w.position)) AS linked,
                       EXISTS (SELECT 1 FROM quran_verse_witnesses m
                               WHERE m.unit_id = u.id AND m.kind = 'meal-witness') AS has_meal_witness
                FROM quran_units u JOIN quran_words w ON w.unit_id = u.id
                WHERE u.edition_id = ? AND u.surah = ? AND u.ayah > 0 GROUP BY u.id ORDER BY u.ayah
                """, (EDITION, surah))
            return [dict(row) for row in rows]

    def reading(self, surah, ayah):
        with self.archive.connect() as db:
            unit = self.catalog.unit(db, surah, ayah)["id"]
            sources = self.sources(db)
            meals = [{"source": sources[row["source_id"]], "text": row["text"]}
                     for row in db.execute("SELECT source_id, text FROM quran_meals WHERE unit_id = ?", (unit,))]
            glosses = [{**dict(row), "source_title": sources[row["source_id"]]["title"],
                        "source_note": sources[row["source_id"]]["literature"]} for row in db.execute("""
                SELECT source_id, position, source_form, text, url FROM quran_glosses WHERE unit_id = ?
                ORDER BY position, source_id
                """, (unit,))]
            morphology = [dict(row) for row in db.execute("""
                SELECT position, segment, source_form, tag, features, lemma, root FROM quran_morphology
                WHERE unit_id = ? ORDER BY position, segment
                """, (unit,))]
            articles = [{"position": row["position"], "bundle": row["source_id"], **json.loads(row["article"]),
                         "publication": json.loads(row["publication"])} for row in db.execute("""
                SELECT w.position, a.source_id, a.article, a.publication FROM quran_word_articles w
                JOIN quran_dictionary_articles a ON a.id = w.article_id WHERE w.unit_id = ?
                ORDER BY w.position, a.id""", (unit,))]
            witnesses = defaultdict(list)
            for row in db.execute("SELECT * FROM quran_verse_witnesses WHERE unit_id = ?", (unit,)):
                witnesses[row["kind"]].append({**json.loads(row["passage"]), "bundle": row["source_id"],
                                               "publication": json.loads(row["publication"])})
            return {"meals": meals, "glosses": glosses, "morphology": morphology,
                    "dictionary_articles": articles, "meal_witnesses": witnesses["meal-witness"],
                    "gloss_witnesses": witnesses["gloss-witness"],
                    "morphology_source": sources.get("qac-0.4"),
                    "kuran_yolu": f"https://kuran.diyanet.gov.tr/kuran?sure={surah}&ayet={ayah}&mode=tefsir"}

    def lookup(self, query, offset, limit):
        ar = arabic_key(query.strip())
        tr = search_key(query.strip())
        if not ar.strip() or not tr:
            return {"entries": [], "articles": [], "occurrences": [], "has_more": False}
        with self.archive.connect() as db:
            entries = [dict(row) for row in db.execute("""
                SELECT word, turkish, root, note, source, locator, url FROM quran_lexicon
                WHERE instr(arabic_key, ?) > 0 OR root_key = ? OR instr(turkish_key, ?) > 0 ORDER BY id LIMIT 50
                """, (ar, ar, tr))]
            roots = {ar, *(arabic_key(row["root"]) for row in entries if row["root"])}
            marks = ",".join("?" for _ in roots)
            articles = [{**json.loads(row["article"]), "bundle": row["source_id"], "publication": json.loads(row["publication"]),
                         "locations": json.loads(row["locations"])} for row in db.execute(f"""
                SELECT a.article, a.source_id, a.publication, json_group_array(u.surah || ':' || u.ayah || ':' || w.position) AS locations
                FROM quran_dictionary_articles a JOIN quran_word_articles w ON w.article_id = a.id
                JOIN quran_units u ON u.id = w.unit_id WHERE a.headword_key IN ({marks}) OR a.id IN (
                    SELECT wa.article_id FROM quran_word_articles wa
                    JOIN quran_glosses g ON g.unit_id = wa.unit_id AND g.position = wa.position
                    WHERE instr(g.lookup, ?) > 0
                    UNION
                    SELECT wa.article_id FROM quran_word_articles wa
                    JOIN quran_word_lookup l ON l.unit_id = wa.unit_id AND l.position = wa.position
                    WHERE l.form_key = ?
                    UNION
                    SELECT wa.article_id FROM quran_word_articles wa
                    JOIN quran_morphology m ON m.unit_id = wa.unit_id AND m.position = wa.position
                    WHERE m.root_key IN ({marks}) OR m.lemma_key = ?
                )
                GROUP BY a.id ORDER BY a.id LIMIT 50""", (*roots, tr, ar, *roots, ar))]
            rows = db.execute(f"""
                WITH matched AS (
                    SELECT unit_id, position FROM quran_word_lookup WHERE form_key = ?
                    UNION
                    SELECT w.unit_id, w.position FROM quran_word_articles w
                    JOIN quran_dictionary_articles a ON a.id = w.article_id WHERE a.headword_key IN ({marks})
                    UNION
                    SELECT unit_id, position FROM quran_morphology WHERE root_key IN ({marks}) OR lemma_key = ?
                    UNION
                    SELECT unit_id, position FROM quran_glosses WHERE instr(lookup, ?) > 0
                )
                SELECT u.surah, u.ayah, w.position, w.text, g.text AS gloss
                FROM matched m JOIN quran_units u ON u.id = m.unit_id
                JOIN quran_words w ON w.unit_id = m.unit_id AND w.position = m.position
                LEFT JOIN quran_glosses g ON g.unit_id = w.unit_id AND g.position = w.position
                    AND g.source_id = (SELECT min(g2.source_id) FROM quran_glosses g2
                                       WHERE g2.unit_id = w.unit_id AND g2.position = w.position)
                WHERE u.edition_id = ?
                ORDER BY u.surah, u.ayah, w.position LIMIT ? OFFSET ?
                """, (ar, *roots, *roots, ar, tr, EDITION, limit + 1, offset)).fetchall()
            return {"entries": entries, "articles": articles, "occurrences": [dict(row) for row in rows[:limit]],
                    "has_more": len(rows) > limit}

    def save_lexicon(self, data):
        if not re.search(r"[\u0621-\u064A]", data.word):
            raise ArchiveError("Arapça madde başını Arap harfleriyle girin.")
        with self.archive.connect(write=True) as db:
            row = db.execute("""
                INSERT INTO quran_lexicon(word, arabic_key, turkish, turkish_key, root, root_key, note, source, locator, url)
                VALUES (?,?,?,?,?,?,?,?,?,?)
                """, (data.word, arabic_key(data.word), data.turkish, search_key(data.turkish), data.root,
                      arabic_key(data.root), data.note, data.source, data.locator, data.url))
            return {"id": row.lastrowid}

    def studies(self, surah, ayah, offset=0, limit=20):
        with self.archive.connect() as db:
            verse = self.catalog.unit(db, surah, ayah)
            unit = verse["id"]
            notes = db.execute("""
                SELECT n.id, n.title, n.note, n.source, n.locator, n.url, n.relation_kind, n.state, n.created_at,
                       source.surah AS surah, source.ayah AS ayah,
                       target.surah AS target_surah, target.ayah AS target_ayah
                FROM quran_study_notes n JOIN quran_units source ON source.id = n.unit_id
                LEFT JOIN quran_units target ON target.id = n.target_id
                WHERE n.unit_id = ? OR n.target_id = ? ORDER BY n.id
                """, (unit, unit)).fetchall()
            candidates = db.execute("""
                SELECT c.*, u.surah AS target_surah, u.ayah AS target_ayah
                FROM quran_tafsir_candidates c JOIN quran_units u ON u.id = c.target_id
                WHERE c.target_id = ? OR c.dataset_line IN (
                    SELECT dataset_line FROM quran_tafsir_origins WHERE unit_id = ?
                )
                ORDER BY c.dataset_line LIMIT ? OFFSET ?
                """, (unit, unit, limit + 1, offset)).fetchall()
            items = [{**dict(row), "origin": json.loads(row["origin"]),
                      "occurrences": json.loads(row["occurrences"])} for row in candidates[:limit]]
            passages = [dict(row) for row in db.execute("""
                WITH linked(id) AS (
                    SELECT subject_id FROM relations WHERE object_id = ? AND predicate = 'cross_reference'
                    UNION
                    SELECT object_id FROM relations WHERE subject_id = ? AND predicate = 'passage'
                )
                SELECT p.id, p.title, p.body, p.language FROM linked
                JOIN records p ON p.id = linked.id WHERE p.kind = 'passage'
                ORDER BY p.title, p.id LIMIT 20
                """, (verse["record_id"], verse["record_id"]))]
            return {"notes": [dict(row) for row in notes], "passages": passages, "candidates": items,
                    "has_more": len(candidates) > limit}

    @staticmethod
    def insert_note(db, unit, target, data, state, seed_key=None):
        if bool(target) != bool(data.relation_kind) or unit == target:
            raise ArchiveError("Bağlantı için farklı bir hedef âyet ve ilişki türü gerekir.")
        row = db.execute("""
            INSERT INTO quran_study_notes(unit_id, target_id, title, note, source, locator, url, relation_kind,
                                          state, created_at, seed_key)
            VALUES (?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(seed_key) DO NOTHING
            """, (unit, target, data.title, data.note, data.source, data.locator, data.url,
                  data.relation_kind, state, timestamp(), seed_key))
        return row.lastrowid

    def save(self, surah, ayah, data):
        with self.archive.connect(write=True) as db:
            unit = self.catalog.unit(db, surah, ayah)["id"]
            target_address = address(data.target) if data.target else None
            if target_address and not all(target_address):
                raise ArchiveError("Hedef numaralı bir âyet olmalı.")
            target = self.catalog.unit(db, *target_address)["id"] if target_address else None
            return {"id": self.insert_note(db, unit, target, data, "draft")}
