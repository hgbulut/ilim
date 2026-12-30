from copy import deepcopy
import unittest

from uygulama.usul import get_usul
from uygulama.usul_tetkik import review, marks


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.lessons = get_usul()["dersler"]
        self.data = deepcopy(get_usul()["dil_tetkiki"])

    def test_alignment(self):
        rows = [w for note in self.data["dersler"] for w in note["kelimeler"]]
        self.assertEqual(54, len(rows))
        self.assertEqual(25, sum(marks(w["asil"]) == marks(w["yuzey"]) for w in rows))
        self.assertEqual(8, sum(bool(w["fark"]) for w in rows))
        self.assertEqual(self.data["dersler"][7]["kelimeler"][0]["fark"][0], "baglam")

    def test_unlinked_source_fails(self):
        del self.data["kaynaklar"]["أدي"]
        with self.assertRaises(ValueError):
            review(self.data, self.lessons)

    def test_different_vowel_fails_even_with_matching_word(self):
        lesson = deepcopy(self.lessons[0])
        row = self.data["dersler"][0]["kelimeler"][0]
        row["yuzey"] = lesson["cozumleme"]["kelimeler"][0]["yuzey"] = "لِأَفْعَالُ"
        with self.assertRaisesRegex(ValueError, "harekesiyle"):
            review(self.data, [lesson, *self.lessons[1:]])
