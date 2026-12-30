"""Join hand-authored grammar notes and exercises to the exact teaching text."""
import json
import re
import unicodedata
from urllib.parse import urlsplit


def _require(condition, lesson_id, field):
    if not condition:
        raise ValueError(f"Arapça çalışması tutarsız ({lesson_id} · {field})")


def _words(text):
    # Keep hamza seats and word boundaries, but ignore short vowels and punctuation.
    normalized = unicodedata.normalize("NFC", text)
    return re.findall("[ء-غف-ي]+", re.sub("[ـً-ْٰ]", "", normalized))


def _pair(obj, lesson_id, field):
    _require(isinstance(obj, dict) and isinstance(obj.get("tr"), str)
             and isinstance(obj.get("ar"), str) and re.search("[A-Za-zĞğİıÇçÖöŞşÜü]", obj["tr"])
             and _words(obj["ar"]), lesson_id, field)


def _group(items, lesson_ids):
    _require(isinstance(items, list) and all(isinstance(t, dict) and isinstance(t.get("id"), str)
                                               for t in items), "dizin", "ders kimliği")
    result = {entry["id"]: entry for entry in items}
    _require(len(result) == len(items) and set(result) == lesson_ids, "dizin", "eksik veya yinelenen ders")
    return result


def _excerpt(original, forms, key):
    # Slice the unmodified witness. Only the comparison uses normalized words.
    spans = list(re.finditer(r"[ء-غف-ي][ء-غـ-ي\u064b-\u0655\u0670]*", original))
    source = [_words(m.group()) for m in spans]
    phrase = [_words(form) for form in forms]
    _require(phrase and all(len(w) == 1 for w in phrase), key, "kelime sınırları")
    matches = [i for i in range(len(source)) if source[i:i + len(phrase)] == phrase]
    _require(len(matches) == 1, key, "özgün ibarede tek eşleşme")
    start = matches[0]
    left, right = spans[start].start(), spans[start + len(phrase) - 1].end()
    return [original[:left], original[left:right], original[right:]]


def _check_lesson(lesson, note, exercise, original):
    key = lesson["id"]
    drill = lesson["okuma"]
    fields = note["kelimeler"]
    _require(note["pasaj"] == drill["pasaj"], key, "pasaj")
    forms = drill["ibare"].split()
    _require(forms == [w["yuzey"] for w in fields], key, "yüzey ve sıra")
    excerpt = _excerpt(original, forms, key)
    _pair(note["baglam"], key, "bağlam")
    for word in fields:
        _require(_words(word["esas"]), key, "esas")
        root, pattern = word["kok"], word["vezin"]
        _require((root is None and pattern is None) or
                 (isinstance(root, str) and re.fullmatch("[ء-غف-ي]{3,4}", root)
                  and isinstance(pattern, str) and _words(pattern)), key, "kök ve vezin")
        for field in ("anlam", "sarf", "irab"):
            _pair(word[field], key, field)
    _require(isinstance(note["edatlar"], list), key, "edatlar")
    for particle in note["edatlar"]:
        _pair(particle["gorev"], key, "edat görevi")
        place = particle["yer"]
        _require(place is None or (type(place) is int and 0 <= place < len(forms)), key, "edat sırası")
        tokens = _words(excerpt[0] + " " + excerpt[2] if place is None else forms[place])
        form = _words(particle["bicim"])
        _require(len(form) == 1 and any(form[0] in t for t in tokens), key, "edat metni")
    for field in ("odak", "hedef"):
        _require(forms.count(exercise[field]) == 1, key, field)
    for field in ("soru", "ipucu", "gerekce"):
        _pair(exercise[field], key, field)
    _check_references(exercise["basvurular"], key)
    return excerpt


def _check_references(references, key):
    _require(isinstance(references, list) and references and all(
        isinstance(r, dict) and isinstance(r.get("baslik"), str) and r["baslik"].strip()
        and isinstance(r.get("url"), str) and urlsplit(r["url"]).scheme == "https"
        and urlsplit(r["url"]).hostname for r in references), key, "dil başvurusu")


def read_guide(directory):
    guide = json.loads((directory / "dil-rehberi.json").read_text(encoding="utf-8-sig"))
    _require(isinstance(guide, list) and guide, "rehber", "bölümler")
    for number, topic in enumerate(guide, 1):
        key = f"rehber {number}"
        _require(isinstance(topic, dict), key, "bölüm")
        for field in ("baslik", "ornek", "aciklama"):
            _pair(topic.get(field), key, field)
        _check_references(topic.get("basvurular"), key)
    return guide


def join_arabic(lessons, extracts, notes, exercises):
    keys = {lesson["id"] for lesson in lessons}
    index = _group(notes, keys)
    tasks = _group(exercises, keys)
    enriched = []
    for lesson in lessons:
        key = lesson["id"]
        try:
            original = extracts[lesson["okuma"]["pasaj"]]["ibare"]
            excerpt = _check_lesson(lesson, index[key], tasks[key], original)
        except (KeyError, TypeError, AttributeError) as exc:
            raise ValueError(f"Arapça çalışmasında eksik veya hatalı alan ({key})") from exc
        enriched.append({**lesson, "cozumleme": {**index[key], "kaynak_kesiti": excerpt},
                         "dil_calismasi": tasks[key]})
    return enriched


def read_arabic(directory):
    notes = []
    for file in sorted((directory / "arapca").glob("*.json")):
        notes.extend(json.loads(file.read_text(encoding="utf-8-sig")))
    tasks = json.loads((directory / "dil-calismalari.json").read_text(encoding="utf-8-sig"))
    return notes, tasks
