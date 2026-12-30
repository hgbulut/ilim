import argparse
import csv
import gzip
import io
import json
import re
import struct
from functools import lru_cache
from hashlib import file_digest, sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from xml.etree import ElementTree
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from .archive import ArchiveError
from .islamarsivi import PACKAGE, PROJECT, SOURCE_ID, source_record
from .model import CitationInput, RecordInput
from .quran import BUNDLE

TANZIL_FILE = "quran-simple.xml"
TANZIL_URL = "https://tanzil.net/"
TANZIL_RIGHTS = "https://tanzil.net/docs/Text_License"
QURANENC_INDEX = "https://quranenc.com/en/home/index"
QURANENC_DOWNLOAD = "https://quranenc.com/en/home/d/csv/"
MEAL_PATH = "src/ana/meal-diller/"
SIMPLE_PATH = "src/arayuz/kuran-hat/tanzil/quran-simple.xml"
ASAR_SHA256 = "451759d0a96fd4506b4e6171a9b5af89d416933ccac65d1886ae960419643da0"
LOCAL_PACKAGE = PROJECT / "yerel-veri" / PACKAGE.name
EXTRA_DATA = (
    ("turk-mushafi", "Türk mushafı gösterimi", "Mushaf", "kuran-hat/veri.js", "KURAN_HAT"),
    ("medine-mushafi", "Medine mushafı gösterimi · Hafs v18", "Mushaf", "kuran-hat/yazi-mecma.js", "KURAN_YAZI_MECMA"),
    ("emiri-mushafi", "Emîrî mushaf gösterimi", "Mushaf", "kuran-hat/yazi-emiri.js", "KURAN_YAZI_EMIRI"),
    ("mushaf-renkleri", "Mushaf kelime işaretleri", "Mushaf üstverisi", "kuran-hat/pembe.js", "KURAN_PEMBE"),
    ("elmalili-sozluk", "Elmalılı çalışma sözlüğü", "Sözlük", "elmalili-veri.js", "ELM_VERI"),
    ("kullanim-kilavuzu", "Masaüstü kullanım kılavuzu", "Belge", "yardim/icerik.js", "YARDIM"),
)
DESKTOP_URL = "https://islamarsivi.com/masaustu-kutuphane/"
LIBRARY_URL = "https://islamarsivi.com/kutuphane/"
REMOTE_COLLECTIONS = (
    ("kitap-katalogu", "Eser, neşir, müellif ve kategori kataloğu", "Katalog", "27.411 katalog kaydı (20.933 ana katalog ve 6.478 Şîa kaydı). Baskılar ayrı sayılıyor.", DESKTOP_URL),
    ("eserler", "Klasik eser metinleri ve sayfa dizinleri", "Eser", "İndirme Merkezi uygulama içi çevrimdışı okuma sağlıyor.", LIBRARY_URL),
    ("nushalar", "Matbu ve yazma nüsha görüntüleri", "Nüsha", "Eser, baskı ve cilt düzeyinde erişim koşulları değişiyor.", DESKTOP_URL),
    ("tefsir", "Âyet ilişkili tefsir metinleri", "Tefsir", "Yayıncı Kur’an bölümünde âyetlere bağlanan 44 tefsir bildiriyor.", DESKTOP_URL),
    ("hadis", "Hadis, tahrîc, isnat ve râvi verileri", "Hadis", "Rivayet ve kaynak bağlantıları masaüstü uygulamasında sunuluyor.", DESKTOP_URL),
    ("kelime-meali", "Türkçe kelime meali", "Kelime meali", "Sûre, âyet ve kelime konumu ile dil ve sürüm künyesi gerekli.", DESKTOP_URL),
    ("arapca-turkce-sozluk", "Genel Arapça–Türkçe sözlük", "Sözlük", "Madde ve varsa kaynak baskısı üzerinden aktarım gerekiyor.", DESKTOP_URL),
    ("ansiklopedi", "İslâm Ansiklopedisi başvuruları", "Ansiklopedi", "Masaüstünden sağlanan başvuru bağlantıları. İçeriklerin koşulları ilgili yayına bağlı.", DESKTOP_URL),
)


