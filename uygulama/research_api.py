from collections import OrderedDict
from dataclasses import dataclass
import json
import secrets
import time
import unicodedata

from fastapi import APIRouter, Request, Response
from fastapi.responses import RedirectResponse

from .archive import ArchiveError, timestamp
from .library import LibraryNote, fingerprint, save_note
from .model import Input, RequiredText
from .research_client import CALLBACK, RESOURCE, ResearchClient, active


class Query(Input):
    name: RequiredText
    arguments: dict


class Capture(Input):
    result_id: RequiredText
    note: LibraryNote
    entry: int | None = None


class PageLookup(Input):
    result_id: RequiredText
    entry: int


@dataclass
class Result:
    text: str
    provenance: dict
    expires: float
    entries: list


def research_entries(name, arguments, text):
    """Keep each page attached to its own text. Never use a neighbour's location."""
    try:
        data = json.loads(text)
    except (ValueError, RecursionError):
        return []
    if not isinstance(data, dict):
        return []
    rows = []
    for tool, key in (("sayfa_oku", "sayfalar"), ("eser_ara", "eserler"), ("metin_ara", "sonuclar"),
                      ("basili_sayfa_bul", "eslesmeler"), ("muellif_ara", "muellifler")):
        if tool == name:
            rows = data.get(key)
    if name == "eser_bilgisi":
        rows = [data]
    if name == "alinti_dogrula" and isinstance(data.get("bulunan"), dict):
        rows = [data["bulunan"]]
    if not isinstance(rows, list):
        return []
    entries = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        book_id = row.get("kitap_id", data.get("kitap_id"))
        book = data if name == "sayfa_oku" else {}
        if name == "metin_ara" and isinstance(data.get("eserler"), dict):
            book = data["eserler"].get(str(book_id)) or {}
        if not isinstance(book, dict):
            book = {}
        def value(key):
            raw = row.get(key, book.get(key))
            return str(raw) if type(raw) in (str, int) else ""
        source = value("baglanti")
        publication = value("baski")
        if name != "eser_ara":
            publication = " · ".join(v for v in (
                value("muhakkik"), value("yayinevi"), publication or value("yil")) if v)
        record = dict(book=value("eser"), author=value("muellif"), printing=publication,
                      page=value("basili_sayfa"), volume=value("cilt"), library_page=value("sayfa"),
                      pdf_page=value("pdf_dosya_sayfasi"), book_url=source if source.startswith(
                          "https://islamarsivi.com/kutuphane/") else "")
        entry = {"book_id": book_id, "source":record, "text":value("metin"),
                 "original":value("eser_ozgun") or value("muellif_ozgun"),
                 "pdf_relation":value("pdf_metin_iliskisi"), "basis":value("dayanak")}
        if name == "metin_ara":
            entry["text"] = value("once") + value("eslesen") + value("sonra")
            entry["snippet"] = True
        if name == "alinti_dogrula":
            entry["verdict"] = data.get("sonuc_aciklama")
            entry["text"] = data.get("kaynaktaki_ibare") or ""
            query = arguments.get("metin")
            if isinstance(query, str) and query and isinstance(entry["text"], str) and entry["text"]:
                if query == entry["text"]:
                    entry["comparison"] = "birebir"
                elif unicodedata.normalize("NFC", query) == unicodedata.normalize("NFC", entry["text"]):
                    entry["comparison"] = "unicode"
                else:
                    entry["comparison"] = "farklı"
        if isinstance(entry["text"], str) and (any(record.values()) or entry["text"]):
            entries.append(entry)
    return entries


def local(request):
    if (request.headers.get("origin") != f"{request.url.scheme}://{request.url.netloc}"
            or request.headers.get("content-type", "").split(";")[0] != "application/json"):
        raise ArchiveError("İstek İlim panelinden gelmeli.", 403)


def result_text(result):
    blocks = [c.text for c in result.content if c.type == "text"]
    if not blocks and result.structuredContent:
        blocks.append(json.dumps(result.structuredContent, ensure_ascii=False, indent=2))
    if result.isError:
        raise ArchiveError((blocks[0][:500] if blocks else "Kütüphane bu aramayı tamamlayamadı."), 422)
    text = "\n\n".join(blocks).replace("\r\n", "\n").replace("\r", "\n")
    if len(text) > 500_000:
        raise ArchiveError("Yanıt çok uzun. Aramayı daraltın.")
    return text


def trace(name, arguments, text):
    return {"resource": RESOURCE, "tool": name, "arguments": arguments,
            "retrieved_at": timestamp(), "result_sha256": fingerprint(text)}


async def complete_page(client, entry):
    """Join the catalogue by book ID and a unique page match, never by title."""
    source = entry["source"].copy()
    book_id = entry["book_id"]
    if type(book_id) is not int or book_id <= 0 or not source["library_page"]:
        raise ArchiveError("Baskı sorgusu için kitap ve dijital sayfa numarası gerekli.")
    references = []

    async def lookup(name, **args):
        args["kitap_id"] = book_id
        raw = result_text(await client.request(name, args))
        references.append(trace(name, args, raw))
        return [r for r in research_entries(name, args, raw) if r["book_id"] == book_id]

    books = await lookup("eser_bilgisi")
    if len(books) != 1:
        raise ArchiveError("Künye, seçilen kitap numarasıyla eşleştirilemedi.")
    book = books[0]
    for key in ("author", "book", "printing"):
        if source[key] and book["source"][key] and source[key] != book["source"][key]:
            raise ArchiveError("Sayfa ile künye bilgileri uyuşmuyor. Baskıyı ayrıca inceleyin.")
        source[key] = source[key] or book["source"][key]
    basis = entry["basis"]
    if source["page"] and source["volume"].isdecimal() and 0 < len(source["volume"]) <= 6:
        rows = await lookup("basili_sayfa_bul", cilt=int(source["volume"]), basili_sayfa=source["page"])
        matches = [r for r in rows if all(r["source"][key] == source[key]
                                          for key in ("volume", "page", "library_page"))]
        if len(matches) == 1:
            found = matches[0]
            pdf = found["source"]["pdf_page"]
            if source["pdf_page"] and pdf and source["pdf_page"] != pdf:
                raise ArchiveError("PDF konumları uyuşmuyor. Sayfayı ayrıca inceleyin.")
            source["pdf_page"] = source["pdf_page"] or pdf
            basis = found["basis"]
    return {**entry, "source":source, "references":references, "basis":basis,
            "pdf_relation":book["pdf_relation"] or entry["pdf_relation"]}


