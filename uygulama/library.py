"""Read and file research notes without treating transcribed metadata as authority records."""
from hashlib import sha256
import json
import re
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, field_validator

from .archive import ArchiveError, json_text, search_key, timestamp
from .islamarsivi import NOTE_SHA256, SOURCE_ID, source_record
from .model import (
    DISCIPLINES, CitationInput, Input, Notes, Positive, RecordInput, RelationInput, RequiredText,
    ReviewInput, Short, Text, validate_url,
)
from .quran import QuranCatalog

MCP_SOURCE = "IslamArsiviMCP"


def mcp_source(archive, db):
    row = db.execute("SELECT * FROM records WHERE kind='source' AND identifier=?", (MCP_SOURCE,)).fetchone()
    if row:
        return archive.record_data(db, row)
    return archive.save_record(RecordInput(
        kind="source", identifier=MCP_SOURCE, title="İslam Arşivi · MCP", language="tr",
        details={"source_type":"Katalog", "institution":"İslam Arşivi",
                 "citation":"İslam Arşivi, Yapay Zekâ ile Kaynaklı Araştırma",
                 "url":"https://islamarsivi.com/yapay-zeka/", "access":"Katalog",
                 "rights":"https://islamarsivi.com/telif/"},
        description="Dijital erişim kanalı. Eser ve baskı bilgileri pasajın kendi dayanaklarında incelenir.",
    ), connection=db)


class Document(Input):
    markdown: Text


class LibraryNote(Input):
    title: RequiredText
    book: RequiredText
    author: Short = ""
    printing: Short = ""
    volume: Short = ""
    page: Short = ""
    library_page: Short = ""
    pdf_page: Short = ""
    locator: Short = ""
    book_url: Short = ""
    page_url: Short = ""
    quotation: Notes = ""
    comment: Notes = ""
    discipline: Short = DISCIPLINES[0]
    topic: Short = ""
    language: Short = ""
    verse: Short = ""
    edition_id: Positive | None = None
    markdown: Text = ""
    index: int = Field(default=0, ge=0)
    filename: Short = ""
    channel: Literal["manual", "web", "defter"] = "manual"
    catalog_title: Short = ""

    @field_validator("book_url", "page_url")
    @classmethod
    def check_url(cls, value):
        return validate_url(value.strip())


def parse_document(markdown):
    """Split only Markdown quote markers. Keep the full input intact for provenance."""
    title = ""
    quotes, block = [], []
    for line in [*markdown.removeprefix("\ufeff").splitlines(), ""]:
        if line.startswith("# "):
            title = line[2:].strip()
        if line.startswith(">"):
            block.append(line[1:].removeprefix(" "))
            continue
        if not block:
            continue
        attribution = ""
        if block[-1].startswith("— "):
            attribution = block.pop()[2:]
            if block and block[-1] == "":
                block.pop()
        text = "\n".join(block)
        block = []
        if not text.strip():
            continue
        fields = {"title": title, "quotation": text, "attribution": attribution}
        # Only fill fields recognized in the inline citation. Never infer an edition from a title.
        match = re.fullmatch(r"(.+?), (.+?) \((.+)\)(?:, c\. ([^,]+))?, s\. ([^,]+?)\.?", attribution)
        if match:
            fields.update(zip(("author", "book", "printing", "volume", "page"), match.groups("")))
        quotes.append(fields)
    if not quotes:
        raise ArchiveError("Markdown alıntısı bulunamadı. Defter’den atıflı Markdown alın veya elle not ekleyin.")
    return quotes


def fingerprint(text):
    return sha256(text.encode("utf-8")).hexdigest()


