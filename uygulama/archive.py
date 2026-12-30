import json
import re
import sqlite3
import unicodedata
from contextlib import closing, contextmanager, nullcontext
from datetime import datetime, timezone
from pathlib import Path

from .model import KINDS, LANGUAGES, NAME_FORMS, RELATIONS, SOURCE_KINDS, validate_url


class ArchiveError(Exception):
    def __init__(self, message, status=422):
        super().__init__(message)
        self.status = status


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def json_text(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def search_key(value):
    value = unicodedata.normalize("NFC", value)
    value = value.translate(str.maketrans({"I": "ı", "İ": "i", "ـ": ""})).casefold()
    return "".join(c for c in unicodedata.normalize("NFD", value) if not unicodedata.category(c).startswith("M"))


def search_expression(query):
    terms = re.findall(r"[^\W_]+", search_key(unicodedata.normalize("NFC", query)))[:12]
    return " AND ".join(f'"{term}"*' for term in terms)


def require_revision(row, revision):
    if revision != row["revision"]:
        raise ArchiveError("Kayıt bu sırada değişti. Güncel kaydı açıp tekrar deneyin.", 409)


class Archive:
    def __init__(self, path):
        self.path = Path(path)

    @contextmanager
    def connect(self, write=False):
        with self.connection() as db:
            try:
                db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
                yield db
                db.commit()
            except sqlite3.IntegrityError as exc:
                db.rollback()
                if "records.kind, records.identifier" in str(exc):
                    raise ArchiveError("Bu tanımlayıcı aynı kayıt türünde kullanılıyor.", 409) from exc
                raise ArchiveError("Kayıt, arşiv bütünlüğüne ilişkin bir kuralla çakışıyor.", 409) from exc
            except BaseException:
                db.rollback()
                raise

    @contextmanager
    def connection(self):
        db = sqlite3.connect(self.path, isolation_level=None, timeout=8)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        try:
            yield db
        finally:
            db.close()

    def initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as db:
            db.execute("PRAGMA journal_mode = WAL")
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version not in {0, 1, 2, 3, 4, 5}:
                raise RuntimeError(f"Desteklenmeyen arşiv şeması: {version}")
            schema = ""
            if version < 3:
                schema = Path(__file__).with_name("quran_schema.sql").read_text(encoding="utf-8")
                if version == 0:
                    schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8") + "\n" + schema
                if version == 1:
                    schema += "\nCREATE INDEX IF NOT EXISTS chain_steps_person ON chain_steps(person_id, chain_id);"
            if version < 4:
                schema += "\n" + Path(__file__).with_name("quran_study_schema.sql").read_text(encoding="utf-8")
            if version < 5:
                schema += "\n" + Path(__file__).with_name("quran_witness_schema.sql").read_text(encoding="utf-8")
                db.executescript(f"BEGIN IMMEDIATE;\n{schema}\nPRAGMA user_version = 5;\nCOMMIT;")

    def record(self, db, record_id):
        row = db.execute("SELECT * FROM records WHERE id = ?", (record_id,)).fetchone()
        if row is None:
            raise ArchiveError("Kayıt bulunamadı.", 404)
        return row

    def record_data(self, db, row):
        result = dict(row)
        result["details"] = json.loads(row["details"])
        result["names"] = [dict(item) for item in db.execute(
            "SELECT language, form, value, scheme FROM names WHERE record_id = ? ORDER BY rowid", (row["id"],))]
        result["effective_state"] = self.effective_state(db, row)
        if row["kind"] == "quran":
            quran = db.execute("""
                SELECT u.edition_id, u.surah, u.ayah FROM quran_notes n
                JOIN quran_units u ON u.id = n.unit_id WHERE n.record_id = ?
                """, (row["id"],)).fetchone()
            if quran:
                result["quran_origin"] = dict(quran)
        return result

    def effective_state(self, db, row):
        if row["state"] != "verified" or row["kind"] in SOURCE_KINDS | {"topic"}:
            return row["state"]
        if not db.execute("SELECT 1 FROM citation_status WHERE owner_id = ? AND is_checked LIMIT 1", (row["id"],)).fetchone():
            return "review"
        if row["kind"] == "chain" and not self.has_checked_chain(db, row["id"]):
            return "review"
        return "verified"

    def history(self, db, record_id, action, snapshot, when):
        db.execute("INSERT INTO history(record_id, action, snapshot, created_at) VALUES (?, ?, ?, ?)",
                   (record_id, action, json_text(snapshot), when))

    def validate_record(self, db, data, record_id):
        kind = KINDS.get(data.kind)
        if kind is None or data.language not in LANGUAGES:
            raise ArchiveError("Kayıt türü veya dil geçersiz.")
        if data.body and not kind.get("has_body"):
            raise ArchiveError("Bu kayıt türü metin alanı kullanmaz.")
        if data.parent_id is None:
            if kind.get("parent_required"):
                raise ArchiveError(f"{kind['parent_label']} seçin.")
        else:
            parent = self.record(db, data.parent_id)
            if parent["kind"] not in kind.get("parent", []):
                raise ArchiveError("Seçilen üst kayıt türü bu kayda bağlanamaz.")
            if record_id is not None and data.kind == "topic":
                cycle = db.execute("""
                    WITH RECURSIVE parents(id, parent_id) AS (
                        SELECT id, parent_id FROM records WHERE id = ?
                        UNION SELECT r.id, r.parent_id FROM records r JOIN parents p ON r.id = p.parent_id
                    ) SELECT 1 FROM parents WHERE id = ?
                    """, (data.parent_id, record_id)).fetchone()
                if cycle:
                    raise ArchiveError("Konu ağacında döngü oluşamaz.")

        fields = {field["key"]: field for field in kind["fields"]}
        if set(data.details) - fields.keys():
            raise ArchiveError("Bu kayıt türünde tanımlı olmayan bir alan gönderildi.")
        details = {}
        for key, field in fields.items():
            value = data.details.get(key, "")
            value = value.strip() if isinstance(value, str) else value
            if value == "":
                if field.get("required"):
                    raise ArchiveError(f"{field['label']} gerekli.")
                continue
            field_type = field.get("type")
            if field_type == "number":
                if not isinstance(value, int) or not field["min"] <= value <= field["max"]:
                    raise ArchiveError(f"{field['label']} izin verilen aralıkta bir sayı olmalı.")
            elif not isinstance(value, str) or (field_type == "select" and value not in field["options"]):
                raise ArchiveError(f"{field['label']} için geçerli bir değer girin.")
            elif field_type == "url":
                try:
                    validate_url(value)
                except ValueError as exc:
                    raise ArchiveError(str(exc)) from exc
            details[key] = value

        names = []
        for name in data.names:
            if name.language not in LANGUAGES or name.form not in NAME_FORMS:
                raise ArchiveError("Alternatif adın dilini ve biçimini kontrol edin.")
            names.append((name.language, name.form, name.value, name.scheme.strip()))
        self.check_text_identity(db, data, details, record_id)
        return details, list(dict.fromkeys(names))

    def check_text_identity(self, db, data, details, record_id):
        fields = {
            "quran": ("surah", "ayah", "numbering", "reading", "transmission", "text_version"),
            "hadith": ("number", "numbering", "text_version"),
        }.get(data.kind)
        if fields is None:
            return
        checks = " AND ".join("coalesce(json_extract(details, ?), '') = ?" for _ in fields)
        values = tuple(value for field in fields for value in (f"$.{field}", details.get(field, "")))
        duplicate = db.execute(f"""
            SELECT id FROM records WHERE kind = ? AND language = ? AND parent_id IS ? AND id <> ? AND {checks}
            LIMIT 1
            """, (data.kind, data.language, data.parent_id, record_id or 0, *values)).fetchone()
        if duplicate:
            raise ArchiveError(f"Bu metin kimliği #{duplicate['id']} numaralı kayıtla aynı. Farklı neşir veya metin sürümü varsa künyesini belirtin.", 409)

    def save_record(self, data, record_id=None, *, connection=None):
        scope = self.connect(write=True) if connection is None else nullcontext(connection)
        with scope as db:
            existing = self.record(db, record_id) if record_id is not None else None
            if existing:
                require_revision(existing, data.revision)
                if existing["kind"] != data.kind:
                    raise ArchiveError("Kayıt türü kaydedildikten sonra değiştirilemez.")
                if existing["kind"] == "quran" and db.execute(
                    "SELECT 1 FROM quran_notes WHERE record_id = ?", (record_id,)
                ).fetchone():
                    raise ArchiveError("Sürüme bağlı âyet künyesi ve metni sabittir. Araştırmayı dayanak veya ilişki olarak kaydedin.", 409)
            details, names = self.validate_record(db, data, record_id)
            fields = (data.kind, data.title, data.language, data.identifier.strip(), data.parent_id,
                      data.description.strip(), data.body, json_text(details))
            now = timestamp()
            if existing:
                old_names = [tuple(row) for row in db.execute(
                    "SELECT language, form, value, scheme FROM names WHERE record_id = ? ORDER BY rowid", (record_id,))]
                old_fields = tuple(existing[key] for key in ("kind", "title", "language", "identifier", "parent_id", "description", "body", "details"))
                if fields == old_fields and names == old_names:
                    return self.record_data(db, existing)
                db.execute("""
                    UPDATE records SET kind = ?, title = ?, language = ?, identifier = ?, parent_id = ?,
                        description = ?, body = ?, details = ?, state = 'draft', reviewer = '', review_note = '', reviewed_at = NULL,
                        revision = revision + 1, content_revision = content_revision + 1, updated_at = ? WHERE id = ?
                    """, (*fields, now, record_id))
                db.execute("DELETE FROM names WHERE record_id = ?", (record_id,))
                db.execute("DELETE FROM record_search WHERE rowid = ?", (record_id,))
            else:
                record_id = db.execute("""
                    INSERT INTO records(kind, title, language, identifier, parent_id, description, body, details, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (*fields, now, now)).lastrowid
            db.executemany("INSERT INTO names(record_id, language, form, value, scheme) VALUES (?, ?, ?, ?, ?)",
                           [(record_id, *name) for name in names])
            variants = " ".join(name[2] for name in names)
            content = " ".join((data.identifier, data.description, data.body, *(str(v) for v in details.values())))
            db.execute("INSERT INTO record_search(rowid, title, variants, content) VALUES (?, ?, ?, ?)",
                       (record_id, search_key(data.title), search_key(variants), search_key(content)))
            result = self.record_data(db, self.record(db, record_id))
            self.history(db, record_id, "record_edit" if existing else "record_create", result, now)
            return result

    def list_records(self, kinds, query, limit, offset):
        conditions = []
        args = []
        if kinds:
            if set(kinds) - KINDS.keys():
                raise ArchiveError("Kayıt türü filtresi geçersiz.")
            placeholders = ",".join("?" for _ in kinds)
            conditions.append(f"r.kind IN ({placeholders})")
            args.extend(kinds)
        if query.strip():
            match = search_expression(query)
            if not match:
                return {"items": [], "has_more": False}
            conditions.append("r.id IN (SELECT rowid FROM record_search WHERE record_search MATCH ?)")
            args.append(match)
        where = " WHERE " + " AND ".join(conditions) if conditions else ""
        with self.connect() as db:
            rows = db.execute(f"""SELECT r.id, r.kind, r.title, r.language, r.identifier, r.parent_id, r.state, r.content_revision
                              FROM records r{where} ORDER BY r.title, r.id LIMIT ? OFFSET ?""",
                              (*args, limit + 1, offset)).fetchall()
            items = [self.summary(db, row) for row in rows[:limit]]
            return {"items": items, "has_more": len(rows) > limit}

    def summary(self, db, row):
        keys = ("id", "kind", "title", "language", "identifier", "parent_id", "state", "content_revision")
        result = {key: row[key] for key in keys}
        result["effective_state"] = self.effective_state(db, row)
        return result

    def has_checked_chain(self, db, record_id):
        return db.execute("""
            SELECT count(*) >= 2 AND count(*) = sum(e.is_checked AND p.content_revision = s.person_revision)
            FROM chain_steps s JOIN citation_status e ON e.id = s.evidence_id
            JOIN records p ON p.id = s.person_id WHERE s.chain_id = ?
            """, (record_id,)).fetchone()[0]

    def review_record(self, record_id, data, *, connection=None):
        scope = self.connect(write=True) if connection is None else nullcontext(connection)
        with scope as db:
            row = self.record(db, record_id)
            require_revision(row, data.revision)
            reviewer, note = data.reviewer.strip(), data.note.strip()
            if data.state in {"verified", "disputed"} and not (reviewer and note):
                raise ArchiveError("İnceleyen kişinin adını ve değerlendirme gerekçesini yazın.")
            if data.state == "verified":
                details = json.loads(row["details"])
                kind = row["kind"]
                if kind == "source" and not (details.get("citation") or details.get("url")):
                    raise ArchiveError("Başvuru kaynağının künye veya kayıt adresi gerekli.")
                if kind == "edition" and not (details.get("url") or (details.get("publisher") and details.get("year"))):
                    raise ArchiveError("Neşrin kayıt adresini veya yayınevi ve baskı tarihini yazın.")
                if kind not in SOURCE_KINDS | {"topic"} and not db.execute(
                    "SELECT 1 FROM citation_status WHERE owner_id = ? AND is_checked LIMIT 1", (record_id,)).fetchone():
                    raise ArchiveError("Bu kayıt için güncel, kontrol edilmiş ve konumu belli bir dayanak gerekli.")
                if KINDS[kind].get("has_body") and not row["body"].strip():
                    raise ArchiveError("Kontrol edilen özgün metni kayda ekleyin.")
                if kind == "chain" and not self.has_checked_chain(db, record_id):
                    raise ArchiveError("Silsilenin kontrolü için en az iki halka ve her halka için güncel doğrulanmış dayanak gerekir.")
            now = timestamp()
            if (data.state, reviewer, note) == (row["state"], row["reviewer"], row["review_note"]):
                return self.record_data(db, row)
            db.execute("""
                UPDATE records SET state = ?, reviewer = ?, review_note = ?, reviewed_at = ?, updated_at = ?,
                    revision = revision + 1 WHERE id = ?
                """, (data.state, reviewer, note, now if reviewer else None, now, record_id))
            result = self.record_data(db, self.record(db, record_id))
            self.history(db, record_id, "record_review", result, now)
            return result

    def add_citation(self, owner_id, data, *, connection=None):
        scope = self.connect(write=True) if connection is None else nullcontext(connection)
        with scope as db:
            owner = self.record(db, owner_id)
            source = self.record(db, data.source_id)
            if source["kind"] not in SOURCE_KINDS or owner_id == data.source_id:
                raise ArchiveError("Dayanak olarak ayrı bir neşir, yazma nüsha veya başvuru kaynağı seçin.")
            if (data.owner_revision, data.source_revision) != (owner["content_revision"], source["content_revision"]):
                raise ArchiveError("Kayıt veya kaynak değişti. Güncel sürümleri açıp tekrar deneyin.", 409)
            if not (data.page.strip() or data.folio.strip() or data.locator.strip()):
                raise ArchiveError("Basılı sayfa, varak veya bağımsız bir konum numarası girin.")
            if data.reviewer.strip() and source["state"] != "verified":
                raise ArchiveError("Dayanak kontrolünü kaydetmek için önce kaynak kaydının incelemesini tamamlayın.")
            if data.reviewer.strip() and not data.note.strip():
                raise ArchiveError("Dayanak kontrolünün nasıl yapıldığını kısaca yazın.")
            now = timestamp()
            fields = (data.volume, data.page, data.folio, data.locator, data.digital_page,
                      data.url, data.quotation, data.reviewer, data.note)
            values = tuple(value if index == 6 else value.strip() for index, value in enumerate(fields))
            existing = db.execute("""
                SELECT * FROM citation_status WHERE owner_id = ? AND owner_revision = ? AND source_id = ? AND source_revision = ?
                    AND volume = ? AND page = ? AND folio = ? AND locator = ? AND digital_page = ? AND url = ?
                    AND quotation = ? AND reviewer = ? AND note = ? LIMIT 1
                """, (owner_id, data.owner_revision, data.source_id, data.source_revision, *values)).fetchone()
            if existing:
                return dict(existing)
            citation_id = db.execute("""
                INSERT INTO citations(owner_id, owner_revision, source_id, source_revision, volume, page, folio, locator,
                    digital_page, url, quotation, reviewer, note, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """, (owner_id, data.owner_revision, data.source_id, data.source_revision, *values, now)).lastrowid
            citation = dict(db.execute("SELECT * FROM citation_status WHERE id = ?", (citation_id,)).fetchone())
            self.history(db, owner_id, "citation_create", citation, now)
            return citation

    def evidence(self, db, evidence_id, owner_id):
        evidence = db.execute("SELECT * FROM citation_status WHERE id = ? AND owner_id = ?",
                              (evidence_id, owner_id)).fetchone()
        if evidence is None:
            raise ArchiveError("Dayanak bu kayda ait olmalı.")
        return evidence

    def save_relation(self, subject_id, data, relation_id=None, *, connection=None):
        scope = self.connect(write=True) if connection is None else nullcontext(connection)
        with scope as db:
            subject = self.record(db, subject_id)
            object_record = self.record(db, data.object_id)
            relation = RELATIONS.get(data.predicate)
            if not relation or subject["kind"] not in relation["subjects"] or object_record["kind"] not in relation["objects"]:
                raise ArchiveError("Bu ilişki, seçilen kayıt türlerini bağlayamaz.")
            if subject_id == data.object_id:
                raise ArchiveError("Bir kayıt kendisine bağlanamaz.")
            evidence = self.evidence(db, data.evidence_id, subject_id) if data.evidence_id else None
            if evidence and not evidence["is_current"]:
                raise ArchiveError("Güncel kayıt ve kaynak sürümüne ait dayanak seçin.")
            reviewer, note = data.reviewer.strip(), data.note.strip()
            if data.state == "verified" and not (reviewer and note and evidence and evidence["is_checked"]):
                raise ArchiveError("İlişkiyi kontrol edilmiş saymak için güncel dayanak, inceleyen kişi ve gerekçe gerekir.")
            if data.state == "disputed" and not note:
                raise ArchiveError("İhtilafın nedenini açıklayın.")
            now = timestamp()
            values = (subject_id, data.predicate, data.object_id, data.evidence_id, object_record["content_revision"],
                      data.state, reviewer, note, now)
            if relation_id is not None:
                old = db.execute("SELECT * FROM relations WHERE id = ? AND subject_id = ?", (relation_id, subject_id)).fetchone()
                if old is None:
                    raise ArchiveError("İlişki bulunamadı.", 404)
                require_revision(old, data.revision)
                db.execute("""
                    UPDATE relations SET subject_id = ?, predicate = ?, object_id = ?, evidence_id = ?, object_revision = ?,
                        state = ?, reviewer = ?, note = ?, updated_at = ?, revision = revision + 1 WHERE id = ?
                    """, (*values, relation_id))
            else:
                if db.execute("SELECT 1 FROM relations WHERE subject_id = ? AND predicate = ? AND object_id = ?",
                              (subject_id, data.predicate, data.object_id)).fetchone():
                    raise ArchiveError("Bu yönlü ilişki zaten var. Mevcut kaydı açarak düzenleyin.", 409)
                relation_id = db.execute("""
                    INSERT INTO relations(subject_id, predicate, object_id, evidence_id, object_revision, state, reviewer, note, updated_at)
                    VALUES (?,?,?,?,?,?,?,?,?)
                    """, values).lastrowid
            result = dict(db.execute("SELECT * FROM relations WHERE id = ?", (relation_id,)).fetchone())
            self.history(db, subject_id, "relation_edit" if relation_id and data.revision else "relation_create", result, now)
            return result

    def save_chain(self, record_id, data):
        with self.connect(write=True) as db:
            row = self.record(db, record_id)
            if row["kind"] != "chain":
                raise ArchiveError("Halkalar yalnız silsile veya isnat kaydına eklenebilir.")
            require_revision(row, data.revision)
            values = []
            for position, step in enumerate(data.steps, start=1):
                person = self.record(db, step.person_id)
                if person["kind"] != "person":
                    raise ArchiveError("Her halka bir âlim veya kişi kaydına bağlanmalı.")
                evidence = self.evidence(db, step.evidence_id, record_id)
                if not evidence["is_current"]:
                    raise ArchiveError("Her halka için güncel kayıt ve kaynak sürümüne ait dayanak seçin.")
                values.append((record_id, position, step.person_id, person["content_revision"],
                               step.evidence_id, step.wording.strip(), step.note.strip()))
            db.execute("DELETE FROM chain_steps WHERE chain_id = ?", (record_id,))
            db.executemany("""
                INSERT INTO chain_steps(chain_id, position, person_id, person_revision, evidence_id, wording, note)
                VALUES (?,?,?,?,?,?,?)
                """, values)
            now = timestamp()
            db.execute("""
                UPDATE records SET revision = revision + 1, state = 'draft', reviewer = '', review_note = '',
                    reviewed_at = NULL, updated_at = ? WHERE id = ?
                """, (now, record_id))
            result = self.chain_steps(db, record_id)
            self.history(db, record_id, "chain_edit", {"steps": result}, now)
            return {"steps": result, "revision": row["revision"] + 1}

    def chain_steps(self, db, record_id):
        return [dict(row) for row in db.execute("""
            SELECT s.*, p.title AS title, e.is_checked AND p.content_revision = s.person_revision AS is_checked
            FROM chain_steps s JOIN records p ON p.id = s.person_id JOIN citation_status e ON e.id = s.evidence_id
            WHERE s.chain_id = ? ORDER BY s.position
            """, (record_id,))]

    def record_relations(self, db, record_id, limit):
        rows = db.execute("""
            SELECT l.*, s.title AS subject_title, s.kind AS subject_kind, o.title AS object_title, o.kind AS object_kind,
                CASE WHEN l.state = 'verified' AND (coalesce(e.is_checked, 0) = 0 OR l.object_revision <> o.content_revision)
                THEN 'review' ELSE l.state END AS effective_state
            FROM relations l JOIN records s ON s.id = l.subject_id JOIN records o ON o.id = l.object_id
            LEFT JOIN citation_status e ON e.id = l.evidence_id
            WHERE l.subject_id = ? OR l.object_id = ? ORDER BY l.id DESC LIMIT ?
            """, (record_id, record_id, limit)).fetchall()
        return [dict(row) for row in rows]

    def record_citations(self, db, record_id):
        return [dict(row) for row in db.execute("""
            SELECT c.*, s.title AS source_title, s.kind AS source_kind FROM citation_status c
            JOIN records s ON s.id = c.source_id WHERE c.owner_id = ? ORDER BY c.id DESC
            """, (record_id,))]

    def detail(self, record_id):
        with self.connect() as db:
            row = self.record(db, record_id)
            parent = self.summary(db, self.record(db, row["parent_id"])) if row["parent_id"] else None
            children = [self.summary(db, child) for child in db.execute(
                "SELECT * FROM records WHERE parent_id = ? ORDER BY title, id LIMIT 201", (record_id,))]
            history = [dict(item) for item in db.execute("""
                SELECT id, action, created_at FROM history WHERE record_id = ? ORDER BY id DESC LIMIT 50
                """, (record_id,))]
            relations = self.record_relations(db, record_id, 201)
            return {"record": self.record_data(db, row), "parent": parent, "children": children[:200],
                    "children_more": len(children) > 200, "citations": self.record_citations(db, record_id),
                    "relations": relations[:200], "relations_more": len(relations) > 200,
                    "steps": self.chain_steps(db, record_id), "history": history}

    def history_item(self, record_id, event_id):
        with self.connect() as db:
            entry = db.execute("SELECT * FROM history WHERE record_id = ? AND id = ?", (record_id, event_id)).fetchone()
            if entry is None:
                raise ArchiveError("Geçmiş kaydı bulunamadı.", 404)
            return {**dict(entry), "snapshot": json.loads(entry["snapshot"])}

    def graph(self, record_id, limit):
        with self.connect() as db:
            row = self.record(db, record_id)
            links = []
            for link in self.record_relations(db, record_id, limit + 1):
                outgoing = link["subject_id"] == record_id
                side = "object" if outgoing else "subject"
                links.append({"id": link[f"{side}_id"], "title": link[f"{side}_title"], "kind": link[f"{side}_kind"],
                              "predicate": link["predicate"], "label": RELATIONS[link["predicate"]]["label"],
                              "direction": "out" if outgoing else "in", "state": link["effective_state"]})
            neighbors = db.execute("""
                SELECT id, title, kind, state, CASE WHEN id = ? THEN 'out' ELSE 'in' END AS direction
                FROM records WHERE parent_id = ? OR id = ? ORDER BY title, id LIMIT ?
                """, (row["parent_id"], record_id, row["parent_id"], limit + 1))
            for neighbor in neighbors:
                links.append({**dict(neighbor), "predicate": "parent", "label": "Üst kayıt"})
            for citation in db.execute("""
                SELECT s.id, s.title, s.kind, max(c.is_checked) AS is_checked,
                    CASE WHEN c.owner_id = ? THEN 'out' ELSE 'in' END AS direction
                FROM citation_status c JOIN records s ON s.id = CASE WHEN c.owner_id = ? THEN c.source_id ELSE c.owner_id END
                WHERE (c.owner_id = ? OR c.source_id = ?) AND c.is_current
                GROUP BY s.id, direction ORDER BY is_checked DESC, s.id LIMIT ?
                """, (record_id, record_id, record_id, record_id, limit + 1)):
                links.append({"id": citation["id"], "title": citation["title"], "kind": citation["kind"],
                              "predicate": "citation", "label": "Dayanak kaynağı", "direction": citation["direction"],
                              "state": "verified" if citation["is_checked"] else "draft"})
            for step in db.execute("""
                SELECT linked.id, linked.title, linked.kind, s.position,
                    CASE WHEN s.chain_id = ? THEN 'out' ELSE 'in' END AS direction,
                    e.is_checked AND s.person_revision = p.content_revision AS is_checked
                FROM chain_steps s JOIN citation_status e ON s.evidence_id = e.id JOIN records p ON p.id = s.person_id
                JOIN records linked ON linked.id = CASE WHEN s.chain_id = ? THEN s.person_id ELSE s.chain_id END
                WHERE s.chain_id = ? OR s.person_id = ? ORDER BY s.chain_id, s.position LIMIT ?
                """, (record_id, record_id, record_id, record_id, limit + 1)):
                links.append({"id": step["id"], "title": step["title"], "kind": step["kind"], "predicate": "chain_step",
                              "label": f"Silsile halkası {step['position']}", "direction": step["direction"],
                              "state": "verified" if step["is_checked"] else "draft"})
            return {"record": self.summary(db, row), "neighbors": links[:limit], "truncated": len(links) > limit}

    def overview(self):
        with self.connect() as db:
            counts = {kind: 0 for kind in KINDS}
            for row in db.execute("SELECT kind, count(*) AS amount FROM records GROUP BY kind"):
                counts[row["kind"]] = row["amount"]
            recent = [self.summary(db, row) for row in db.execute("SELECT * FROM records ORDER BY updated_at DESC, id DESC LIMIT 6")]
            return {"counts": counts, "recent": recent,
                    "relation_count": db.execute("SELECT count(*) FROM relations").fetchone()[0],
                    "citation_count": db.execute("SELECT count(*) FROM citations").fetchone()[0]}

    def export(self):
        with self.connect() as db:
            archive = {"format": "ilim-archive", "version": 1, "exported_at": timestamp()}
            for table in ("records", "names", "citations", "relations", "chain_steps", "history"):
                items = [dict(row) for row in db.execute(f"SELECT * FROM {table} ORDER BY rowid")]
                for item in items:
                    for key in {"details", "snapshot"} & item.keys():
                        item[key] = json.loads(item[key])
                archive[table] = items
            return archive

    def backup(self, destination):
        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        try:
            destination.touch(exist_ok=False)
        except FileExistsError as exc:
            raise ArchiveError("Yedek hedefi zaten var.", 409) from exc
        try:
            with self.connection() as db, closing(sqlite3.connect(destination)) as copy:
                db.backup(copy)
                if copy.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                    raise RuntimeError("Yedek doğrulanamadı.")
        except Exception:
            destination.unlink(missing_ok=True)
            raise
