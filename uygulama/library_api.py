from fastapi import APIRouter, Query, Request

from . import library_desktop as reader
from .archive import ArchiveError
from .library import Document, LibraryNote, notes, parse_document, save_note
from .model import DISCIPLINES, Input


def library_router(archive):
    router = APIRouter(prefix="/api/library")

    @router.get("")
    def overview():
        return {"desktop": reader.available(), "desk": reader.DESK.is_file(),
                "disciplines": DISCIPLINES}

    @router.post("/open/{view}")
    def open_view(view: str, request: Request, data: Input):
        origin = request.headers.get("origin")
        if (not origin or origin != f"{request.url.scheme}://{request.url.netloc}"
                or request.headers.get("content-type", "").split(";")[0] != "application/json"):
            raise ArchiveError("Okuyucu yalnızca İlim panelinden açılabilir.", 403)
        if view == "reader":
            return reader.launch()
        if view == "desk":
            return reader.open_desk(request.scope["server"][1])
        raise ArchiveError("Bilinmeyen görünüm.", 404)

    @router.get("/inbox")
    def inbox():
        return [{"name": doc["name"], "key": doc["key"]} for doc in reader.inbox()]

    @router.get("/inbox/{key}")
    def read_export(key: str):
        for doc in reader.inbox():
            if doc["key"] == key:
                return doc
        raise ArchiveError("Dosya taşınmış veya değişmiş. Listeyi yenileyin.", 404)

    @router.post("/preview")
    def preview(data: Document):
        return parse_document(data.markdown)

    @router.get("/notes")
    def queue(q: str = Query("", max_length=250), state: str = "", discipline: str = "",
              offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100)):
        return notes(archive, q, state, discipline, offset, limit)

    @router.post("/notes")
    def submit(data: LibraryNote):
        return save_note(archive, data)

    return router
