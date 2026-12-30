from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Path, Query
from fastapi.responses import Response, StreamingResponse

from .islamarsivi_package import PACKAGE, simple_text
from .quran_study import LexiconEntry, StudyNote

SurahNumber = Annotated[int, Path(ge=1, le=114)]
AyahNumber = Annotated[int, Path(ge=1, le=286)]


def quran_router(catalog, study):
    router = APIRouter(prefix="/api/quran", tags=["Kur’an"])

    @router.get("")
    def overview():
        return catalog.catalog()

    @router.get("/surahs/{surah}")
    def chapter(surah: SurahNumber):
        return {**catalog.chapter(surah), "coverage": study.coverage(surah)}

    @router.get("/surahs/{surah}/opening")
    def opening(surah: SurahNumber):
        return catalog.detail(surah, 0)

    @router.get("/surahs/{surah}/ayat/{ayah}")
    def ayah_detail(surah: SurahNumber, ayah: AyahNumber):
        return catalog.detail(surah, ayah)

    @router.get("/study-sources")
    def study_sources():
        return study.overview()

    @router.get("/study-sources/{identifier}/evidence")
    def study_evidence(identifier: str):
        return Response(study.evidence_file(identifier), media_type="application/json")

    @router.get("/lexicon")
    def lexicon(q: str = Query(min_length=1, max_length=120), offset: int = Query(0, ge=0),
                limit: int = Query(25, ge=1, le=100)):
        return study.lookup(q, offset, limit)

    @router.post("/lexicon", status_code=201)
    def save_lexicon(entry: LexiconEntry):
        return study.save_lexicon(entry)

    @router.get("/surahs/{surah}/ayat/{ayah}/reading")
    def reading(surah: SurahNumber, ayah: AyahNumber):
        data = study.reading(surah, ayah)
        if not (PACKAGE / "manifest.json").is_file():
            return {**data, "imlai": None}
        source, _, verses = simple_text()
        return {**data, "imlai": {"text": verses[f"{surah}:{ayah}"], "source": source}}

    @router.get("/surahs/{surah}/ayat/{ayah}/studies")
    def verse_studies(surah: SurahNumber, ayah: AyahNumber, offset: int = Query(0, ge=0)):
        return study.studies(surah, ayah, offset)

    @router.post("/surahs/{surah}/ayat/{ayah}/studies", status_code=201)
    def save_study(surah: SurahNumber, ayah: AyahNumber, note: StudyNote):
        return study.save(surah, ayah, note)

    @router.post("/surahs/{surah}/ayat/{ayah}/archive-record")
    def link_ayah(surah: SurahNumber, ayah: AyahNumber):
        return catalog.attach(surah, ayah)

    @router.get("/search")
    def search(q: str = Query(min_length=1, max_length=250), mode: Literal["exact", "broad"] = "broad",
               limit: int = Query(30, ge=1, le=100), offset: int = Query(0, ge=0, le=6236)):
        return catalog.find(q, mode == "exact", limit, offset)

    @router.get("/parts")
    def parts():
        return catalog.parts()

    @router.get("/source/{kind}")
    def source(kind: Literal["text", "numbered", "metadata"]):
        filename, original = catalog.source_file(kind)
        return Response(original, media_type="application/octet-stream", headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        })

    @router.get("/comparison")
    def comparison():
        report = catalog.comparison()
        if report is None:
            raise HTTPException(status_code=404, detail="Bu sürüm için karşılaştırma raporu bulunamadı.")
        return report

    @router.get("/export")
    def export(level: Literal["verse", "word", "character"] = "verse"):
        return StreamingResponse(catalog.export(level), media_type="application/x-ndjson; charset=utf-8", headers={
            "Content-Disposition": f'attachment; filename="ilim-tanzil-uthmani-1.1-{level}.jsonl"',
        })

    return router
