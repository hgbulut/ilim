import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from .archive import Archive, ArchiveError
from .islamarsivi import NOTE
from .library_api import library_router
from .research_api import research_router
from .islamarsivi_package import collection_reviews, data_object, inventory, package_asset, package_meal, published_meal, simple_text
from .model import (
    KINDS, LANGUAGES, NAME_FORMS, RELATIONS, STATES,
    ChainInput, CitationInput, RecordInput, RelationInput, ReviewInput,
)
from .quran import QuranCatalog
from .quran_api import quran_router
from .quran_study import QuranStudy
from .usul import get_usul
from .paths import LOCAL

APP_DIR = Path(__file__).resolve().parent
WEB_DIR = APP_DIR / "web"
DEFAULT_DB = LOCAL / "ilim.sqlite3"
REFERENCE_NOTES = {
    "veri-depolari": "06a-veri-depolari.md",
    "basvuru-kaynaklari": "06b-basvuru-kaynaklari.md",
    "kuran-arayuzleri": "06c-kuran-arayuzleri.md",
    "islam-arsivi-kutuphanesi": "08-islam-arsivi-kutuphanesi.md",
}


def database_path():
    return Path(os.environ.get("ILIM_ARCHIVE_DB", str(DEFAULT_DB))).expanduser().resolve()