def write_file(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(data)
        except BaseException:
            stream.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def xml_verses(raw):
    root = ElementTree.fromstring(raw)
    positions = [(f"{surah.attrib['index']}:{ayah.attrib['index']}", ayah.attrib["text"])
                 for surah in root.findall("sura") for ayah in surah.findall("aya")]
    verses = dict(positions)
    if len(positions) != len(verses) or any(not value.strip() for value in verses.values()):
        raise ValueError("Kur’an XML’sinde tekrarlı konum veya boş metin var.")
    return verses


def read_published_csv(raw, code, positions):
    rows = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
    notice = next(rows)[0]
    version = re.search(rf"https://quranenc\.com/check/{re.escape(code)}/(v[0-9.]+)-csv\.\d+", notice)
    if not version or next(rows) != ["id", "sura", "aya", "translation", "footnotes"]:
        raise ValueError("Yayıncı bildirimi veya CSV başlığı uyuşmuyor.")
    verses = {}
    for _, surah, ayah, translation, footnote in rows:
        key = f"{surah}:{ayah}"
        if key in verses:
            raise ValueError("Tekrarlı meal konumu var.")
        verses[key] = (translation, footnote)
    if verses.keys() != positions or any(not t.strip() for t, _ in verses.values()):
        raise ValueError("Yayıncı dosyasında âyet adresi veya metin eksik.")
    return version[1], notice, verses


def register_meal(assets, info, upstream, positions):
    code = info["kod"]
    if not re.fullmatch(r"[a-z0-9_]+", code):
        raise ValueError("Beklenmeyen meal dosyası adı.")
    original = assets(MEAL_PATH + code + ".json.gz")
    if sha256(original).hexdigest() != info["sha256"] or len(original) != info["boyut"]:
        raise ValueError(f"Paket meal özeti uyuşmuyor ({code}).")
    ayat, footnotes = packaged_verses(original)
    if ayat.keys() != positions or not footnotes.keys() <= positions or len(footnotes) != info["dipnot"]:
        raise ValueError(f"Paket meal adresleri uyuşmuyor ({code}).")
    result = {
        "id": code, "source": SOURCE_ID, "category": "Meal", "title": info["ad"], "translator": info["mutercim"],
        "language": info["dil"], "language_name": info["dilAd"], "direction": info["yon"],
        "package_path": MEAL_PATH + code + ".json.gz", "package_sha256": info["sha256"],
        "ayat": len(ayat), "footnotes": len(footnotes),
        "publisher_url": "https://quranenc.com/en/browse/" + code,
        "status": "uncompared", "package_file": code + "-" + info["sha256"][:16] + ".json.gz",
    }
    write_file(LOCAL_PACKAGE / "mealler" / result["package_file"], original)
    candidate = upstream / (code + ".csv")
    if not candidate.is_file():
        return result
    raw = candidate.read_bytes()
    try:
        version, _, rows = read_published_csv(raw, code, positions)
    except (ValueError, IndexError, StopIteration, csv.Error):
        result["status"] = "invalid"
        return result
    text_count = sum(text == ayat[key] for key, (text, _) in rows.items())
    footnote_count = sum(note == footnotes.get(key, "") for key, (_, note) in rows.items())
    result.update({
        "publisher_version": version, "publisher_csv_url": QURANENC_DOWNLOAD + code,
        "publisher_sha256": sha256(raw).hexdigest(),
        "exact_texts": text_count, "exact_footnotes": footnote_count,
        "status": "matched" if text_count == footnote_count == len(positions) else "different",
    })
    destination = PACKAGE / "mealler" / (code + "-" + result["publisher_sha256"][:16] + ".csv.gz")
    write_file(destination, gzip.compress(raw, mtime=0))
    result["file"] = destination.name
    return result


def packaged_verses(raw):
    meal = json.loads(gzip.decompress(raw))
    return meal["ayetler"], meal["dipnot"]


def data_object(raw, variable):
    text = raw.decode("utf-8")
    assignment = re.search(rf"(?m)^window\.{re.escape(variable)}\s*=\s*", text)
    if assignment is None:
        raise ValueError(f"Paket veri alanı bulunamadı ({variable}).")
    return json.JSONDecoder().raw_decode(text, assignment.end())[0]


def register_asset(read, entry, positions):
    code, title, category, filename, variable = entry
    path = "src/arayuz/" + filename
    original = read(path)
    data = data_object(original, variable)
    if category == "Mushaf" and data["ayetler"].keys() != positions:
        raise ValueError(f"Mushaf âyet adresleri uyuşmuyor ({code}).")
    if category == "Mushaf üstverisi" and not data.keys() <= positions:
        raise ValueError(f"Mushaf işaretlerinde geçersiz âyet adresi var ({code}).")
    digest = sha256(original).hexdigest()
    file = code + "-" + digest[:16] + ".js.gz"
    write_file(LOCAL_PACKAGE / "veriler" / file, gzip.compress(original, mtime=0))
    count = len(data.get("ayetler", data.get("bolumler", data)))
    return {"id": code, "title": title, "source": SOURCE_ID, "category": category, "path": path,
            "sha256": digest, "file": file, "variable": variable, "count": count, "status": "rights_pending"}


def register_documents(read, code, title, category, path, names):
    contents = {}
    stream = io.BytesIO()
    with ZipFile(stream, "w", compression=ZIP_DEFLATED) as archive:
        for name in sorted(names):
            raw = read(path + "/" + name)
            contents[name] = sha256(raw).hexdigest()
            archive.writestr(ZipInfo(name), raw, compress_type=ZIP_DEFLATED)
    raw = stream.getvalue()
    digest = sha256(raw).hexdigest()
    file = code + "-" + digest[:16] + ".zip"
    write_file(LOCAL_PACKAGE / "veriler" / file, raw)
    return {"id": code, "source": SOURCE_ID, "title": title, "category": category, "path": path,
            "sha256": digest, "file": file, "contents": contents, "count": len(contents), "status": "rights_pending"}


def build_inventory(asar, upstream):
    PACKAGE.mkdir(parents=True, exist_ok=True)
    canonical = xml_verses((BUNDLE / "quran-uthmani.xml").read_bytes())
    with asar.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != ASAR_SHA256:
            raise ValueError("ASAR dosyası doğrulanan 1.0.6 paketine ait değil.")
        stream.seek(0)
        _, header_size, _, json_size = struct.unpack("<4I", stream.read(16))
        index = json.loads(stream.read(json_size))

        def entry_at(path):
            item = index
            for part in path.split("/"):
                item = item["files"][part]
            return item

        def read(path):
            item = entry_at(path)
            stream.seek(8 + header_size + int(item["offset"]))
            return stream.read(item["size"])

        app = json.loads(read("package.json"))
        if app["name"] != "islamarsivi-kutuphanesi" or app["version"] != "1.0.6":
            raise ValueError("Beklenen masaüstü uygulaması ve sürümü bulunamadı.")
        xml = read(SIMPLE_PATH)
        simple = xml_verses(xml)
        if simple.keys() != canonical.keys() or b"Tanzil Quran Text (Simple, Version 1.1)" not in xml:
            raise ValueError("İmlâî metnin âyet adresleri veya özgün kaynak bildirimi uyuşmuyor.")
        write_file(PACKAGE / TANZIL_FILE, xml)
        meals = [register_meal(read, info, upstream, canonical.keys())
                 for info in json.loads(read(MEAL_PATH + "liste.json"))]
        other = [register_asset(read, entry, canonical.keys()) for entry in EXTRA_DATA]
        support = (
            ("surum-notlari", "Masaüstü sürüm notları", "Belge", "src/surum-notlari", (".md",)),
            ("kilavuz-gorselleri", "Kılavuz görselleri", "Belge", "src/arayuz/yardim/gorsel", (".jpg", ".png")),
            ("mushaf-dizgi", "Hat görünümünün yazı tipi ve sayfa öğeleri", "Mushaf dizgisi",
             "src/arayuz/kuran-hat", (".ttf", ".svg")),
        )
        for code, title, category, path, extensions in support:
            files = (name for name in entry_at(path)["files"] if name.endswith(extensions))
            other.append(register_documents(read, code, title, category, path, files))

    metadata = {
        "source": SOURCE_ID, "version": app["version"],
        "installer_sha256": "a4efeb38d842ee0e9e2e438d22d9880d90fa6b19a046022fdbd39ec7df504640",
        "asar_sha256": ASAR_SHA256,
        "publisher_url": DESKTOP_URL,
        "rights_url": "https://islamarsivi.com/telif/",
        "quranenc_url": QURANENC_INDEX,
        "simple": {"id": "tanzil-simple", "source": SOURCE_ID, "category": "Mushaf", "title": "Tanzil Simple 1.1", "publisher": "Tanzil Project",
                   "publisher_url": TANZIL_URL, "rights_url": TANZIL_RIGHTS, "package_path": SIMPLE_PATH,
                   "sha256": sha256(xml).hexdigest(), "ayat": len(simple)},
        "meals": meals,
        "other": other,
        "remote": [{"id": code, "title": title, "source": SOURCE_ID, "category": category, "description": note,
                    "url": url, "status": "permission_pending"}
                   for code, title, category, note, url in REMOTE_COLLECTIONS],
    }
    write_file(PACKAGE / "manifest.json", (json.dumps(metadata, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    return metadata


def inventory():
    if not (PACKAGE / "manifest.json").is_file():
        raise ArchiveError("İslam Arşivi ek paketi bu bilgisayarda kurulu değil.", 404)
    return json.loads((PACKAGE / "manifest.json").read_text(encoding="utf-8"))


COLLECTION_PREFIX = "islamarsivi-106-koleksiyon-"


def register_catalog(archive):
    data = inventory()
    with archive.connect(write=True) as db:
        origin = source_record(archive, db)
        before = collection_reviews(db)
        for item in [data["simple"], *data["meals"], *data["other"], *data["remote"]]:
            base_url = item.get("publisher_url") or item.get("url") or data["publisher_url"]
            path = item.get("package_path") or item.get("path") or item["id"]
            is_remote = item.get("status") == "permission_pending"
            versions = [("paket", data["version"], path, base_url, item.get("sha256") or item.get("package_sha256"))]
            if item.get("file") and item.get("publisher_csv_url"):
                versions.append(("yayin", item["publisher_version"], item["publisher_csv_url"],
                                 item["publisher_url"], item["publisher_sha256"]))
            for edition, version, locator, url, digest in versions:
                ident = f"{edition}-{item['id']}"
                publisher_copy = edition == "yayin"
                if publisher_copy:
                    ident += "-" + digest[:16]
                if ident in before:
                    continue
                institution = "QuranEnc" if publisher_copy else item.get("publisher", SOURCE_ID)
                title = f"{item['title']} · {institution} {version}"
                details = {
                    "source_type": "Katalog" if is_remote else "Dijital veri seti",
                    "institution": institution, "version": version, "url": url,
                    "citation": item.get("translator") or item["title"],
                    "access": "Katalog" if is_remote else "Yerel kopya",
                    "rights": QURANENC_INDEX if publisher_copy else item.get("rights_url", data["rights_url"]),
                }
                description = f"Sınıf {item['category']}. Köken {SOURCE_ID} {data['version']}."
                if item.get("language_name"):
                    description += f" Dil {item['language_name']} ({item['language']})."
                if item.get("description"):
                    description += " " + item["description"]
                if digest:
                    description += f" SHA-256 {digest}."
                if is_remote:
                    description += " Kapsam kaydı. Toplu aktarım için yazılı izin veya yayıncı dışa aktarımı bekleniyor."
                record = archive.save_record(RecordInput(kind="source", title=title, identifier=COLLECTION_PREFIX + ident,
                                                        details=details, description=description), connection=db)
                archive.add_citation(record["id"], CitationInput(
                    source_id=origin["id"], owner_revision=record["content_revision"],
                    source_revision=origin["content_revision"], locator=locator, url=url,
                    note=(f"{SOURCE_ID} paketindeki {path} ile karşılaştırılan bağımsız yayıncı sürümü."
                          if publisher_copy else f"{SOURCE_ID} {data['version']} kapsamı."),
                ), connection=db)
        return len(collection_reviews(db)) - len(before)


def collection_reviews(db):
    return {row["identifier"].removeprefix(COLLECTION_PREFIX): {
                "id": row["id"], "state": row["state"],
            } for row in db.execute("SELECT id, identifier, state FROM records WHERE kind = 'source' AND identifier LIKE ?",
                                    (COLLECTION_PREFIX + "%",))}


def checked_blob(path, digest, *, compressed=False):
    try:
        raw = path.read_bytes()
    except FileNotFoundError as exc:
        raise ArchiveError("İçerik dosyası bu yerel arşivde bulunamadı.", 404) from exc
    if compressed:
        raw = gzip.decompress(raw)
    if sha256(raw).hexdigest() != digest:
        raise ValueError("Arşiv dosyası kayıtlı SHA-256 özetiyle uyuşmuyor.")
    return raw


@lru_cache(maxsize=1)
def simple_text():
    info = inventory()["simple"]
    raw = (PACKAGE / TANZIL_FILE).read_bytes()
    if sha256(raw).hexdigest() != info["sha256"]:
        raise ValueError("İmlâî metin dosyası kaynak özetiyle uyuşmuyor.")
    return info, raw, xml_verses(raw)


@lru_cache(maxsize=4)
def published_meal(code):
    source = next((item for item in inventory()["meals"]
                   if item["id"] == code and item.get("file")), None)
    if source is None:
        raise ArchiveError("Yayıncı meal dosyası bulunamadı.", 404)
    raw = checked_blob(PACKAGE / "mealler" / source["file"], source["publisher_sha256"], compressed=True)
    _, _, positions = simple_text()
    _, notice, verses = read_published_csv(raw, code, positions.keys())
    return source, raw, notice, verses


@lru_cache(maxsize=4)
def package_meal(code):
    source = next((item for item in inventory()["meals"] if item["id"] == code and item.get("package_file")), None)
    if source is None:
        raise ArchiveError("Paket meal dosyası bulunamadı.", 404)
    raw = checked_blob(LOCAL_PACKAGE / "mealler" / source["package_file"], source["package_sha256"])
    return source, raw, *packaged_verses(raw)


def package_asset(code):
    source = next((item for item in inventory()["other"] if item.get("id") == code and item.get("file")), None)
    if source is None:
        raise ArchiveError("Paket veri dosyası bulunamadı.", 404)
    path = LOCAL_PACKAGE / "veriler" / source["file"]
    return source, checked_blob(path, source["sha256"], compressed=path.suffix == ".gz")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="İslam Arşivi 1.0.6 paketini sürümlü yayıncı dosyalarıyla karşılaştır.")
    parser.add_argument("asar", type=Path)
    parser.add_argument("upstream", type=Path)
    parser.add_argument("--database", type=Path, help="İnceleme fişlerinin kaydedileceği mevcut İlim arşivi.")
    args = parser.parse_args()
    result = build_inventory(args.asar, args.upstream)
    print({state: sum(row["status"] == state for row in result["meals"])
           for state in ("matched", "different", "invalid", "uncompared")})
    if args.database:
        from .archive import Archive

        archive = Archive(args.database)
        archive.initialize()
        print(f"Yeni inceleme fişi: {register_catalog(archive)}")
