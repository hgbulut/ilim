import itertools
import json
import tempfile
import unittest
from pathlib import Path

from uygulama.archive import Archive, ArchiveError
from uygulama.islamarsivi import PACKAGE, NOTE, PAGE_URL, import_fatiha_note
from uygulama.islamarsivi_package import collection_reviews, inventory, register_catalog
from uygulama.model import RecordInput, ReviewInput
from uygulama.quran import BUNDLE, QuranCatalog, read_bundle
from uygulama.quran_study import SOURCES, LexiconEntry, QuranStudy, StudyNote


class QuranTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.archive = Archive(Path(temporary.name) / "archive.sqlite3")
        cls.archive.initialize()
        cls.quran = QuranCatalog(cls.archive)
        cls.quran.load()
        cls.quran.load()
        cls.study = QuranStudy(cls.quran)
        cls.study.load()
        cls.study.load()

    @unittest.skipUnless((SOURCES / "qul-tr-wbw-pilot.json").exists(), "Yalnız yerel kaynak paketiyle")
    def test_study_sources_and_word_alignment(self):
        sources = {source["id"]: source for source in self.study.overview()}
        self.assertEqual([source["audit"]["ayat"] for source in sources.values() if source["kind"] == "meal"],
                         [6236, 6236, 6236])
        self.assertEqual(sources["qul-tr-99-pilot"]["audit"]["skipped_verses"], ["112:3"])
        self.assertEqual(self.study.reading(112, 3)["glosses"], [])
        reading = self.study.reading(1, 2)
        self.assertEqual(len(reading["meals"]), 3)
        self.assertEqual(reading["glosses"][0]["position"], 1)
        self.assertEqual(reading["glosses"][0]["text"], "hamdolsun")
        self.assertIn("حمد", [row["root"] for row in reading["morphology"] if row["position"] == 1])
        self.assertTrue(self.study.lookup("hamd", 0, 1)["entries"])
        self.assertTrue(self.study.lookup("ٱلْحَمْدُ", 0, 1)["occurrences"])

    @unittest.skipUnless(NOTE.exists(), "Yalnız yerel kaynak paketiyle")
    def test_import_fatiha_note_preserves_citation_and_verse_link(self):
        imported = import_fatiha_note(self.archive)
        self.assertEqual(import_fatiha_note(self.archive), imported)
        passage = self.archive.detail(imported["passage"])
        line = next(line[2:] for line in NOTE.read_text(encoding="utf-8").splitlines() if line.startswith("> "))
        self.assertEqual(passage["record"]["body"], line)
        citation, = [item for item in passage["citations"] if item["url"] == PAGE_URL]
        self.assertEqual((citation["quotation"], citation["volume"], citation["page"], citation["digital_page"]),
                         (line, "1", "140", "140"))
        self.assertEqual(self.archive.detail(citation["source_id"])["record"]["details"]["printing"], "2. baskı")
        self.assertEqual(self.study.studies(1, 7)["passages"][0]["id"], imported["passage"])

    @unittest.skipUnless((PACKAGE / "manifest.json").exists(), "Yalnız yerel kaynak paketiyle")
    def test_desktop_meal_copies_have_independent_reviews(self):
        package = inventory()
        meal = next(item for item in package["meals"] if item["id"] == "english_saheeh")
        self.assertEqual(meal["status"], "different")
        register_catalog(self.archive)
        with self.archive.connect() as db:
            reviews = collection_reviews(db)
        original = reviews["paket-" + meal["id"]]
        published = reviews["yayin-" + meal["id"] + "-" + meal["publisher_sha256"][:16]]
        self.assertNotEqual(original["id"], published["id"])
        detail = self.archive.detail(original["id"])
        self.archive.review_record(original["id"], ReviewInput(
            state="review", revision=detail["record"]["revision"],
        ))
        self.assertEqual(register_catalog(self.archive), 0)
        with self.archive.connect() as db:
            reviews = collection_reviews(db)
        self.assertEqual(reviews["paket-" + meal["id"]]["state"], "review")
        self.assertEqual(reviews["yayin-" + meal["id"] + "-" + meal["publisher_sha256"][:16]]["state"], "draft")

    @unittest.skipUnless((SOURCES / "ibn-asur-gonderme-adaylari.json.gz").exists(), "Yalnız yerel kaynak paketiyle")
    def test_study_evidence_and_candidate_provenance(self):
        data = self.study.studies(1, 7)
        references = {(row["target_surah"], row["target_ayah"]) for row in data["notes"]
                      if row["state"] == "source_checked"}
        self.assertTrue({(4, 69), (4, 70)}.issubset(references))
        self.assertTrue(data["candidates"])
        self.assertTrue(all(row["dataset_line"] and row["origin"] and row["occurrences"] for row in data["candidates"]))
        self.assertTrue(all("explanation" not in row and "category" not in row for row in data["candidates"]))
        draft = StudyNote(title="Çalışma denemesi", note="Geçici veritabanı", target="112:1",
                          relation_kind="topic", source="Kaynak künyesi", locator="Birinci sayfa")
        record = self.study.save(114, 6, draft)
        related = next(row for row in self.study.studies(112, 1)["notes"] if row["id"] == record["id"])
        self.assertEqual(related["state"], "draft")
        self.assertEqual((related["surah"], related["ayah"]), (114, 6))
        with self.assertRaises(ArchiveError):
            self.study.save(112, 1, draft)

    def test_add_sourced_dictionary_entry(self):
        data = LexiconEntry(word="كَلِمَة", turkish="Çalışma karşılığı", root="كلم",
                            source="Künye", locator="Madde", url="https://example.org/lexicon")
        self.study.save_lexicon(data)
        result = self.study.lookup("çalışma karşılığı", 0, 5)
        self.assertEqual(result["entries"][0]["word"], "كَلِمَة")
        self.assertEqual(result["entries"][0]["locator"], "Madde")

    @unittest.skipUnless((SOURCES / "fatiha-meal.json").exists(), "Yalnız yerel kaynak paketiyle")
    def test_fatiha_witnesses_follow_word_positions_and_grouped_meal_units(self):
        coverage = self.study.coverage(1)
        self.assertEqual([row["ayah"] for row in coverage], list(range(1, 8)))
        self.assertEqual(sum(row["words"] for row in coverage), 29)
        for row in coverage:
            ayah = row["ayah"]
            reading = self.study.reading(1, ayah)
            positions = set(range(1, row["words"] + 1))
            self.assertEqual({item["position"] for item in reading["dictionary_articles"]}, positions)
            self.assertEqual({item["position"] for item in reading["glosses"]}, positions)
            self.assertEqual((row["linked"], row["glossed"], row["has_meal_witness"]), (len(positions), len(positions), 1))
            witness, = reading["meal_witnesses"]
            expected = [2, 3, 4] if ayah in (2, 3, 4) else [6, 7] if ayah in (6, 7) else [ayah]
            self.assertEqual(witness["edition_unit"], [f"1:{i}" for i in expected])
            self.assertEqual(reading["gloss_witnesses"][0]["verse"], f"1:{ayah}")
        hamd = self.study.lookup("hamd", 0, 5)["articles"]
        self.assertTrue(any(item["headword"] == "حمد" and "1:2:1" in item["locations"] for item in hamd))
        file = json.loads(self.study.evidence_file(hamd[0]["bundle"]))
        self.assertIn("sources", file)
        self.assertFalse(self.study.reading(2, 1)["meal_witnesses"])
        self.assertFalse(self.study.reading(2, 1)["dictionary_articles"])

    def test_complete_bundle_and_surah_openings(self):
        manifest, _, surahs, ayat, openings, parts = read_bundle(BUNDLE)
        self.assertEqual((len(surahs), len(ayat), len(openings)), (114, 6236, 112))
        self.assertEqual(self.quran.catalog()['audit']['xml_txt_matches'], 6236)
        self.assertEqual(self.quran.catalog()['manifest'], manifest)
        self.assertEqual(len(self.quran.parts()), len(parts))
        self.assertEqual(self.quran.source_file("text")[1], (BUNDLE / "quran-uthmani.xml").read_bytes())
        self.assertIsNone(self.quran.chapter(1)["opening"])
        self.assertIsNone(self.quran.chapter(9)["opening"])
        self.assertEqual(self.quran.chapter(2)["opening"]["text"], openings[2])
        self.assertIsNone(self.quran.detail(2, 0)["ayah"])
        self.assertIn("بِسْمِ", self.quran.detail(27, 30)["text"])

    def test_every_stored_character_and_word_reconstructs_its_input(self):
        _, _, _, ayat, openings, _ = read_bundle(BUNDLE)
        expected = {(sura, ayah): text for sura, ayah, text in ayat}
        expected.update({(sura, 0): text for sura, text in openings.items()})
        with self.archive.connect() as db:
            units = {row["id"]: row for row in db.execute("SELECT * FROM quran_units")}
            self.assertEqual({(row["surah"], row["ayah"]): row["text"] for row in units.values()}, expected)
            sequence = db.execute("SELECT unit_id, offset, codepoint FROM quran_characters ORDER BY unit_id, offset")
            checked_units = 0
            for unit_id, source in itertools.groupby(sequence, key=lambda item: item["unit_id"]):
                characters = list(source)
                text = units[unit_id]["text"]
                if ([item["offset"] for item in characters] != list(range(len(text))) or
                    "".join(chr(item["codepoint"]) for item in characters) != text):
                    self.fail(f"Karakter katmanı kaynaktan ayrıştı: {unit_id}")
                checked_units += 1
            self.assertEqual(checked_units, len(units))
            for word in db.execute("SELECT * FROM quran_words"):
                if units[word["unit_id"]]["text"][word["start_offset"]:word["end_offset"]] != word["text"]:
                    self.fail(f"Kelime konumu kaynaktan ayrıştı: {word['unit_id']}/{word['position']}")
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_search_and_export_can_reproduce_a_verse(self):
        unit = self.quran.detail(2, 255)
        self.assertEqual(self.quran.find("٢:٢٥٥", True, 5, 0)["items"][0]["text"], unit["text"])
        exact = self.quran.find(unit["text"], True, 10, 0)["items"]
        self.assertTrue(any((row["surah"], row["ayah"]) == (2, 255) for row in exact))
        self.assertTrue(self.quran.find("الحمد", False, 3, 0)["items"])
        with self.assertRaises(ArchiveError):
            self.quran.detail(1, 8)
        stream = self.quran.export("verse")
        try:
            notice = json.loads(next(stream))
            self.assertEqual(notice["type"], "source")
            self.assertIn("Tanzil", notice["original_notice"])
            rows = [json.loads(line) for line in next(stream).splitlines()]
            self.assertEqual(rows[0]["text"], self.quran.detail(1, 1)["text"])
            self.assertTrue(any(row["surah"] == 2 and row["ayah"] is None for row in rows))
        finally:
            stream.close()

    def test_linked_catalog_record_preserves_provenance_and_immutability(self):
        created = self.quran.attach(49, 14)
        self.assertEqual(self.quran.attach(49, 14), created)
        detail = self.archive.detail(created["id"])
        record = detail["record"]
        self.assertEqual(record["quran_origin"]["surah"], 49)
        self.assertEqual(record["body"], self.quran.detail(49, 14)["text"])
        self.assertEqual(detail["citations"][0]["locator"], "49:14")
        self.assertFalse(detail["citations"][0]["is_checked"])
        with self.assertRaises(ArchiveError) as error:
            self.archive.save_record(RecordInput(kind="quran", title="Değişiklik", revision=record["revision"]), created["id"])
        self.assertEqual(error.exception.status, 409)