def save_note(archive, data, *, research=None):
    if not data.quotation.strip() and not data.comment.strip():
        raise ArchiveError("Alıntı veya araştırma notu girin.")
    if data.discipline not in DISCIPLINES:
        raise ArchiveError("Geçerli bir ilim dalı seçin.")
    if data.book_url:
        url = urlsplit(data.book_url)
        if url.scheme != "https" or url.netloc != "islamarsivi.com" or "\\" in data.book_url:
            raise ArchiveError("Katalog için https://islamarsivi.com bağlantısını kullanın.")
    if data.channel == "web" and not data.book_url:
        raise ArchiveError("Okuma masasından gelen notta kitap bağlantısı bulunmalı.")
    if not any(x.strip() for x in (data.page, data.locator, data.book_url, data.page_url, data.library_page, data.pdf_page)):
        raise ArchiveError("Kaynağa dönebilmek için sayfa, bölüm, numara veya bağlantı girin.")
    attribution, digest = "", ""
    if data.markdown:
        quotes = parse_document(data.markdown)
        if data.index >= len(quotes) or quotes[data.index]["quotation"] != data.quotation:
            raise ArchiveError("Alıntı özgün metinle uyuşmuyor. Önizlemeyi yenileyin.")
        attribution = quotes[data.index]["attribution"]
        if len(attribution) > 8000:
            raise ArchiveError("Atıf 8.000 karakterden uzun.")
        digest = fingerprint(data.markdown)
    verse = data.verse.strip()
    if verse and not re.fullmatch(r"[1-9][0-9]{0,2}:[1-9][0-9]{0,2}", verse):
        raise ArchiveError("Âyet adresini sûre:âyet biçiminde girin.")
    details = data.model_dump(include={"book", "author", "printing", "page", "volume", "locator",
                                       "discipline", "topic", "book_url", "page_url", "library_page", "pdf_page"})
    # Line endings can change on paste. Normalize only the duplicate key, never the stored document.
    content_id = fingerprint(data.markdown.removeprefix("\ufeff").replace("\r\n", "\n")) if digest else ""
    identity_fields = data.model_dump(exclude={"filename"})
    for field in ("library_page", "pdf_page"):
        if not identity_fields[field]:
            del identity_fields[field]
    identity = json_text([content_id, data.index]) if digest else json_text(identity_fields)
    if research:
        identity = json_text([identity, research["tool"], research["result_sha256"]])
    identifier = "islamarsivi-not-" + fingerprint(identity)
    with archive.connect(write=True) as db:
        if content_id == NOTE_SHA256:
            previous = db.execute("SELECT id FROM records WHERE kind='passage' AND identifier=?",
                                  ("islamarsivi-106-ibn-kesir-fatiha-1-7",)).fetchone()
            if previous:
                return {"id": previous["id"], "duplicate": True}
        existing = db.execute("SELECT id FROM records WHERE kind='passage' AND identifier=?", (identifier,)).fetchone()
        if existing:
            return {"id": existing["id"], "duplicate": True}
        origin = mcp_source(archive, db) if research else source_record(archive, db)
        record = archive.save_record(RecordInput(
            kind="passage", identifier=identifier, title=data.title, body=data.quotation,
            description=data.comment, language=data.language, details=details,
        ), connection=db)
        rid = record["id"]
        archive.history(db, rid, "library_import", {
            **data.model_dump(), "origin": origin["identifier"], "sha256": digest, "attribution": attribution,
            "channel": "mcp" if research else "defter" if digest else data.channel,
            "research": research,
        }, timestamp())

        def cite(source, url, note):
            return archive.add_citation(rid, CitationInput(
                owner_revision=record["content_revision"], source_id=source["id"],
                source_revision=source["content_revision"], volume=data.volume, page=data.page,
                digital_page=data.pdf_page if source["id"] == origin["id"] else "",
                locator=data.locator.strip() or data.book, url=url,
                quotation=data.quotation, note=note,
            ), connection=db)

        citation_note = attribution or data.catalog_title or data.book
        if research:
            citation_note = f'İslam Arşivi MCP · {research["tool"]} · {research["retrieved_at"]}\n{data.book}'
        evidence = cite(origin, data.book_url or data.page_url, citation_note)
        if data.edition_id:
            edition = archive.record(db, data.edition_id)
            if edition["kind"] != "edition":
                raise ArchiveError("Seçilen kayıt neşir türünde olmalı.")
            evidence = cite(edition, data.page_url, "Araştırmacının seçtiği neşir. Karşılaştırma bekliyor.")
        if verse:
            target = QuranCatalog(archive).attach(*map(int, verse.split(":")), connection=db)
            archive.save_relation(rid, RelationInput(
                predicate="cross_reference", object_id=target["id"], evidence_id=evidence["id"],
                note="Notla birlikte seçilen âyet. Bağlantı inceleme bekliyor.",
            ), connection=db)
        archive.review_record(rid, ReviewInput(state="review", revision=record["revision"]), connection=db)
        return {"id": rid, "duplicate": False}


