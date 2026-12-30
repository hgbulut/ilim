"""Regressions for the paired Arabic lessons and their source excerpts."""
from copy import deepcopy
import unittest

from uygulama.usul import EDITION, ROOT, _read, get_usul
from uygulama.usul_arapca import _words, join_arabic, read_arabic


class ArabicLessonTests(unittest.TestCase):
    def setUp(self):
        self.lessons = _read(EDITION / "dersler.json")
        self.notes, self.exercises = read_arabic(EDITION)
        sources = _read(ROOT / "on-arastirma" / "10c-arapca-pasajlar.json")
        extra = _read(EDITION / "taniklar.json")
        self.extracts = {p["id"]: p for p in sources["pasajlar"] + extra["pasajlar"]}

    def join(self):
        return join_arabic(self.lessons, self.extracts, self.notes, self.exercises)

    def reject_values(self, obj, key, values):
        for value in values:
            with self.subTest(field=key, value=value):
                previous = obj[key]
                try:
                    obj[key] = value
                    with self.assertRaises(ValueError):
                        self.join()
                finally:
                    obj[key] = previous

    def test_all_drills_keep_word_order_and_passage_identity(self):
        view = get_usul()
        self.assertEqual(len(view["dersler"]), 16)
        total = 0
        for lesson in view["dersler"]:
            with self.subTest(lesson=lesson["id"]):
                drill = lesson["okuma"]
                analysis = lesson["cozumleme"]
                exercise = lesson["dil_calismasi"]
                self.assertEqual(lesson["id"], analysis["id"])
                self.assertEqual(lesson["id"], exercise["id"])
                self.assertEqual(analysis["pasaj"], drill["pasaj"])
                self.assertIn(drill["pasaj"], lesson["pasajlar"])
                original = self.extracts[drill["pasaj"]]["ibare"]
                self.assertEqual(original, view["pasajlar"][drill["pasaj"]]["ibare"])
                tokens = _words(original)
                part = _words(drill["ibare"])
                self.assertTrue(part)
                self.assertEqual(sum(tokens[i:i + len(part)] == part for i in range(len(tokens))), 1)
                left, excerpt, right = analysis["kaynak_kesiti"]
                self.assertEqual(left + excerpt + right, original)
                self.assertEqual(_words(excerpt), part)
                forms = [w["yuzey"] for w in analysis["kelimeler"]]
                self.assertEqual(forms, drill["ibare"].split())
                total += len(forms)
                for k in ("odak", "hedef"):
                    self.assertEqual(forms.count(exercise[k]), 1)
        self.assertEqual(total, 54)

    def test_join_by_id_preserves_unenriched_lessons_and_sources(self):
        lessons, extracts = deepcopy((self.lessons, self.extracts))
        self.notes.reverse()
        self.exercises.reverse()
        self.assertEqual(self.join(), get_usul()["dersler"])
        self.assertEqual(self.lessons, lessons)
        self.assertEqual(self.extracts, extracts)

    def test_arabic_matching_preserves_hamza_and_boundaries(self):
        self.assertEqual(_words("لِأَفْـعَالِ الْمُكَلَّفِينَ،"), ["لأفعال", "المكلفين"])
        self.assertNotEqual(_words("أَنْ"), _words("ان"))
        self.assertNotEqual(_words("فِي اتِّفَاقِهِمْ"), _words("فياتفاقهم"))

    def test_excerpt_must_be_unique_contiguous_and_keep_hamza(self):
        note = next(n for n in self.notes if n["id"] == "soru")
        original = self.extracts[note["pasaj"]]
        self.reject_values(original, "ibare", [
            "لافعال المكلفين", "لأفعالالمكلفين", "لأفعال كل المكلفين",
            "لأفعال المكلفين، لأفعال المكلفين",
        ])
        original["ibare"] = "وَهُوَ، لأفعال المكلفين."
        lesson = next(l for l in self.join() if l["id"] == note["id"])
        self.assertEqual(lesson["cozumleme"]["kaynak_kesiti"], ["وَهُوَ، ", "لأفعال المكلفين", "."])

    def test_missing_or_malformed_fields_raise_validation_errors(self):
        note = self.notes[0]
        task = self.exercises[0]
        for obj, field in (
            (note, "pasaj"), (note["kelimeler"][0], "kok"), (note["edatlar"][0], "yer"),
            (task, "hedef"), (task["basvurular"][0], "url"),
            (self.extracts[note["pasaj"]], "ibare"),
        ):
            with self.subTest(field=field):
                saved = obj.pop(field)
                try:
                    with self.assertRaisesRegex(ValueError, note["id"]):
                        self.join()
                finally:
                    obj[field] = saved
        self.reject_values(note, "kelimeler", [None, [None]])
        self.reject_values(note, "edatlar", [None, [None]])
        self.reject_values(task["basvurular"][0], "baslik", [None, 42])

    def test_missing_or_duplicate_analysis_and_tasks(self):
        for entries in (self.notes, self.exercises):
            with self.subTest(kind=entries[0]["id"], issue="missing"):
                last = entries.pop()
                with self.assertRaises(ValueError):
                    self.join()
                entries.append(last)
            self.reject_values(entries[-1], "id", [entries[0]["id"], "unknown"])

    def test_wrong_passage_and_changed_teaching_text(self):
        note = self.notes[0]
        self.reject_values(note, "pasaj", ["A12", "missing"])
        self.reject_values(note, "kelimeler", [list(reversed(note["kelimeler"])), []])
        word = note["kelimeler"][0]
        self.reject_values(word, "yuzey", [word["yuzey"] + "ُ", "كَلِمَةٌ"])

    def test_exercise_focus_and_target_must_be_exact_words(self):
        for name in ("odak", "hedef"):
            self.reject_values(self.exercises[0], name, ["", "كلمة", "لأفعال"])

    def test_all_explanations_require_both_languages(self):
        note = self.notes[0]
        word = note["kelimeler"][0]
        fields = [note["baglam"], note["edatlar"][0]["gorev"]]
        fields += [word[name] for name in ("anlam", "sarf", "irab")]
        fields += [self.exercises[0][name] for name in ("soru", "ipucu", "gerekce")]
        for pair in fields:
            with self.subTest(meaning=pair["tr"]):
                self.reject_values(pair, "tr", ["", "123"])
                self.reject_values(pair, "ar", [" ", "Türkçe"])

    def test_root_and_pattern_must_be_compatible(self):
        noun = self.notes[0]["kelimeler"][0]
        self.reject_values(noun, "kok", [None, "ف ع ل", "فع", "فعلعل", "فِعل", "abc"])
        self.reject_values(noun, "vezin", [None, "", "123"])
        self.reject_values(noun, "esas", ["", "latin"])
        particle = next(w for n in self.notes for w in n["kelimeler"] if w["yuzey"] == "فِي")
        self.assertIsNone(particle["kok"])
        self.assertIsNone(particle["vezin"])
        self.reject_values(particle, "vezin", ["فَعْل"])

    def test_particle_position_and_letters(self):
        note = next(n for n in self.notes if n["id"] == "ittifak")
        particle = next(p for p in note["edatlar"] if p["bicim"] == "فِي")
        self.reject_values(particle, "yer", [True, -1, 0, len(note["kelimeler"])])
        self.reject_values(particle, "bicim", ["", "إِلَى", "فِي فِي"])

    def test_particle_from_the_surrounding_passage(self):
        note = next(n for n in self.notes if n["id"] == "dayanak")
        particle = next(p for p in note["edatlar"] if p["yer"] is None)
        self.assertEqual(_words(particle["bicim"]), ["عن"])
        self.reject_values(particle, "yer", [0, 1])
        self.reject_values(particle, "bicim", ["حَتَّى"])
        self.extracts[note["pasaj"]]["ibare"] = "خِطَابِ الشَّرْعِ"
        with self.assertRaises(ValueError):
            self.join()
        particle["bicim"] = "الـ"
        with self.assertRaises(ValueError):
            self.join()

    def test_every_exercise_requires_named_https_references(self):
        task = self.exercises[0]
        self.reject_values(task, "basvurular", [[]])
        ref = task["basvurular"][0]
        self.reject_values(ref, "baslik", [" ", ""])
        self.reject_values(ref, "url", ["http://example.org", "https:///path", "javascript:alert(1)"])

    def test_guide_examples_are_bilingual_and_have_references(self):
        topics = get_usul()["dil_rehberi"]
        self.assertGreaterEqual(len(topics), 7)
        for topic in topics:
            for field in ("baslik", "ornek", "aciklama"):
                self.assertTrue(topic[field]["tr"].strip())
                self.assertTrue(_words(topic[field]["ar"]))
            self.assertRegex(topic["ornek"]["ar"], "[ً-ْ]")
            self.assertTrue(topic["basvurular"])
            for source in topic["basvurular"]:
                self.assertTrue(source["url"].startswith("https://"))

    def test_recorded_draft_corrections_match_edition(self):
        lessons = {lesson["id"]: lesson for lesson in get_usul()["dersler"]}
        for change in _read(ROOT / "uygulama" / "web" / "dil-duzeltmeleri.json"):
            lesson = lessons[change["ders"]]
            self.assertEqual(lesson["okuma"]["pasaj"], change["pasaj"])
            self.assertNotEqual(change["once"], change["sonra"])
            self.assertTrue(change["neden"] and change["dayanak"].startswith("https://"))
            if change["alan"] == "gerekce":
                note = lesson["dil_calismasi"]["gerekce"]
            else:
                self.assertEqual(change["alan"], "sarf")
                note = next(w["sarf"] for w in lesson["cozumleme"]["kelimeler"] if w["yuzey"] == change["kelime"])
            self.assertEqual(note["tr"], change["sonra"])
