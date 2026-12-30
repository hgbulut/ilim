import json
import re
import sqlite3
import unicodedata as unicode
from contextlib import closing, nullcontext
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree

from .archive import ArchiveError, json_text, search_key, timestamp
from .model import CitationInput, RecordInput

EDITION = "tanzil-uthmani-1.1"
BUNDLE = Path(__file__).resolve().parent.parent / "arsiv" / "kuran" / EDITION
SOURCE_KINDS = ("text", "numbered", "metadata")
PARTS = {"juzs": "juz", "hizbs": "rub", "manzils": "manzil", "rukus": "ruku", "pages": "page", "sajdas": "sajda"}
JOINING_MARKS = {"\u0640", "\u06e5", "\u06e6"}
DIVISION_SIGNS = {"\u06de", "\u06e9"}


def parse_numbered(data):
    rows = {}
    for row in data.decode("utf-8-sig").splitlines():
        if not row or row.startswith("#"):
            continue
        surah, ayah, text = row.split("|", 2)
        key = (int(surah), int(ayah))
        if key in rows:
            raise ValueError(f"Tekrarlı numaralı metin {key}")
        rows[key] = text
    return rows


def read_bundle(folder):
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    if manifest["edition"] != EDITION:
        raise ValueError("Beklenmeyen Kur’an metin sürümü.")
    data = {}
    for kind in SOURCE_KINDS:
        file = manifest["files"][kind]
        name = file["file"]
        if name != Path(name).name:
            raise ValueError("Geçersiz kaynak dosyası adı.")
        original = (folder / name).read_bytes()
        if len(original) != file["bytes"] or sha256(original).hexdigest() != file["sha256"]:
            raise ValueError(f"Kaynak dosyasının özeti eşleşmedi ({name}).")
        data[kind] = original
    metadata = ElementTree.fromstring(data["metadata"])
    text = ElementTree.fromstring(data["text"])
    numbered = parse_numbered(data["numbered"])
    surahs = [(int(s.get("index")), s.get("name"), s.get("tname"), int(s.get("ayas"))) for s in metadata.findall("./suras/sura")]
    if [item[0] for item in surahs] != list(range(1, 115)) or sum(item[3] for item in surahs) != 6236:
        raise ValueError("Sûre üstverisi Kûfe sayımıyla uyuşmuyor.")
    expected = [(number, ayah) for number, _, _, total in surahs for ayah in range(1, total + 1)]
    if list(numbered) != expected:
        raise ValueError("Numaralı metnin sırası veya sûre dağılımı farklı.")

    ayat = []
    openings = {}
    for surah in text.findall("sura"):
        number = int(surah.get("index"))
        for ayah in surah.findall("aya"):
            index = int(ayah.get("index"))
            raw = ayah.attrib["text"]
            opening = ayah.get("bismillah")
            if opening is not None:
                if index != 1 or number in openings or not opening:
                    raise ValueError(f"Besmele konumu uyuşmuyor ({number}:{index}).")
                openings[number] = opening
            if not raw or (opening + " " + raw if opening else raw) != numbered.get((number, index)):
                raise ValueError(f"XML/TXT metin farkı ({number}:{index}).")
            ayat.append((number, index, raw))
    if [(s, a) for s, a, _ in ayat] != expected or set(openings) != set(range(2, 115)) - {9}:
        raise ValueError("XML âyet sırası veya sûre başı besmeleleri uyuşmuyor.")

    parts = []
    for tag, kind in PARTS.items():
        for part in metadata.findall(f"./{tag}/*"):
            parts.append((kind, int(part.get("index")), int(part.get("sura")), int(part.get("aya")), part.get("type", "")))
    return manifest, data, surahs, ayat, openings, parts


def character_kind(char):
    code = ord(char)
    if char.isspace():
        return "space"
    if char in DIVISION_SIGNS:
        return "sign"
    if char in JOINING_MARKS:
        return "modifier"
    if 0x064B <= code <= 0x0652:
        return "diacritic"
    category = unicode.category(char)
    if category.startswith("M"):
        return "quran_mark" if 0x06D6 <= code <= 0x06ED else "orthographic_mark"
    return "letter" if category == "Lo" and unicode.name(char, "").startswith("ARABIC LETTER ") else "other"


