"""Read-only teaching edition. No generated claims are inserted into the archive."""
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

from .usul_tetkik import review
from .usul_arapca import join_arabic, read_arabic, read_guide

ROOT = Path(__file__).resolve().parents[1]
EDITION = ROOT / "arsiv" / "usul"


def _read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _check(condition, label):
    if not condition:
        raise ValueError(f"Usul verisinde tutarsız kayıt ({label})")


def _index(items, key="id"):
    result = {item[key]: item for item in items}
    _check(len(items) == len(result), key)
    return result


def _letters(value):
    # Used solely to check the relationship between a drill and its source.
    return re.sub("[^ء-ي]", "", unicodedata.normalize("NFD", value))


def _check_parallel(lesson, extracts):
    key = lesson["id"]
    ar = lesson["ar"]
    _check(len(ar["anlatim"]) == len(lesson["anlatim"]) > 0, key)
    _check(len(ar["secenekler"]) == len(lesson["secenekler"]), key)
    for side in (lesson, ar):
        lines = [side[k] for k in ("baslik", "amac", "gorev", "soru")]
        lines.extend(side["anlatim"])
        lines.extend(c[field] for c in side["secenekler"] for field in ("metin", "gerekce"))
        _check(all(_letters(s) if side is ar else s.strip() for s in lines), key)
    drill = lesson["okuma"]
    ref = drill["pasaj"]
    fragment = _letters(drill["ibare"])
    _check(ref in lesson["pasajlar"] and fragment and fragment in _letters(extracts[ref]["ibare"]), key)
    _check(drill["anlam"] and drill["not"] and _letters(drill["ar_not"]), key)
    _check(drill["kelimeler"] and all(_letters(w["ar"]) and w["tr"] for w in drill["kelimeler"]), key)


def assemble(kamus, lessons, sources, additional):
    """Resolve each sense to its own speaker's work, preserving reports as reports."""
    terms = _index(kamus["kavramlar"])
    _index(lessons)
    books = _index(sources["eserler"], "kitap_id")
    extracts = _index(sources["pasajlar"] + additional["pasajlar"])
    authors = {}
    for author in kamus["muellifler"]:
        for book in author["kitaplar"]:
            _check(book in books and book not in authors, book)
            authors[book] = author

    used = set()
    for key, term in terms.items():
        _check(term["ar"] and term["tr"] and term["arapca"] and term["tanim"], key)
        _check(set(term["ilgili"]) <= terms.keys() - {key}, key)
        _check(term["okuma"]["adres"].startswith("https://islamansiklopedisi.org.tr/"), key)
        speakers = set()
        for usage in term["kullanimlar"]:
            refs = usage["pasajlar"]
            _check(refs and set(refs) <= extracts.keys(), key)
            book_ids = {extracts[ref]["kitap_id"] for ref in refs}
            _check(len(book_ids) == 1 and book_ids <= authors.keys(), key)
            speakers.add(authors[next(iter(book_ids))]["ad"])
            used.update(refs)
        _check(len(speakers) >= 2, key)

    for ref in used:
        entry = extracts[ref]
        book, seq = entry["kitap_id"], entry["dijital_sira"]
        origin = entry.get("kaynak", sources["kaynak"])
        urls = {
            "İslam Arşivi MCP": f"https://islamarsivi.com/kutuphane/kitap/{book}/sayfa/{seq}/",
            "el-Mektebetü’ş-Şâmile": f"https://shamela.ws/book/{book}/{seq}",
        }
        _check(origin in urls and entry["baglanti"] == urls[origin], ref)
        _check(entry["cilt"] and entry["basili_sayfa_bildirimi"] and entry["okuma_erisim_utc"], ref)
        _check(entry["metinde_aynen_bulundu"] is True and entry["ibare"].strip(), ref)
        reverse = entry["ters_sorgu"]
        if reverse and reverse.get("sayfa") != seq:
            _check(entry["konum_celiskisi"] is True, ref)

    covered = set()
    for lesson in lessons:
        ids = lesson["kavramlar"]
        _check(ids and set(ids) <= terms.keys(), lesson["id"])
        available = {p for key in ids for u in terms[key]["kullanimlar"] for p in u["pasajlar"]}
        _check(lesson["pasajlar"] and set(lesson["pasajlar"]) <= available, lesson["id"])
        _check_parallel(lesson, extracts)
        choices = lesson["secenekler"]
        _check(len(choices) >= 2 and sum(c["dogru"] for c in choices) == 1
               and all(c["gerekce"] for c in choices), lesson["id"])
        covered.update(ids)
    _check(covered == terms.keys(), "ders kapsamı")
    enriched = join_arabic(lessons, extracts, *read_arabic(EDITION))
    return {**kamus, "dersler": enriched, "dil_tetkiki": review(_read(Path(__file__).parent / "web" / "dil-tetkiki.json"), enriched), "eserler": books,
            "dil_rehberi": read_guide(Path(__file__).parent / "web"),
            "pasajlar": {key: extracts[key] for key in sorted(used)},
            "kaynak": sources["kaynak"]}


@lru_cache(maxsize=1)
def get_usul():
    return assemble(_read(EDITION / "kamus.json"), _read(EDITION / "dersler.json"),
                    _read(ROOT / "on-arastirma" / "10c-arapca-pasajlar.json"),
                    _read(EDITION / "taniklar.json"))
