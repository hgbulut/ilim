from hashlib import sha256
from pathlib import Path

from .model import CitationInput, NameInput, RecordInput, RelationInput, ReviewInput
from .quran import QuranCatalog

from .paths import PROJECT
PACKAGE = PROJECT / "arsiv" / "kaynaklar" / "islamarsivikutuphanesi-1.0.6"
NOTE = PROJECT / "on-arastirma" / "ibn-kesir-fatiha-1-7-sandboxie.md"
NOTE_SHA256 = "3f681ad54290994b0b0a191d78af32a160f3ce2abdd179ae46f3861af974af45"
SOURCE_ID = "IslamArsiviKutuphanesi"
EDITION_URL = "https://archive.org/download/FP43005/tqa1p.pdf"
PAGE_URL = "https://archive.org/download/FP43005/tqa1.pdf#page=140"
BOOK_URL = "https://islamarsivi.com/kutuphane/kitap/kitap-8473/"
REVIEWER = "Codex"


def source_record(archive, db):
    existing = db.execute("SELECT * FROM records WHERE kind = 'source' AND identifier = ?", (SOURCE_ID,)).fetchone()
    if existing:
        return archive.record_data(db, existing)
    return archive.save_record(RecordInput(
        kind="source", identifier=SOURCE_ID, title=SOURCE_ID, language="tr",
        details={
            "source_type": "Dijital veri seti", "institution": "İslam Arşivi",
            "citation": "İslam Arşivi Kütüphanesi · Windows x64 · 1.0.6",
            "version": "1.0.6", "url": "https://islamarsivi.com/masaustu-kutuphane/",
            "access": "Yerel kopya", "rights": "https://islamarsivi.com/telif/",
        }, description="İslam Arşivi Kütüphanesi masaüstü paketi ve katalog kaynağı. "
                       "Paket envanteri Kaynak incelemeleri bölümünde bulunur.",
    ), connection=db)


def import_fatiha_note(archive):
    raw = NOTE.read_bytes()
    if sha256(raw).hexdigest() != NOTE_SHA256:
        raise ValueError("İslam Arşivi Markdown çıktısı kayıtlı dosya özetiyle uyuşmuyor.")
    lines = raw.decode("utf-8").splitlines()
    quote = next(line[2:] for line in lines if line.startswith("> "))

    with archive.connect(write=True) as db:
        def record(kind, identifier, title, **fields):
            existing = db.execute(
                "SELECT * FROM records WHERE kind = ? AND identifier = ?", (kind, identifier)
            ).fetchone()
            if existing:
                return archive.record_data(db, existing)
            return archive.save_record(
                RecordInput(kind=kind, identifier=identifier, title=title, **fields), connection=db
            )

        def cite(owner, source, **fields):
            return archive.add_citation(owner["id"], CitationInput(
                source_id=source["id"], owner_revision=owner["content_revision"],
                source_revision=source["content_revision"], **fields,
            ), connection=db)

        def relate(subject, predicate, target, **fields):
            if not db.execute("""
                SELECT 1 FROM relations WHERE subject_id = ? AND predicate = ? AND object_id = ?
                """, (subject["id"], predicate, target["id"])).fetchone():
                archive.save_relation(subject["id"], RelationInput(
                    predicate=predicate, object_id=target["id"], **fields,
                ), connection=db)

        def verify(item, note):
            if item["state"] == "draft":
                return archive.review_record(item["id"], ReviewInput(
                    state="verified", revision=item["revision"], reviewer=REVIEWER, note=note,
                ), connection=db)
            return item

        origin = source_record(archive, db)
        author = record("person", "ibn-kesir", "İbn Kesîr", details={"death": "774 (hicrî)"},
                        names=[NameInput(value="ابن كثير", language="ar", form="original")])
        editor = record("person", "sami-b-muhammed-es-selame", "Sâmî b. Muhammed es-Selâme",
                        names=[NameInput(value="سامي بن محمد السلامة", language="ar", form="original")])
        work = record("work", "ibn-kesir-tefsir", "Tefsîrü’l-Kur’âni’l-azîm", language="ar",
                      details={"genre": "Tefsir"},
                      names=[NameInput(value="تفسير القرآن العظيم", language="ar", form="original")])
        edition = record("edition", "ibn-kesir-tefsir-taybe-1999", "Tefsîrü’l-Kur’âni’l-azîm · Dâru Taybe",
                         parent_id=work["id"], language="ar", details={
                             "publisher": "Dâru Taybe", "place": "Riyad", "year": "1420 / 1999",
                             "printing": "2. baskı", "volume_count": 8, "url": EDITION_URL + "#page=2",
                         }, description="Sâmî b. Muhammed es-Selâme tahkiki.")
        edition = verify(edition, "Birinci cildin iç kapak ve baskı sayfası dijital matbu nüshadan görüldü.")
        passage = record("passage", "islamarsivi-106-ibn-kesir-fatiha-1-7", "İbn Kesîr · Fâtiha 1:7 tefsir notu",
                         language="ar", body=quote, details={"passage_type": "Telif metni"},
                         description=f"Alıntı {SOURCE_ID} 1.0.6 Araştırma Defteri’nin Markdown çıktısından aynen alındı. "
                                     f"Özgün dosya {NOTE.name}. SHA-256 {NOTE_SHA256}.")
        if passage["body"] != quote:
            raise ValueError("Mevcut pasaj özgün alıntıdan farklı. Kullanıcı düzenlemesi korunuyor.")
        match = cite(passage, edition, volume="1", page="140", digital_page="140",
                     locator="Fâtiha 1:7 tefsiri", url=PAGE_URL, quotation=quote, reviewer=REVIEWER,
                     note="Dijital matbu görüntüde ilgili pasaj ve basılı sayfa görüldü. "
                          "Alıntı, uygulamanın dışa aktardığı dipnot gösterimiyle aynen kaydedildi.")
        cite(passage, origin, locator="Araştırma Defteri · " + NOTE.name, url=BOOK_URL,
             note="Bu kayıt dijital aktarımın kökenini gösterir.")
        verse = QuranCatalog(archive).attach(1, 7, connection=db)
        verify(passage, "Alıntı özgün Markdown çıktısıyla, neşir ve konum matbu nüshanın görüntüsüyle karşılaştırıldı.")
        relate(passage, "cross_reference", verse, evidence_id=match["id"], state="verified", reviewer=REVIEWER,
               note="İbn Kesîr’in Fâtiha 1:7 açıklaması c. 1, s. 140’ta yer alır.")
        relate(work, "authorship", author)
        relate(edition, "editor", editor)
        return {"passage": passage["id"], "verse": verse["id"], "edition": edition["id"], "source": origin["id"]}
