import unittest

from uygulama.usul import EDITION, ROOT, _read, assemble, get_usul


class UsulTests(unittest.TestCase):
    def setUp(self):
        self.kamus = _read(EDITION / "kamus.json")
        self.lessons = _read(EDITION / "dersler.json")
        self.sources = _read(ROOT / "on-arastirma" / "10c-arapca-pasajlar.json")
        self.new = _read(EDITION / "taniklar.json")

    def assemble(self):
        return assemble(self.kamus, self.lessons, self.sources, self.new)

    def test_scope_and_provenance(self):
        view = self.assemble()
        self.assertEqual(view, get_usul())
        self.assertGreaterEqual(len(view["kavramlar"]), 14)
        self.assertGreaterEqual(len(view["dersler"]), 8)
        self.assertGreaterEqual(len(view["pasajlar"]), 40)
        for p in self.sources["pasajlar"] + self.new["pasajlar"]:
            self.assertEqual(p, view["pasajlar"][p["id"]])
            self.assertRegex(p["ibare"], "[ء-ي]")
        for term in view["kavramlar"]:
            self.assertRegex(term["arapca"], "[ء-ي]")
            self.assertRegex(term["ar"], "[ء-ي]")
        self.assertTrue(view["pasajlar"]["A12"]["konum_celiskisi"])
        self.assertIsNone(view["pasajlar"]["B01"]["konum_celiskisi"])

    def test_cross_attribution_is_rejected(self):
        self.kamus["kavramlar"][0]["kullanimlar"][0]["pasajlar"].append("A09")
        with self.assertRaises(ValueError):
            self.assemble()

    def test_each_new_term_has_a_lesson_and_multiple_school_contexts(self):
        view = self.assemble()
        terms = {t["id"]: t for t in view["kavramlar"]}
        schools = {book: a["mezhep"] for a in view["muellifler"] for book in a["kitaplar"]}
        for key in "mukellef ehliyet teklif kati zanni subut tevatur huccet".split():
            with self.subTest(term=key):
                term = terms[key]
                self.assertTrue(any(l["kavramlar"][0] == key for l in view["dersler"]))
                contexts = {schools[view["pasajlar"][u["pasajlar"][0]]["kitap_id"]]
                            for u in term["kullanimlar"]}
                self.assertGreaterEqual(len(contexts), 2)

    def test_parallel_texts_are_aligned(self):
        self.lessons[0]["ar"]["anlatim"].pop()
        with self.assertRaises(ValueError):
            self.assemble()

    def test_answers_have_arabic_feedback(self):
        self.lessons[-1]["ar"]["secenekler"][1]["gerekce"] = ""
        with self.assertRaises(ValueError):
            self.assemble()

    def test_drill_must_be_drawn_from_the_assigned_extract(self):
        self.lessons[0]["okuma"]["ibare"] = "كلام آخر"
        with self.assertRaises(ValueError):
            self.assemble()

    def test_sources_cannot_be_interchanged(self):
        self.new["pasajlar"][-1]["kaynak"] = "İslam Arşivi MCP"
        with self.assertRaises(ValueError):
            self.assemble()

    def test_conflict_cannot_be_silenced(self):
        next(p for p in self.sources["pasajlar"] if p["id"] == "A12")["konum_celiskisi"] = False
        with self.assertRaises(ValueError):
            self.assemble()

    def test_bad_link_is_rejected(self):
        self.new["pasajlar"][0]["dijital_sira"] += 1
        with self.assertRaises(ValueError):
            self.assemble()

    def test_question_needs_one_correct_answer(self):
        for answer in self.lessons[0]["secenekler"]:
            answer["dogru"] = True
        with self.assertRaises(ValueError):
            self.assemble()

    def test_lesson_cannot_cite_unrelated_extract(self):
        self.lessons[0]["pasajlar"].append("A12")
        with self.assertRaises(ValueError):
            self.assemble()