def create_app(archive):
    quran = QuranCatalog(archive)
    quran_study = QuranStudy(quran)

    @asynccontextmanager
    async def lifespan(app):
        archive.initialize()
        quran.load()
        quran_study.load()
        yield

    app = FastAPI(title="İlim Arşivi", version="0.1.0", lifespan=lifespan, docs_url="/api/docs", redoc_url=None)

    @app.middleware("http")
    async def local_request(request: Request, call_next):
        if request.url.hostname not in {"127.0.0.1", "localhost", "::1", "testserver"}:
            return JSONResponse({"detail": "Arşiv yerel bilgisayardan açılır."}, status_code=400)
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            origin = request.headers.get("origin")
            if origin and origin != f"{request.url.scheme}://{request.url.netloc}":
                return JSONResponse({"detail": "Değişiklik isteği arşiv panelinden gelmeli."}, status_code=403)
        response = await call_next(request)
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Content-Type-Options"] = "nosniff"
        if request.url.path != "/api/docs":
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
                "object-src 'none'; base-uri 'none'; frame-ancestors 'self'; form-action 'self'"
            )
        return response

    @app.exception_handler(ArchiveError)
    async def handle_archive_error(request: Request, exc: ArchiveError):
        return JSONResponse({"detail": str(exc)}, status_code=exc.status)

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(WEB_DIR / "index.html")

    @app.get("/api/meta")
    def meta():
        return {"kinds": KINDS, "languages": LANGUAGES, "name_forms": NAME_FORMS, "relations": RELATIONS, "states": STATES}

    @app.get("/api/usul")
    def usul():
        return get_usul()

    @app.get("/api/overview")
    def overview():
        return archive.overview()

    @app.get("/api/records")
    def records(kinds: str = Query(default="", max_length=150), q: str = Query(default="", max_length=250),
                limit: int = Query(default=40, ge=1, le=200), offset: int = Query(default=0, ge=0, le=1000000)):
        return archive.list_records([kind for kind in kinds.split(",") if kind], q, limit, offset)

    @app.get("/api/records/{record_id}")
    def detail(record_id: int):
        return archive.detail(record_id)

    @app.post("/api/records", status_code=201)
    def create(data: RecordInput):
        return archive.save_record(data)

    @app.put("/api/records/{record_id}")
    def edit(record_id: int, data: RecordInput):
        return archive.save_record(data, record_id)

    @app.post("/api/records/{record_id}/review")
    def review(record_id: int, data: ReviewInput):
        return archive.review_record(record_id, data)

    @app.post("/api/records/{record_id}/citations", status_code=201)
    def create_citation(record_id: int, data: CitationInput):
        return archive.add_citation(record_id, data)

    @app.post("/api/records/{record_id}/relations", status_code=201)
    def create_relation(record_id: int, data: RelationInput):
        return archive.save_relation(record_id, data)

    @app.put("/api/records/{record_id}/relations/{relation_id}")
    def edit_relation(record_id: int, relation_id: int, data: RelationInput):
        return archive.save_relation(record_id, data, relation_id)

    @app.put("/api/records/{record_id}/chain")
    def save_chain(record_id: int, data: ChainInput):
        return archive.save_chain(record_id, data)

    @app.get("/api/records/{record_id}/graph")
    def graph(record_id: int, limit: int = Query(default=40, ge=1, le=80)):
        return archive.graph(record_id, limit)

    @app.get("/api/records/{record_id}/history/{event_id}")
    def history(record_id: int, event_id: int):
        return archive.history_item(record_id, event_id)

    @app.get("/api/export")
    def export():
        return JSONResponse(archive.export(), headers={"Content-Disposition": 'attachment; filename="ilim-arsivi.json"'})

    @app.get("/api/islamarsivi")
    def desktop_inventory():
        with archive.connect() as db:
            return {**inventory(), "reviews": collection_reviews(db)}

    @app.get("/api/islamarsivi/notes/fatiha-1-7", include_in_schema=False)
    def desktop_note():
        if not NOTE.is_file():
            raise HTTPException(404, "Bu özel çalışma notu yerel arşive eklenmemiş.")
        return FileResponse(NOTE, media_type="text/plain", filename=NOTE.name)

    @app.get("/api/islamarsivi/quran-simple")
    def desktop_quran_xml():
        _, raw, _ = simple_text()
        return Response(raw, media_type="application/xml", headers={
            "Content-Disposition": 'attachment; filename="quran-simple.xml"',
        })

    @app.get("/api/islamarsivi/meal/{code}")
    def desktop_meal_csv(code: str):
        source, raw, _, _ = published_meal(code)
        return Response(raw, media_type="text/csv; charset=utf-8", headers={
            "Content-Disposition": f'attachment; filename="{source["id"]}.csv"',
        })

    @app.get("/api/islamarsivi/meal/{code}/package")
    def desktop_meal_archive(code: str):
        source, raw, _, _ = package_meal(code)
        return Response(raw, media_type="application/gzip", headers={
            "Content-Disposition": f'attachment; filename="{source["id"]}.json.gz"',
        })

    @app.get("/api/islamarsivi/meal/{code}/{surah}/{ayah}")
    def desktop_meal_ayah(code: str, surah: int, ayah: int, copy: Literal["publisher", "package"] = "publisher"):
        key = f"{surah}:{ayah}"
        if copy == "package":
            source, _, texts, notes = package_meal(code)
            verse = (texts[key], notes.get(key, "")) if key in texts else None
        else:
            source, _, _, verses = published_meal(code)
            verse = verses.get(key)
        if verse is None:
            raise HTTPException(status_code=404, detail="Âyet bulunamadı.")
        text, footnote = verse
        return {"source": source, "copy": copy, "text": text, "footnote": footnote}

    @app.get("/api/islamarsivi/veri/{code}")
    def desktop_asset(code: str, format: Literal["original", "json"] = "original"):
        source, raw = package_asset(code)
        if format == "json":
            if "variable" not in source:
                raise HTTPException(status_code=404, detail="Bu kaynak bir dosya koleksiyonudur.")
            return {"source": source, "data": data_object(raw, source["variable"])}
        filename = Path(source["path"]).name if "variable" in source else code + ".zip"
        return Response(raw, media_type="application/octet-stream", headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        })

    @app.get("/api/reference-notes/{slug}", include_in_schema=False)
    def reference_notes(slug: str):
        if slug not in REFERENCE_NOTES:
            raise HTTPException(status_code=404, detail="İnceleme dosyası bulunamadı.")
        return FileResponse(APP_DIR.parent / "on-arastirma" / REFERENCE_NOTES[slug], media_type="text/plain")

    app.include_router(quran_router(quran, quran_study))
    app.include_router(library_router(archive))
    app.include_router(research_router(archive))
    app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")
    return app


app = create_app(Archive(database_path()))
