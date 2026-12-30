import re
import unicodedata
from urllib.parse import urlsplit


def marks(s):
    return [set(t[1:]) for t in re.findall("[ء-غف-ي][ً-ْٰ]*", unicodedata.normalize("NFC", s))]


def review(data, lessons):
    sources = data["kaynaklar"]
    for label, url in sources.values():
        if not label.strip() or urlsplit(url).scheme != "https" or not urlsplit(url).hostname:
            raise ValueError("Tetkik kaynağı eksik")
    for note, lesson in zip(data["dersler"], lessons, strict=True):
        text = lesson["cozumleme"]
        if (note["id"], note["pasaj"]) != (lesson["id"], text["pasaj"]):
            raise ValueError("Ders ile tetkik eşleşmiyor")
        original = re.findall(r"[ء-غـ-ْٰ]+", text["kaynak_kesiti"][1])
        for row, word, token in zip(note["kelimeler"], text["kelimeler"], original, strict=True):
            if any(row[k] != word[k] for k in ("yuzey", "kok", "vezin")) or row["asil"] != token:
                raise ValueError("Tetkik bekleyen değişiklik · " + word["yuzey"])
            keys = [*row["nahiv"], "sarf"]
            if row["kok"]:
                keys.append(row["kok"])
            if row["fark"]:
                kind, tr1, ar1, tr2, ar2, key = row["fark"]
                if kind not in {"varyant","baglam","ihtilaf","vecih"} or not all((tr1,ar1,tr2,ar2)):
                    raise ValueError("Eksik karşılaştırma")
                keys.append(key)
            if not row["nahiv"] or not all(key in sources for key in keys):
                raise ValueError("Eksik dayanak")
            if any(not x <= y for x,y in zip(marks(token), marks(row["yuzey"]), strict=True)):
                raise ValueError("Kaynak harekesiyle çelişki · " + token)
    return data