def analyse(text):
    """Keep every Unicode scalar and its position in the source string."""
    kinds = [character_kind(char) for char in text]
    word_spans = []
    positions = {}
    for token in re.finditer(r"[^\s\u06de\u06e9]+", text):
        start, stop = token.span()
        if "letter" not in kinds[start:stop]:
            continue
        position = len(word_spans) + 1
        word_spans.append((position, start, stop, token.group()))
        letter = 0
        for offset in range(start, stop):
            if kinds[offset] == "letter":
                letter += 1
            positions[offset] = (position, letter or None)
    chars = [(offset, ord(char), kinds[offset], *positions.get(offset, (None, None))) for offset, char in enumerate(text)]
    return word_spans, chars


def quran_search_key(text):
    text = text.translate(str.maketrans({"ٱ": "ا", "۞": " ", "۩": " ", "ۥ": "", "ۦ": ""}))
    return " ".join(search_key(text).split())


class QuranCatalog:
    def __init__(self, archive, bundle=BUNDLE):
        self.archive = archive
        self.bundle = bundle

    def load(self):
        with self.archive.connect() as db:
            if db.execute("SELECT 1 FROM quran_editions WHERE id = ?", (EDITION,)).fetchone():
                return
        manifest, files, surahs, ayat, openings, parts = read_bundle(self.bundle)
        counts = {"surahs": len(surahs), "ayahs": len(ayat), "openings": len(openings), "words": 0,
                  "letters": 0, "marks": 0, "codepoints": 0}
        opening_counts = dict.fromkeys(("words", "letters", "marks", "codepoints"), 0)
        with self.archive.connect(write=True) as db:
            if db.execute("SELECT 1 FROM quran_editions WHERE id = ?", (EDITION,)).fetchone():
                return
            db.execute("INSERT INTO quran_editions VALUES (?,?,?,?)", (EDITION, json_text(manifest), "{}", timestamp()))
            db.executemany("INSERT INTO quran_files VALUES (?,?,?)", ((EDITION, key, data) for key, data in files.items()))
            db.executemany("INSERT INTO quran_surahs VALUES (?,?,?,?,?)", ((EDITION, *s) for s in surahs))
            for surah, ayah, raw in ayat + [(s, 0, value) for s, value in openings.items()]:
                words, chars = analyse(raw)
                letters = sum(item[2] == "letter" for item in chars)
                marks = sum(item[2] in {"diacritic", "orthographic_mark", "quran_mark"} for item in chars)
                metrics = {"words": len(words), "letters": letters, "marks": marks, "codepoints": len(chars)}
                tally = counts if ayah else opening_counts
                for name, count in metrics.items():
                    tally[name] += count
                unit_id = db.execute("""
                    INSERT INTO quran_units(edition_id, surah, ayah, text, search_text, word_count, letter_count, mark_count, codepoint_count)
                    VALUES (?,?,?,?,?,?,?,?,?)
                    """, (EDITION, surah, ayah, raw, quran_search_key(raw), *metrics.values())).lastrowid
                db.executemany("INSERT INTO quran_words VALUES (?,?,?,?,?)", ((unit_id, *item) for item in words))
                db.executemany("INSERT INTO quran_characters VALUES (?,?,?,?,?,?)", ((unit_id, *item) for item in chars))
            db.executemany("INSERT INTO quran_parts VALUES (?,?,?,?,?,?)", ((EDITION, *item) for item in parts))
            audit = {"counts": counts, "opening_counts": opening_counts, "xml_txt_matches": len(ayat),
                     "method": "Tanzil XML ve numaralı TXT, sûre başı besmelesi dahil kod noktası düzeyinde karşılaştırıldı.",
                     "scope": "Aynı yayıncının iki dosya biçimi ve sûre üstverisi.", "analysis_version": "unicode-scalar-1"}
            db.execute("UPDATE quran_editions SET audit = ? WHERE id = ?", (json_text(audit), EDITION))

    def edition(self, db):
        data = db.execute("SELECT * FROM quran_editions WHERE id = ?", (EDITION,)).fetchone()
        if data is None:
            raise ArchiveError("Kur’an sürümü bulunamadı.", 404)
        return {"manifest": json.loads(data["manifest"]), "audit": json.loads(data["audit"]), "imported_at": data["imported_at"]}

    def catalog(self):
        with self.archive.connect() as db:
            source = self.edition(db)
            comparison = self.comparison(source["manifest"])
            if comparison:
                source["comparison"] = {key: value for key, value in comparison.items() if key != "different_unicode_lo_addresses"}
            return {**source, "surahs": [dict(row) for row in db.execute("""
                SELECT number, arabic_name, transliteration, ayah_count FROM quran_surahs
                WHERE edition_id = ? ORDER BY number
                """, (EDITION,))]}

    def comparison(self, manifest=None):
        report = self.bundle / "comparison.json"
        if not report.is_file():
            return None
        if manifest is None:
            with self.archive.connect() as db:
                manifest = self.edition(db)["manifest"]
        data = json.loads(report.read_text(encoding="utf-8"))
        if data["tanzil_xml_sha256"] != manifest["files"]["text"]["sha256"]:
            return None
        return data

    def chapter(self, number):
        with self.archive.connect() as db:
            surah = db.execute("""
                SELECT number, arabic_name, transliteration, ayah_count FROM quran_surahs WHERE edition_id = ? AND number = ?
                """, (EDITION, number)).fetchone()
            if surah is None:
                raise ArchiveError("Sûre bulunamadı.", 404)
            rows = [dict(row) for row in db.execute("""
                SELECT ayah, text, word_count, letter_count, mark_count, codepoint_count FROM quran_units
                WHERE edition_id = ? AND surah = ? ORDER BY ayah
                """, (EDITION, number))]
            opening = rows.pop(0) if rows[0]["ayah"] == 0 else None
            if opening:
                opening["ayah"] = None
            return {"surah": dict(surah), "opening": opening, "ayat": rows}

    def unit(self, db, surah, ayah):
        row = db.execute("""
            SELECT u.*, s.arabic_name, s.transliteration, n.record_id FROM quran_units u
            JOIN quran_surahs s ON s.edition_id = u.edition_id AND s.number = u.surah
            LEFT JOIN quran_notes n ON n.unit_id = u.id
            WHERE u.edition_id = ? AND u.surah = ? AND u.ayah = ?
            """, (EDITION, surah, ayah)).fetchone()
        if row is None:
            raise ArchiveError("Sûre veya âyet bulunamadı.", 404)
        return row

    def detail(self, surah, ayah):
        with self.archive.connect() as db:
            row = self.unit(db, surah, ayah)
            unit = {key: row[key] for key in ("edition_id", "surah", "ayah", "text", "word_count", "letter_count",
                                             "mark_count", "codepoint_count", "arabic_name", "transliteration", "record_id")}
            if not ayah:
                unit["ayah"] = None
            unit["words"] = [dict(item) for item in db.execute("""
                SELECT position, start_offset, end_offset, text FROM quran_words WHERE unit_id = ? ORDER BY position
                """, (row["id"],))]
            unit["characters"] = [dict(item) for item in db.execute("""
                SELECT offset, codepoint, kind, word_position, letter_position FROM quran_characters WHERE unit_id = ? ORDER BY offset
                """, (row["id"],))]
            return unit

    def find(self, query, exact, limit, offset):
        query = query.strip()
        address = re.fullmatch(r"(\d{1,3})\s*[:/]\s*(\d{1,3})", query)
        if address:
            surah, ayah = (int(value) for value in address.groups())
            clause, parameters = "u.surah = ? AND u.ayah = ?", (surah, ayah)
        else:
            query = query if exact else quran_search_key(query)
            if not query:
                return {"items": [], "has_more": False}
            column = "u.text" if exact else "u.search_text"
            clause, parameters = f"instr({column}, ?) > 0", (query,)
        with self.archive.connect() as db:
            rows = db.execute(f"""
                SELECT u.surah, u.ayah, u.text, s.arabic_name FROM quran_units u
                JOIN quran_surahs s ON s.edition_id = u.edition_id AND s.number = u.surah
                WHERE u.edition_id = ? AND u.ayah > 0 AND ({clause}) ORDER BY u.surah, u.ayah LIMIT ? OFFSET ?
                """, (EDITION, *parameters, limit + 1, offset)).fetchall()
            return {"items": [dict(row) for row in rows[:limit]], "has_more": len(rows) > limit}

    def attach(self, surah, ayah, *, connection=None):
        if ayah < 1:
            raise ArchiveError("Bir âyet numarası seçin.")
        scope = self.archive.connect(write=True) if connection is None else nullcontext(connection)
        with scope as db:
            unit = self.unit(db, surah, ayah)
            if unit["record_id"]:
                return {"id": unit["record_id"]}
            manifest = self.edition(db)["manifest"]
            source = db.execute("SELECT * FROM records WHERE kind = 'source' AND identifier = ?", (EDITION,)).fetchone()
            if source is None:
                source = self.archive.save_record(RecordInput(
                    kind="source", title=manifest["label"], identifier=EDITION, language="ar",
                    description=manifest["copyright"], details={"source_type": "Dijital veri seti", "institution": manifest["publisher"],
                        "version": "1.1", "url": manifest["project_url"], "access": "Açık tam metin", "rights": manifest["license_url"]},
                ), connection=db)
            key = f"{surah}:{ayah}"
            record = self.archive.save_record(RecordInput(
                kind="quran", title=f"{key} · {unit['arabic_name']}", identifier=f"quran:{EDITION}:{key}",
                body=unit["text"], language="ar", details={"surah": surah, "ayah": ayah, "numbering": manifest["numbering"],
                    "reading": manifest["reading"], "transmission": manifest["transmission"], "text_version": manifest["label"]},
            ), connection=db)
            db.execute("INSERT INTO quran_notes VALUES (?,?)", (unit["id"], record["id"]))
            self.archive.add_citation(record["id"], CitationInput(
                source_id=source["id"], owner_revision=record["content_revision"], source_revision=source["content_revision"],
                locator=key, url=f"https://tanzil.net/#{key}", note="Tanzil Uthmani 1.1 XML konumu.",
            ), connection=db)
            return {"id": record["id"]}

    def source_file(self, kind):
        with self.archive.connect() as db:
            row = db.execute("SELECT content FROM quran_files WHERE edition_id = ? AND kind = ?", (EDITION, kind)).fetchone()
            if row is None:
                raise ArchiveError("Kaynak dosyası bulunamadı.", 404)
            return self.edition(db)["manifest"]["files"][kind]["file"], row["content"]

    def parts(self):
        with self.archive.connect() as db:
            return [dict(row) for row in db.execute("""
                SELECT kind, ordinal, surah, ayah, label FROM quran_parts WHERE edition_id = ? ORDER BY kind, ordinal
                """, (EDITION,))]

    def export(self, level):
        queries = {
            "verse": "SELECT surah, ayah, text, word_count, letter_count, mark_count, codepoint_count FROM quran_units WHERE edition_id = ? ORDER BY surah, ayah",
            "word": """SELECT u.surah, u.ayah, w.position, w.start_offset, w.end_offset, w.text
                FROM quran_units u JOIN quran_words w ON w.unit_id = u.id WHERE u.edition_id = ? ORDER BY u.surah, u.ayah, w.position""",
            "character": """SELECT u.surah, u.ayah, c.offset, c.codepoint, c.kind, c.word_position, c.letter_position
                FROM quran_units u JOIN quran_characters c ON c.unit_id = u.id WHERE u.edition_id = ? ORDER BY u.surah, u.ayah, c.offset""",
        }
        with closing(sqlite3.connect(self.archive.path, check_same_thread=False)) as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN")
            source = self.edition(db)
            source["original_notice"] = "\n".join(
                line for line in db.execute("SELECT content FROM quran_files WHERE edition_id = ? AND kind = 'numbered'", (EDITION,))
                .fetchone()["content"].decode("utf-8-sig").splitlines() if line.startswith("#")
            )
            yield json_text({"type": "source", "level": level, "description": "ayah=null indicates an unnumbered surah opening", **source}) + "\n"
            rows = db.execute(queries[level], (EDITION,))
            while batch := rows.fetchmany(512):
                lines = []
                for row in batch:
                    item = dict(row)
                    item["ayah"] = item["ayah"] or None
                    if level == "character":
                        item["text"] = chr(item["codepoint"])
                    lines.append(json_text(item) + "\n")
                yield "".join(lines)