def research_router(archive, client=None):
    router = APIRouter(prefix="/api/research")
    client = client or ResearchClient()
    results = OrderedDict()

    @router.get("/status")
    def status(response: Response):
        response.headers["Cache-Control"] = "no-store"
        session = client.vault.load()
        return {"connected": active(session), "resource": RESOURCE, "expires_at": session.get("expires_at")}

    @router.post("/connect")
    async def connect(request: Request, response: Response):
        local(request)
        port = request.scope["server"][1]
        redirect = f"http://127.0.0.1:{port}" + CALLBACK
        if request.url.hostname != "127.0.0.1" or request.url.port != port:
            raise ArchiveError(f"Bağlantı için http://127.0.0.1:{port}/#arastirma adresini açın.")
        url, browser = await client.begin(redirect)
        response.set_cookie("ilim_mcp", browser, httponly=True, max_age=900, path=CALLBACK, samesite="lax")
        response.headers["Cache-Control"] = "no-store"
        return {"url": url}

    @router.get("/callback", include_in_schema=False)
    async def callback(request: Request):
        params = dict(request.query_params)
        request.scope["query_string"] = b""
        state = await client.finish(params, request.cookies.get("ilim_mcp", ""))
        response = RedirectResponse("/#arastirma/" + state, status_code=303, headers={"Cache-Control": "no-store"})
        if state != "expired":
            response.delete_cookie("ilim_mcp", path=CALLBACK)
        return response

    @router.post("/disconnect")
    async def disconnect(request: Request):
        local(request)
        results.clear()
        return {"revoked": await client.disconnect()}

    @router.post("/tools")
    async def tools(request: Request):
        local(request)
        return [{"name": t.name, "label": t.title or t.name, "description": t.description,
                 "schema": t.inputSchema} for t in await client.request()]

    @router.post("/query")
    async def query(request: Request, response: Response, data: Query):
        local(request)
        if len(data.model_dump_json()) > 16000:
            raise ArchiveError("Arama parametreleri çok uzun.")
        answer = await client.request(data.name, data.arguments)
        text = result_text(answer)
        entries = research_entries(data.name, data.arguments, text)
        images = [f"data:{block.mimeType};base64,{block.data}" for block in answer.content
                  if block.type == "image" and block.mimeType in {"image/jpeg", "image/png", "image/webp"}
                  and len(block.data) <= 12_000_000][:5]
        key = secrets.token_urlsafe(24)
        provenance = trace(data.name, data.arguments, text)
        for old in list(results):
            if results[old].expires < time.monotonic() or len(results) >= 12:
                del results[old]
        results[key] = Result(text, provenance, time.monotonic() + 1800, entries)
        response.headers["Cache-Control"] = "no-store"
        return {"result_id": key, "text": text, "retrieved_at": provenance["retrieved_at"],
                "entries": entries, "images": images}

    def get_result(key):
        result = results.get(key)
        if result is None or time.monotonic() > result.expires:
            raise ArchiveError("Sonuç süresi doldu. Kütüphanede aramayı yeniden çalıştırın.", 409)
        return result

    @router.post("/bibliography")
    async def bibliography(request: Request, data: PageLookup):
        local(request)
        result = get_result(data.result_id)
        if result.provenance["tool"] != "sayfa_oku" or not 0 <= data.entry < len(result.entries):
            raise ArchiveError("Önce kütüphaneden bir sayfa okuyun.")
        entry = result.entries[data.entry]
        if "references" not in entry:
            updated = await complete_page(client, entry)
            if get_result(data.result_id).entries[data.entry] is entry:
                result.entries[data.entry] = updated
        return result.entries[data.entry]

    @router.post("/capture")
    def capture(request: Request, data: Capture):
        local(request)
        result = get_result(data.result_id)
        original, provenance = result.text, result.provenance
        if result.entries:
            if data.entry is None or not 0 <= data.entry < len(result.entries):
                raise ArchiveError("Alıntının ait olduğu sayfayı seçin.")
            entry = result.entries[data.entry]
            original = entry["text"]
            provenance = {**provenance, "source":entry["source"], "book_id":entry["book_id"],
                          "comparison":entry.get("comparison"), "pdf_relation":entry["pdf_relation"],
                          "basis":entry["basis"], "references":entry.get("references", [])}
            for field in ("book_url", "volume", "page", "library_page", "pdf_page"):
                if entry["source"][field] and entry["source"][field] != getattr(data.note,field):
                    raise ArchiveError("Seçilen sonuçla konum uyuşmuyor. Farkları araştırma notuna yazın.")
        if data.note.quotation and data.note.quotation not in original:
            raise ArchiveError("Alıntı kütüphane sonucuyla birebir eşleşmiyor. Yorumu ayrı alana yazın.")
        if data.note.markdown or data.note.catalog_title:
            raise ArchiveError("MCP notunu başka bir aktarımla birleştirmeyin.")
        return save_note(archive, data.note, research=provenance)

    return router