def notes(archive, query="", state="", discipline="", offset=0, limit=25):
    terms = search_key(query).split()
    rows, total, pending, matches = [], 0, 0, 0
    with archive.connect() as db:
        catalogs = {r["id"]: r["title"] for r in db.execute(
            "SELECT id,title FROM records WHERE identifier IN (?,?) AND kind='source'", (SOURCE_ID, MCP_SOURCE))}
        if not catalogs:
            return {"items": [], "matches": 0, "total": 0, "pending": 0}
        # A digital origin and a print witness may both cite the same passage.
        for row in db.execute("""
            SELECT r.* FROM records r WHERE r.kind='passage' AND EXISTS (
                SELECT 1 FROM citations c JOIN records s ON s.id=c.source_id
                WHERE c.owner_id=r.id AND s.kind='source' AND s.identifier IN (?,?)
            ) ORDER BY r.updated_at DESC, r.id DESC
        """, (SOURCE_ID, MCP_SOURCE)):
            status = archive.effective_state(db, row)
            pending += status != "verified"
            total += 1
            if state and (status == "verified" if state == "pending" else status != state):
                continue
            if not terms and not discipline and not offset <= matches < offset + limit:
                matches += 1
                continue
            fields = json.loads(row["details"])
            citations = archive.record_citations(db, row["id"])
            origin = next(c for c in citations if c["source_id"] in catalogs)
            edition = next((c for c in citations if c["source_kind"] == "edition" and c["is_current"]), None)
            # Existing entries may already have structured edition, work and author links.
            if edition:
                source = archive.record(db, edition["source_id"])
                work = archive.record(db, source["parent_id"])
                publication = json.loads(source["details"])
                authors = db.execute("""
                    SELECT r.title FROM relations l JOIN records r ON r.id=l.object_id
                    WHERE l.subject_id=? AND l.predicate='authorship' AND l.state!='disputed'
                """, (work["id"],))
                fields.setdefault("author", " · ".join(a["title"] for a in authors))
                fields.setdefault("book", work["title"])
                fields.setdefault("discipline", json.loads(work["details"]).get("genre", ""))
                fields.setdefault("printing", " · ".join(publication[k] for k in
                                  ("publisher", "printing", "year") if publication.get(k)))
                fields.setdefault("page_url", edition["url"])
                fields["edition_id"] = edition["source_id"]
            for key in ("volume", "page", "locator"):
                fields.setdefault(key, (edition or origin)[key])
            if origin["url"] and urlsplit(origin["url"]).hostname == "islamarsivi.com":
                fields.setdefault("book_url", origin["url"])
            fields.setdefault("discipline", DISCIPLINES[0])
            if discipline and fields["discipline"] != discipline:
                continue
            verses = [dict(v) for v in db.execute("""
                SELECT q.id, q.title FROM relations l JOIN records q ON q.id=l.object_id
                WHERE l.subject_id=? AND l.predicate='cross_reference' AND q.kind='quran'
            """, (row["id"],))]
            item = {"id": row["id"], "title": row["title"], "quotation": row["body"],
                    "comment": row["description"], "state": status, "verses": verses, **fields,
                    "origin_id": origin["source_id"], "origin_title": catalogs[origin["source_id"]],
                    "current": bool(origin["is_current"])}
            if terms:
                haystack = search_key(" ".join(str(value) for value in item.values()))
                if not all(t in haystack for t in terms):
                    continue
            if offset <= matches < offset + limit:
                rows.append(item)
            matches += 1
    return {"items": rows, "matches": matches, "total": total, "pending": pending}
