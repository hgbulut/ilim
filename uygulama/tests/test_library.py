import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from uygulama import library_desktop as reader
from uygulama.archive import Archive, ArchiveError
from uygulama.islamarsivi import BOOK_URL, NOTE, NOTE_SHA256, PAGE_URL, SOURCE_ID, import_fatiha_note
from uygulama.library import LibraryNote, fingerprint, notes, parse_document, save_note
from uygulama.model import ReviewInput
from uygulama.quran import QuranCatalog


TEST_MARKDOWN = "# Test\n\n> Deneme metni النساء\n> — İbn Kesîr, Test (2. baskı), c. 1, s. 140.\n"
DOCUMENT = NOTE.read_bytes() if NOTE.exists() else TEST_MARKDOWN.encode()
DIGEST = NOTE_SHA256 if NOTE.exists() else fingerprint(TEST_MARKDOWN)


def example():
    raw = DOCUMENT.decode("utf-8")
    fields = parse_document(raw)[0]
    fields.pop("attribution")
    return LibraryNote(**fields, markdown=raw, filename=NOTE.name, discipline="Tefsir")


class LibraryTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)
        self.archive = Archive(self.path / "library.db")
        self.archive.initialize()

    def test_real_markdown_roundtrip_and_review(self):
        data = example()
        self.assertEqual(fingerprint(data.markdown), DIGEST)
        self.assertEqual((data.author, data.volume, data.page), ("İbn Kesîr", "1", "140"))
        self.assertIn("2. baskı", data.printing)
        result = save_note(self.archive, data)
        self.assertFalse(result["duplicate"])
        self.assertTrue(save_note(self.archive, data)["duplicate"])
        pasted = data.model_copy(update={"markdown": data.markdown.replace("\n", "\r\n")})
        self.assertTrue(save_note(self.archive, pasted)["duplicate"])
        detail = self.archive.detail(result["id"])
        record = detail["record"]
        self.assertEqual(record["effective_state"], "review")
        self.assertEqual(record["body"], data.quotation)
        self.assertEqual(detail["citations"][0]["quotation"], data.quotation)
        self.assertEqual(detail["citations"][0]["source_title"], SOURCE_ID)
        self.assertFalse(detail["citations"][0]["is_checked"])
        self.assertEqual(notes(self.archive, "İbn Kesir النساء", "pending", "Tefsir")["matches"], 1)
        self.assertEqual(notes(self.archive, discipline="Hadis")["matches"], 0)
        snapshot, = [e["snapshot"] for e in self.archive.export()["history"] if e["action"] == "library_import"]
        self.assertEqual(snapshot["markdown"].encode(), DOCUMENT)
        with self.assertRaises(ArchiveError):
            self.archive.review_record(record["id"], ReviewInput(
                state="verified", reviewer="A", note="Kontrol", revision=record["revision"]))

    def test_malformed_and_changed_quote(self):
        with self.assertRaises(ArchiveError):
            parse_document("Sadece metin")
        data = example()
        data.quotation += "!"
        with self.assertRaises(ArchiveError):
            save_note(self.archive, data)
        data = LibraryNote(title="A", book="B", comment="yorum")
        with self.assertRaises(ArchiveError):
            save_note(self.archive, data)
        data.page = "120"
        data.edition_id = 1
        with self.assertRaises(ArchiveError):
            save_note(self.archive, data)
        self.assertFalse(self.archive.export()["records"])

    def test_web_citation_and_personal_note_are_separate(self):
        citation = example()
        title = f"{citation.book} — {citation.author} | İslam Arşivi"
        data = LibraryNote(title="Not", channel="web", catalog_title=title, book_url=BOOK_URL,
                           book=citation.book, author=citation.author, topic="Fâtiha", discipline="Tefsir",
                           quotation=citation.quotation, comment="Karşılaştırma bekliyor", page_url=PAGE_URL,
                           page=citation.page, volume=citation.volume)
        result = save_note(self.archive, data)
        row, = notes(self.archive, query="Fatiha", state="pending")["items"]
        self.assertEqual(row["book_url"], BOOK_URL)
        self.assertEqual(row["page_url"], PAGE_URL)
        self.assertEqual(row["comment"], data.comment)
        detail = self.archive.detail(result["id"])
        self.assertEqual(detail["citations"][0]["note"], title)
        self.assertEqual(detail["citations"][0]["quotation"], citation.quotation)
        self.assertNotIn("printing", row)
        self.assertEqual(detail["record"]["state"], "review")
        data.book_url = "https://example.com/kitap"
        with self.assertRaises(ArchiveError):
            save_note(self.archive, data)

    def test_multiple_quotes_keep_whitespace_and_text(self):
        markdown = "# D\r\n\r\n>   نَصّ  \r\n> تابع\r\n\r\n> İkinci\r\n"
        first, second = parse_document(markdown)
        self.assertEqual(first["quotation"], "  نَصّ  \nتابع")
        for i, quote in enumerate((first, second)):
            save_note(self.archive, LibraryNote(title="A", book="B", locator="bâb 1",
                      markdown=markdown, quotation=quote["quotation"], index=i))
        self.assertEqual(notes(self.archive)["pending"], 2)
        self.assertEqual(notes(self.archive, limit=1, offset=1)["items"][0]["quotation"], first["quotation"])

    @unittest.skipUnless(NOTE.exists(), "Yerel not gerekli")
    def test_real_legacy_record_and_verse(self):
        QuranCatalog(self.archive).load()
        ids = import_fatiha_note(self.archive)
        original = save_note(self.archive, example())
        self.assertEqual(original, {"id": ids["passage"], "duplicate": True})
        row, = notes(self.archive, state="verified")["items"]
        self.assertEqual(row["page_url"], PAGE_URL)
        self.assertEqual(row["verses"][0]["id"], ids["verse"])
        data = LibraryNote(title="Not", book=row["book"], page="140", comment="İncelenecek",
                           verse="1:7", edition_id=ids["edition"])
        item = save_note(self.archive, data)
        detail = self.archive.detail(item["id"])
        self.assertEqual(len(detail["citations"]), 2)
        self.assertEqual(detail["relations"][0]["object_id"], ids["verse"])
        self.assertEqual(detail["relations"][0]["state"], "draft")
        data.verse = "1:8"
        with self.assertRaises(ArchiveError):
            save_note(self.archive, data)
        self.assertEqual(notes(self.archive)["total"], 2)

    def test_inbox_scope_and_guard(self):
        folder = self.path / "user/current/Desktop"
        folder.mkdir(parents=True)
        (folder / "note.md").write_bytes(DOCUMENT)
        (folder / "other.txt").write_text("x")
        (folder.parent / "elsewhere.md").write_text("x")
        (folder / "broken.md").write_bytes(b"\xff")
        with patch.object(reader, "ROOT", self.path), patch.object(reader, "configured", return_value=True):
            doc, = reader.inbox()
            self.assertEqual(doc["key"], DIGEST)
        with patch.object(reader, "configured", return_value=False), patch.object(reader.subprocess, "Popen") as run:
            with self.assertRaises(ArchiveError):
                reader.launch()
            run.assert_not_called()
